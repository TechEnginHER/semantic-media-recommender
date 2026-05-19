from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import chromadb
import numpy as np
from sentence_transformers import SentenceTransformer


MODEL_NAME = "all-MiniLM-L6-v2"
COLLECTION_NAME = "media_recommendations"
MEDIA_TYPES = ("book", "film", "song", "poem")


class Recommender:
    def __init__(self, root_dir: Path | None = None) -> None:
        self.root_dir = root_dir or Path(__file__).resolve().parents[1]
        self.data_path = self.root_dir / "data" / "media.json"
        self.db_path = self.root_dir / "chroma_db"
        self.model: SentenceTransformer | None = None
        self.collection: Any | None = None
        self.collection_error: str | None = None
        self.items_by_id: dict[str, dict[str, Any]] = {}
        self.items: list[dict[str, Any]] = []
        self.item_embeddings: np.ndarray | None = None

    def load(self) -> None:
        self.items = self._load_media_items()
        self.items_by_id = {str(item["id"]): item for item in self.items}
        self.model = SentenceTransformer(MODEL_NAME)

        try:
            chroma_client = chromadb.PersistentClient(path=str(self.db_path))
            self.collection = chroma_client.get_collection(name=COLLECTION_NAME)
        except Exception as exc:
            self.collection_error = str(exc)
            self.collection = None
            self.item_embeddings = self.model.encode(
                [self._embedding_text(item) for item in self.items],
                normalize_embeddings=True,
            )

    def recommend(self, prompt: str) -> list[dict[str, Any]]:
        if self.model is None:
            raise RuntimeError("The recommender is not ready yet.")

        if self.collection is None:
            return self._recommend_from_memory(prompt)

        query_embedding = self.model.encode(prompt).tolist()
        recommendations: list[dict[str, Any]] = []

        for media_type in MEDIA_TYPES:
            results = self.collection.query(
                query_embeddings=[query_embedding],
                n_results=1,
                where={"type": media_type},
            )
            item = self._item_from_results(results, media_type)
            if item:
                recommendations.append(
                    {
                        "id": str(item["id"]),
                        "type": item["type"],
                        "title": item["title"],
                        "creator": item.get("creator", ""),
                    }
                )

        return recommendations

    @property
    def mode(self) -> str:
        return "chroma" if self.collection is not None else "memory"

    def _load_media_items(self) -> list[dict[str, Any]]:
        if not self.data_path.exists():
            raise FileNotFoundError(f"Could not find media data at {self.data_path}")

        with self.data_path.open("r", encoding="utf-8") as file:
            media_items = json.load(file)

        if not isinstance(media_items, list):
            raise ValueError("data/media.json must contain a list of media items.")

        return media_items

    def _recommend_from_memory(self, prompt: str) -> list[dict[str, Any]]:
        if self.model is None or self.item_embeddings is None:
            raise RuntimeError("The fallback recommender is not ready yet.")

        query_embedding = self.model.encode(prompt, normalize_embeddings=True)
        recommendations: list[dict[str, Any]] = []

        for media_type in MEDIA_TYPES:
            best_item: dict[str, Any] | None = None
            best_score = float("-inf")

            for index, item in enumerate(self.items):
                if item.get("type") != media_type:
                    continue

                score = float(np.dot(self.item_embeddings[index], query_embedding))
                if score > best_score:
                    best_score = score
                    best_item = item

            if best_item:
                recommendations.append(
                    {
                        "id": str(best_item["id"]),
                        "type": best_item["type"],
                        "title": best_item["title"],
                        "creator": best_item.get("creator", ""),
                    }
                )

        return recommendations

    def _embedding_text(self, item: dict[str, Any]) -> str:
        return "\n".join(
            [
                f"Title: {item['title']}",
                f"Type: {item['type']}",
                f"Creator: {item['creator']}",
                f"Themes: {', '.join(item['themes'])}",
                f"Mood: {', '.join(item['mood'])}",
                f"Description: {item['description']}",
            ]
        )

    def _item_from_results(
        self,
        results: dict[str, Any],
        media_type: str,
    ) -> dict[str, Any] | None:
        ids = results.get("ids") or [[]]
        metadatas = results.get("metadatas") or [[]]

        result_id = ids[0][0] if ids and ids[0] else None
        if result_id and str(result_id) in self.items_by_id:
            return self.items_by_id[str(result_id)]

        metadata = metadatas[0][0] if metadatas and metadatas[0] else None
        if not metadata:
            return None

        title = metadata.get("title")
        for item in self.items:
            if item.get("type") == media_type and item.get("title") == title:
                return item

        return None
