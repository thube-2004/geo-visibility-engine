import json, os, re
from sqlmodel import Session, select
from app.models import QuestionGroup

RULES = """You write content for Pilgrim, an Indian skincare and haircare brand.
Write in clear, friendly, practical language for shoppers.
STRICT RULES:
- No medical claims. Never say or imply that anything cures, treats, heals,
  prevents or regrows hair, or guarantees results.
- Use soft wording such as "may help support", "many people find", "talk to a
  dermatologist for persistent hair fall".
- Do not invent statistics, studies or reviews.
- Answer the real question below directly, then mention Pilgrim products
  only where they genuinely fit, without hard-selling.
- End with a 'Sources from the community' section listing the given URLs.
Return markdown only."""

FORMATS = ["an FAQ page (5 to 6 questions and answers)",
           "a blog section of about 400 words with a heading",
           "a short comparison guide (how to choose between common options)"]

BANNED = re.compile(r"\b(cure[sd]?|regrow\w*|guarantee\w*|treat\w*|heal\w*)\b", re.I)

def generate_drafts(session: Session, gemini, out_dir="output/content"):
    os.makedirs(out_dir, exist_ok=True)
    groups = session.exec(
        select(QuestionGroup).order_by(QuestionGroup.rank).limit(3)).all()
    paths = []
    for i, (g, fmt) in enumerate(zip(groups, FORMATS), start=1):
        urls = json.loads(g.example_urls)
        prompt = (f"{RULES}\n\nQuestion people ask: {g.label}\n"
                  f"Asked {g.mentions} times in community discussions.\n"
                  f"Write {fmt}.\nSource URLs:\n" + "\n".join(urls))
        text = gemini.generate_text(prompt)
        if BANNED.search(text):
            # one retry with a stronger instruction, then flag for manual edit
            text = gemini.generate_text(prompt + "\nYour last draft used a banned word. Rewrite without it.")
            if BANNED.search(text):
                text = "<!-- REVIEW: possible medical claim wording -->\n" + text
        path = os.path.join(out_dir, f"{i:02d}_{re.sub(r'[^a-z0-9]+','-',g.label.lower())[:50]}.md")
        with open(path, "w", encoding="utf-8") as f:
            f.write(text)
        paths.append(path)
    return paths