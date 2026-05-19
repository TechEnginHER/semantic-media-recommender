import json
import chromadb
from sentence_transformers import SentenceTransformer

print("Downloading and loading model (this takes a moment on the first run)...")
model = SentenceTransformer('all-MiniLM-L6-v2')

chroma_client = chromadb.PersistentClient(path="./chroma_db")
collection = chroma_client.get_or_create_collection(name="media_recommendations")

with open('data/media.json', 'r') as file:
    media_items = json.load(file)

print  (f"Processing {len(media_items)} media items...")

for item in media_items:
    embedding_text = f"""
    Title: {item['title']}
    Type: {item['type']}
    Creator: {item['creator']}
    Themes: {", ".join(item['themes'])}
    Mood: {", ".join(item['mood'])}
    Description: {item['description']}
    """

    embedding= model.encode(embedding_text).tolist()

    collection.add(
        ids=[item["id"]],
        embeddings=[embedding],
        documents=[embedding_text],
        metadatas=[{
            "title": item["title"],
            "type": item["type"],
            "creator": item["creator"]
        }]
    )

print("Success! Embeddings stored in ChromaDB.")