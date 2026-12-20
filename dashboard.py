import json
from pathlib import Path

import pandas as pd
import streamlit as st
from sqlalchemy import text

from app.database import engine

st.set_page_config(page_title="Pilgrim GEO Visibility", layout="wide")


@st.cache_data(ttl=300)
def load(query: str) -> pd.DataFrame:
    try:
        with engine.connect() as conn:
            return pd.read_sql(text(query), conn)
    except Exception:
        return pd.DataFrame()      # table missing or empty


groups = load("SELECT * FROM questiongroup ORDER BY rank")
members = load("SELECT id, question, source_url, published_at, group_id, is_relevant "
               "FROM customerquestion")
sov = load("SELECT * FROM shareofvoice ORDER BY run_date")
answers = load("SELECT run_date, model, question, repeat, answer FROM aianswer")

st.title("Pilgrim GEO / AEO Visibility Dashboard")
st.caption("Category: hair fall and hair growth. What people ask, what to create, "
           "and how often AI answers mention Pilgrim.")

# ---------- Overview ----------
c1, c2, c3, c4 = st.columns(4)
c1.metric("Questions collected", len(members))
c2.metric("Relevant questions",
          int((members["is_relevant"] == 1).sum()) if len(members) else 0)
c3.metric("Question groups", len(groups))
c4.metric("Last share-of-voice run", sov["run_date"].max() if len(sov) else "none")

tab_q, tab_sov, tab_content, tab_raw, tab_dl = st.tabs(
    ["Question groups", "Share of voice", "Content drafts", "Raw AI answers", "Downloads"]
)

# ---------- Question groups ----------
with tab_q:
    st.subheader("Top question groups (ranked by frequency and recency)")
    if groups.empty:
        st.info("No groups yet. Run `python -m scripts.build_groups`.")
    else:
        view = groups.head(30).copy()
        view["example_urls"] = view["example_urls"].apply(
            lambda s: json.loads(s) if s else [])
        view["first_source"] = view["example_urls"].apply(
            lambda u: u[0] if u else None)
        view["latest_date"] = pd.to_datetime(view["latest_date"]).dt.date
        st.dataframe(
            view[["rank", "id", "label", "mentions", "latest_date", "first_source"]]
            .rename(columns={"id": "group_id", "label": "question"}),
            hide_index=True, use_container_width=True,
            column_config={"first_source": st.column_config.LinkColumn("example source")},
        )

        st.markdown("#### Drill into a group")
        choice = st.selectbox(
            "Pick a group", view["id"],
            format_func=lambda i: f"#{int(view.loc[view['id'] == i, 'rank'].iloc[0])}  "
                                  f"{view.loc[view['id'] == i, 'label'].iloc[0]}",
        )
        detail = members[members["group_id"] == choice][
            ["question", "published_at", "source_url"]]
        st.dataframe(
            detail, hide_index=True, use_container_width=True,
            column_config={"source_url": st.column_config.LinkColumn("source thread")},
        )

# ---------- Share of voice ----------
with tab_sov:
    st.subheader("Share of voice in AI answers")
    if sov.empty:
        st.info("No data yet. Run `python -m scripts.run_sov`.")
    else:
        sov["share_pct"] = (sov["answers_mentioning"] / sov["total_questions"] * 100).round(1)
        model = st.selectbox("Model", ["all"] + sorted(sov["model"].unique()))
        data = sov if model == "all" else sov[sov["model"] == model]

        latest = data[data["run_date"] == data["run_date"].max()]
        st.markdown(f"**Latest run: {data['run_date'].max()}** "
                    "(% of buyer questions where the brand was mentioned)")
        bar = latest.groupby("brand")["share_pct"].mean().sort_values(ascending=False)
        st.bar_chart(bar)

        st.markdown("**Trend over time**")
        trend = (data.groupby(["run_date", "brand"])["share_pct"].mean()
                 .unstack("brand"))
        if len(trend) < 2:
            st.caption("Only one run so far. The trend line appears after the next scheduled run.")
        st.line_chart(trend)

        st.dataframe(
            latest[["run_date", "model", "brand", "answers_mentioning", "total_questions", "share_pct"]],
            hide_index=True, use_container_width=True)

        with st.expander("Method"):
            st.write(
                "A fixed list of buyer questions is asked to each model 3 times. "
                "A brand counts as mentioned for a question if it appears in the majority "
                "of the repeats. Answers come from the plain models without live web search."
            )

# ---------- Content drafts ----------
with tab_content:
    st.subheader("Content drafts")
    files = sorted(Path("output/content").glob("*.md"))
    if not files:
        st.info("No drafts yet. Run `python -m scripts.make_content`.")
    else:
        pick = st.selectbox("Draft", files, format_func=lambda p: p.stem)
        st.markdown(pick.read_text(encoding="utf-8"))

# ---------- Raw answers ----------
with tab_raw:
    st.subheader("Raw AI answers")
    if answers.empty:
        st.info("No answers stored yet.")
    else:
        q = st.selectbox("Question", sorted(answers["question"].unique()))
        sub = answers[answers["question"] == q].sort_values(["run_date", "model", "repeat"])
        for _, r in sub.iterrows():
            with st.expander(f"{r['run_date']} | {r['model']} | repeat {r['repeat']}"):
                st.write(r["answer"])

# ---------- Downloads ----------
with tab_dl:
    st.subheader("Output files")
    for name in ["questions.csv", "share_of_voice.csv"]:
        p = Path("output") / name
        if p.exists():
            st.download_button(f"Download {name}", p.read_bytes(),
                               file_name=name, mime="text/csv")
        else:
            st.caption(f"{name} not generated yet.")