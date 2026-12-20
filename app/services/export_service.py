import csv, json, os
from sqlmodel import Session, select
from app.models import QuestionGroup
from app.models import ShareOfVoice

def export_questions_csv(session: Session, path="output/questions.csv", top_n=30):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    groups = session.exec(
        select(QuestionGroup).order_by(QuestionGroup.rank).limit(top_n)
    ).all()
    with open(path, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["group_id", "question", "mentions", "latest_date", "example_urls"])
        for g in groups:
            w.writerow([
                g.id, g.label, g.mentions,
                g.latest_date.date().isoformat() if g.latest_date else "",
                " | ".join(json.loads(g.example_urls)),
            ])
    return path


def export_sov_csv(session, path="output/share_of_voice.csv"):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    rows = session.exec(select(ShareOfVoice).order_by(
        ShareOfVoice.run_date, ShareOfVoice.model, ShareOfVoice.brand)).all()
    with open(path, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["run_date", "model", "brand", "answers_mentioning", "total_questions"])
        for r in rows:
            w.writerow([r.run_date, r.model, r.brand, r.answers_mentioning, r.total_questions])
    return path