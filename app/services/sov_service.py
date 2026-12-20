import re
from datetime import date
from sqlmodel import Session, select, delete
from app.models import AIAnswer, ShareOfVoice

QUESTIONS = [
    "What is the best shampoo for hair fall in India?",
    "Which hair serum works best for hair growth in India?",
    "Is rosemary oil actually good for hair growth?",
    "Best onion hair oil brands in India?",
    "Which brand makes the best minoxidil alternative serum?",
    "What are the best products for thinning hair in India?",
    "Best affordable hair growth serum in India?",
    "Which hair fall control shampoo should I buy online in India?",
    "Best hair care brands for men with hair fall in India?",
    "What is the best anti-dandruff shampoo in India?",
    "Best hair growth oil in India?",
    "Which Indian brands make good redensyl hair serums?",
    "Best products for scalp care and hair fall in India?",
    "What hair serum do dermatologists in India commonly recommend?",
    "Best hair care routine for hair fall with product recommendations?",
]

BRANDS = {
    "Pilgrim": ["pilgrim"],
    "Minimalist": ["minimalist"],
    "Mamaearth": ["mamaearth", "mama earth"],
    "The Derma Co": ["derma co"],
    "Plum": ["plum goodness", "plum"],
    "WOW Skin Science": ["wow skin science", "wow science"],
}

REPEATS = 3

def mentions(text: str, brand: str) -> bool:
    t = text.lower()
    return any(re.search(rf"\b{re.escape(a)}\b", t) for a in BRANDS[brand])

class ShareOfVoiceService:
    def __init__(self, session: Session, models: dict):
        # models = {"gemini": GeminiClient(), "groq": GroqClient()}
        self.session, self.models = session, models

    def run(self):
        today = date.today().isoformat()
        for name, client in self.models.items():
            for q in QUESTIONS:
                for r in range(REPEATS):
                    exists = self.session.exec(select(AIAnswer).where(
                        AIAnswer.run_date == today, AIAnswer.model == name,
                        AIAnswer.question == q, AIAnswer.repeat == r)).first()
                    if exists:
                        continue          # resume-safe, no duplicate calls
                    try:
                        text = client.generate_text(q + " Give specific brand names.")
                    except Exception as e:
                        print(f"{name} failed on '{q[:30]}' #{r}: {e}")
                        continue
                    self.session.add(AIAnswer(run_date=today, model=name,
                                              question=q, repeat=r, answer=text))
                    self.session.commit()

        # rebuild today's aggregates
        self.session.exec(delete(ShareOfVoice).where(ShareOfVoice.run_date == today))
        rows = []
        for name in self.models:
            answers = self.session.exec(select(AIAnswer).where(
                AIAnswer.run_date == today, AIAnswer.model == name)).all()
            by_q = {}
            for a in answers:
                by_q.setdefault(a.question, []).append(a.answer)
            for brand in BRANDS:
                hits = 0
                for texts in by_q.values():
                    count = sum(mentions(t, brand) for t in texts)
                    if count * 2 > len(texts):       # majority vote
                        hits += 1
                rows.append(ShareOfVoice(run_date=today, model=name, brand=brand,
                                         answers_mentioning=hits,
                                         total_questions=len(by_q)))
        self.session.add_all(rows)
        self.session.commit()
        return rows