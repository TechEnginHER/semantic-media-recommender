import { Search, Sparkles } from "lucide-react";
import { useMemo, useState } from "react";

const API_BASE = import.meta.env.PUBLIC_API_BASE || "http://127.0.0.1:8000";

const EXAMPLES = [
  "I just lost someone and I feel grief",
  "I feel on top of the world",
  "lonely but hopeful tonight",
];

const CARD_ORDER = [
  { type: "book", corner: "top-left" },
  { type: "film", corner: "top-right" },
  { type: "song", corner: "bottom-left" },
  { type: "poem", corner: "bottom-right" },
];

export default function MoodboardApp() {
  const [prompt, setPrompt] = useState("");
  const [recommendations, setRecommendations] = useState([]);
  const [status, setStatus] = useState("idle");
  const [error, setError] = useState("");
  const [runId, setRunId] = useState(0);

  const cards = useMemo(() => {
    const byType = new Map(recommendations.map((item) => [item.type, item]));
    return CARD_ORDER.map((slot) => ({ ...slot, item: byType.get(slot.type) })).filter((slot) => slot.item);
  }, [recommendations]);

  async function handleSubmit(event) {
    event.preventDefault();
    const trimmed = prompt.trim();

    if (!trimmed) {
      setError("Enter a feeling first.");
      setStatus("idle");
      return;
    }

    setStatus("loading");
    setError("");

    try {
      const response = await fetch(`${API_BASE}/api/recommend`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ prompt: trimmed }),
      });

      const payload = await response.json().catch(() => ({}));
      if (!response.ok) {
        throw new Error(payload.detail || "Something went wrong.");
      }

      setRecommendations(payload.recommendations || []);
      setRunId((value) => value + 1);
      setStatus("success");
    } catch (requestError) {
      setError(requestError.message || "The recommender is unavailable.");
      setStatus("error");
    }
  }

  function useExample(example) {
    setPrompt(example);
    setError("");
  }

  const hasCards = cards.length > 0;

  return (
    <main className={`moodboard ${hasCards ? "has-results" : ""}`}>
      <div className="background-system" aria-hidden="true" />

      {hasCards && (
        <section className="results-orbit" aria-label="Recommendations">
          {cards.map(({ corner, item }, index) => (
            <RecommendationCard
              item={item}
              corner={corner}
              index={index}
              key={`${runId}-${item.type}-${item.id}`}
            />
          ))}
        </section>
      )}

      <section className="centerpiece" aria-label="Mood search">
        <div className="brand-row">
          <span className="brand-signal" aria-hidden="true">
            <Sparkles size={16} strokeWidth={2.4} />
          </span>
          <h1>Moodboard Media</h1>
        </div>

        <form className="prompt-form" onSubmit={handleSubmit}>
          <label className="sr-only" htmlFor="mood-prompt">
            Enter a feeling
          </label>
          <div className="input-shell">
            <Search className="input-icon" size={20} strokeWidth={2.2} aria-hidden="true" />
            <input
              id="mood-prompt"
              value={prompt}
              onChange={(event) => setPrompt(event.target.value)}
              placeholder="Name the feeling..."
              autoComplete="off"
            />
            <button type="submit" disabled={status === "loading"} aria-label="Find recommendations">
              {status === "loading" ? "Tuning" : "Find"}
            </button>
          </div>
        </form>

        <div className="example-row" aria-label="Example feelings">
          {EXAMPLES.map((example) => (
            <button type="button" key={example} onClick={() => useExample(example)}>
              {example}
            </button>
          ))}
        </div>

        <p className={`status-line ${error ? "is-error" : ""}`} role="status">
          {error || (status === "loading" ? "Finding the nearest mood..." : "\u00a0")}
        </p>
      </section>
    </main>
  );
}

function RecommendationCard({ item, corner, index }) {
  const [imageFailed, setImageFailed] = useState(false);
  const hasArtwork = item.artwork && !imageFailed;

  return (
    <article className={`rec-card ${corner}`} style={{ "--card-index": index }}>
      <div className="art-frame">
        {hasArtwork ? (
          <img
            src={item.artwork}
            alt=""
            loading="lazy"
            referrerPolicy="no-referrer"
            onError={() => setImageFailed(true)}
          />
        ) : (
          <div className={`art-fallback ${item.type}`} aria-hidden="true" />
        )}
      </div>
      <h2>{item.title}</h2>
    </article>
  );
}
