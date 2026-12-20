import os, json, time, requests

BASE = "https://generativelanguage.googleapis.com/v1beta"

class GeminiClient:
    def __init__(self):
        self.key = os.environ["GEMINI_API_KEY"]
        # Model names change; verify in the Gemini docs and override via .env
        self.gen_model = os.getenv("GEMINI_MODEL", "gemini-2.5-flash")
        self.embed_model = os.getenv("GEMINI_EMBED_MODEL", "gemini-embedding-001")

    def _post(self, path, payload, retries=5):
        for attempt in range(retries):
            try:
                r = requests.post(
                    f"{BASE}/{path}", json=payload, timeout=60,
                    headers={"x-goog-api-key": self.key},
                )
            except requests.RequestException:
                time.sleep(2 ** attempt)
                continue
            if r.status_code == 200:
                return r.json()
            if r.status_code in (429, 500, 502, 503, 504):
                time.sleep(2 ** attempt)          # exponential backoff
                continue
            r.raise_for_status()
        raise RuntimeError(f"Gemini failed after {retries} attempts")

    def generate_json(self, prompt):
        data = self._post(f"models/{self.gen_model}:generateContent", {
            "contents": [{"parts": [{"text": prompt}]}],
            "generationConfig": {"responseMimeType": "application/json",
                                 "temperature": 0},
        })
        text = data["candidates"][0]["content"]["parts"][0]["text"].strip()
        text = text.removeprefix("```json").removesuffix("```").strip()
        return json.loads(text)

    def embed(self, texts):
        out = []
        for i in range(0, len(texts), 100):
            chunk = texts[i:i + 100]
            data = self._post(f"models/{self.embed_model}:batchEmbedContents", {
                "requests": [{
                    "model": f"models/{self.embed_model}",
                    "content": {"parts": [{"text": t}]},
                    "taskType": "CLUSTERING",
                } for t in chunk]
            })
            out += [e["values"] for e in data["embeddings"]]
        return out 
def generate_text(self, prompt):
        data = self._post(f"models/{self.gen_model}:generateContent", {
            "contents": [{"parts": [{"text": prompt}]}],
            "generationConfig": {"temperature": 0.7},
        })
        return data["candidates"][0]["content"]["parts"][0]["text"]