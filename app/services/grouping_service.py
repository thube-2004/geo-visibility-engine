import json, math
from datetime import datetime, timezone
import numpy as np
from sklearn.cluster import AgglomerativeClustering
from sqlmodel import Session, select, delete
from app.models import CustomerQuestion, QuestionGroup

TOP_N = 30
HALF_LIFE_DAYS = 90      # a question this old counts half as much

class GroupingService:
    def __init__(self, session: Session, gemini, threshold=0.35):
        self.session, self.gemini, self.threshold = session, gemini, threshold

    def _ensure_embeddings(self, rows):
        missing = [q for q in rows if not q.embedding]
        if not missing:
            return
        vectors = self.gemini.embed([q.question for q in missing])
        for q, v in zip(missing, vectors):
            q.embedding = json.dumps(v)
            self.session.add(q)
        self.session.commit()

    def _recency_weight(self, dt):
        if dt is None:
            return 0.1
        if dt.tzinfo is None:
            dt = dt.replace(tzinfo=timezone.utc)
        age = (datetime.now(timezone.utc) - dt).days
        return 0.5 ** (max(age, 0) / HALF_LIFE_DAYS)

    def _label(self, members):
        sample = [m.question for m in members[:15]]
        prompt = (
            "These are similar questions people asked about hair care. Write ONE "
            "clear, neutral question that represents them all. No brand names. "
            'Return ONLY JSON: {"question": "..."}\n\n' + "\n".join(sample)
        )
        try:
            return self.gemini.generate_json(prompt)["question"].strip()
        except Exception:
            return sample[0]                   # fallback

    def run(self):
        rows = self.session.exec(
            select(CustomerQuestion).where(CustomerQuestion.is_relevant == True)  # noqa: E712
        ).all()
        if not rows:
            return []
        self._ensure_embeddings(rows)

        if len(rows) == 1:
            labels = np.array([0])
        else:
            X = np.array([json.loads(q.embedding) for q in rows])
            X = X / np.linalg.norm(X, axis=1, keepdims=True)
            labels = AgglomerativeClustering(
                n_clusters=None, distance_threshold=self.threshold,
                metric="cosine", linkage="average",
            ).fit_predict(X)

        clusters = {}
        for q, lab in zip(rows, labels):
            clusters.setdefault(int(lab), []).append(q)

        scored = []
        for members in clusters.values():
            score = sum(self._recency_weight(m.published_at) for m in members)
            scored.append((score, members))
        scored.sort(key=lambda s: (s[0], len(s[1])), reverse=True)

        # rebuild groups from scratch each run
        self.session.exec(delete(QuestionGroup))
        for q in rows:
            q.group_id = None
        self.session.commit()

        result = []
        for rank, (score, members) in enumerate(scored, start=1):
            members.sort(key=lambda m: m.published_at or datetime.min,reverse=True)
            # only spend an LLM call on groups that will be in the top 30
            label = self._label(members) if rank <= TOP_N else members[0].question
            g = QuestionGroup(
                label=label, mentions=len(members), score=round(score, 3),
                rank=rank, latest_date=members[0].published_at,
                example_urls=json.dumps([m.source_url for m in members[:3]]),
            )
            self.session.add(g)
            self.session.commit()
            self.session.refresh(g)
            for m in members:
                m.group_id = g.id
                self.session.add(m)
            self.session.commit()
            result.append(g)
        return result