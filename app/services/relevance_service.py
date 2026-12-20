from sqlmodel import Session, select
from app.models import CustomerQuestion

KEYWORDS = (
    "hair", "scalp", "dandruff", "shampoo", "conditioner", "minoxidil",
    "rosemary", "biotin", "frizz", "bald", "thinning", "follicle",
    "serum", "oil", "alopecia", "dht", "trichologist",
)

class RelevanceService:
    def __init__(self, session: Session, gemini):
        self.session, self.gemini = session, gemini

    def run(self, batch_size=25):
        rows = self.session.exec(
            select(CustomerQuestion).where(CustomerQuestion.is_relevant == None)  # noqa: E711
        ).all()

        # 1) cheap keyword filter
        candidates = []
        for q in rows:
            if any(k in q.question.lower() for k in KEYWORDS):
                candidates.append(q)
            else:
                q.is_relevant = False
                self.session.add(q)
        self.session.commit()

        # 2) Gemini check in batches
        for i in range(0, len(candidates), batch_size):
            batch = candidates[i:i + batch_size]
            prompt = (
                "You filter questions for a hair-care brand. For each item say "
                "whether it is a genuine consumer question about hair fall, hair "
                "growth, scalp or hair products (not programming, not unrelated). "
                'Return ONLY JSON: [{"id": 1, "relevant": true}]\n\n'
                + "\n".join(f"{q.id}: {q.question}" for q in batch)
            )
            try:
                verdicts = {v["id"]: bool(v["relevant"])
                            for v in self.gemini.generate_json(prompt)}
            except Exception as e:
                print(f"Batch failed, will retry next run: {e}")
                continue                      # rows stay None
            for q in batch:
                if q.id in verdicts:
                    q.is_relevant = verdicts[q.id]
                    self.session.add(q)
            self.session.commit()