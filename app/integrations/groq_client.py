import os, time, requests

class GroqClient:
    def __init__(self):
        self.key = os.environ["GROQ_API_KEY"]
        # Model names change; check Groq's docs if you get a 404 or 400
        self.model = os.getenv("GROQ_MODEL", "llama-3.3-70b-versatile")

    def generate_text(self, prompt, retries=5):
        for attempt in range(retries):
            try:
                r = requests.post(
                    "https://api.groq.com/openai/v1/chat/completions",
                    headers={"Authorization": f"Bearer {self.key}"},
                    json={"model": self.model, "temperature": 0.7,
                          "messages": [{"role": "user", "content": prompt}]},
                    timeout=60,
                )
            except requests.RequestException:
                time.sleep(2 ** attempt)
                continue
            if r.status_code == 200:
                return r.json()["choices"][0]["message"]["content"]
            if r.status_code in (429, 500, 502, 503, 504):
                time.sleep(2 ** attempt)
                continue
            r.raise_for_status()
        raise RuntimeError("Groq failed after retries")