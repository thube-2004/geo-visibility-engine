# BUILD_LOG: GEO/AEO Visibility Engine (Project 05)

## 1. The problem and who it's for
Pilgrim's brand team can't see what shoppers ask about hair fall and hair growth,
what content to create, or whether AI assistants mention Pilgrim versus competitors.
I built a weekly system that collects questions, groups and ranks them, measures
share of voice in AI answers, and drafts content.

## 2. How it works
Stack Exchange API -> collector -> SQLite (unique source_url)
  -> relevance filter (keywords + Gemini) -> embeddings (Gemini)
  -> agglomerative clustering -> recency-weighted ranking -> Gemini labels
  -> output/questions.csv

Fixed buyer questions -> Gemini + Groq (3 repeats each) -> brand detection
  -> majority vote -> output/share_of_voice.csv

Top 3 groups -> Gemini drafts (with banned-claim check) -> output/content/
GitHub Actions cron (weekly) runs everything and commits results.
Streamlit dashboard: [YOUR URL]. FastAPI endpoints: [local / URL].

## 3. Key decisions
- Embeddings + clustering, with the LLM only for filtering and naming: cheaper,
  more repeatable, fits free-tier limits, versus asking an LLM to group everything.
- Ranking = sum of recency weights (90-day half-life), because the brief says
  "how often and how recently".
- Share of voice: 15 fixed questions x 3 repeats x 2 models; a brand counts for a
  question if it appears in the majority of repeats, to reduce randomness.
- GitHub Actions for scheduling: free, visible logs, no server to keep alive.
- SQLite committed to the repo: simple for a demo. Would use Postgres in production.
- Clustering threshold: tried [0.25 / 0.35 / 0.45], chose [X] because [reason].

## 4. Cases handled
- Duplicate questions (unique URL constraint, checked on re-runs)
- HTML entities in titles
- API retries with exponential backoff (429, 5xx), resumable runs
- Malformed JSON from the LLM, with a fallback label
- Zero or one relevant question
- Repeated same-day share-of-voice runs replace rather than duplicate
- Content drafts scanned for banned medical-claim words
- [Add anything else you really found]

## 5. What didn't work / where I corrected the AI
- Duplicate Customer Question class
- Env file named application.env, so load_dotenv() found nothing
- Workflow YAML env block was misplaced

## 6. Missing or fragile
- Stack Exchange isn't consumer language and is a small source; Reddit access
  wasn't used, so groups are less representative.
- AI answers come from plain model APIs without live web search, so they differ
  from what shoppers see in ChatGPT or AI Overviews. Cited sources aren't measured yet.
- Brand detection is string matching; "Plum" and "Pilgrim" can false-match.
- Group IDs aren't stable across runs (rebuilt each time).
- Next: add Reddit or another allowed source, track citations, stable group IDs.

## 7. Running cost
Free tiers only. About 90 LLM calls per weekly share-of-voice run plus
collection and grouping calls. Approximately Rs 0.

## 8. Output files
output/questions.csv, output/share_of_voice.csv, output/content/*.md

