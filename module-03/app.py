"""Streamlit interface for the same pipeline exposed by the CLI."""

from pathlib import Path

import streamlit as st

from eventdesk.config import Settings
from eventdesk.service import EventDesk

st.set_page_config(page_title="EventDesk", page_icon="📚", layout="wide")


@st.cache_resource
def get_service():
    return EventDesk(Settings.from_env())


try:
    desk = get_service()
except (ValueError, RuntimeError) as exc:
    st.error(f"Could not open the local index: {exc}")
    st.info("If a CLI command is using the database, finish it and restart this app.")
    st.stop()

with st.sidebar:
    st.title("EventDesk")
    st.caption("Campus Build Weekend · March 2027")
    st.divider()
    st.write("A document assistant for a **fictional** student hackathon.")
    st.caption("Ask in English. Answers are based on the indexed event documents.")
    if st.button("Build / rebuild index", key="build_index", use_container_width=True):
        try:
            with st.spinner("Embedding documents and saving the local index…"):
                desk.ingest()
            st.session_state.pop("result", None)
            st.success("Index rebuilt from the current source files.")
        except Exception:
            st.error("Index build failed. Check the terminal and available model downloads.")
    info = desk.store.info()
    st.metric("Documents", info.get("documents", 0))
    st.metric("Indexed passages", info.get("chunks", 0))
    if info:
        st.caption(f"{info['dimensions']}-dimension vectors · cosine search")
    st.divider()
    st.caption(f"Embedding: {desk.settings.embedding_model}")
    st.caption(f"LLM: {desk.settings.llm_model} ({desk.settings.llm_provider})")
    st.caption("Local Qdrant storage. Close the app before using CLI database commands.")

st.caption("DOCUMENTS → VECTOR SEARCH → GROUNDED ANSWER")
st.title("Ask the event documents")
st.write("Find rules, schedules and exceptions, with the passages behind each answer.")
st.warning("Demo dataset: all event details, contacts and the venue are invented.", icon="ℹ️")

ready = True
try:
    desk.check_index()
except ValueError as exc:
    ready = False
    st.info(f"{exc} Use **Build / rebuild index** in the sidebar.")

examples = [
    "Where and when is the RAG workshop after the room change?",
    "My team is accepted. Can an unregistered friend join after March 15?",
    "How much money does the first-place team win?",
]
with st.expander("Try a question", expanded=True):
    for index, example in enumerate(examples):
        if st.button(example, key=f"example_{index}", disabled=not ready):
            st.session_state["question"] = example

with st.form("ask_form"):
    question = st.text_input(
        "Your question",
        key="question",
        max_chars=2000,
        placeholder="Can I apply alone and find teammates there?",
    )
    submitted = st.form_submit_button("Find an answer", disabled=not ready, type="primary")

if submitted:
    st.session_state.pop("result", None)
    try:
        with st.spinner("Searching the documents and asking the model…"):
            st.session_state["result"] = desk.ask(question)
    except (ValueError, RuntimeError) as exc:
        st.error(str(exc))

if result := st.session_state.get("result"):
    st.divider()
    st.subheader("Answer")
    st.caption(result["question"])
    if result["status"] == "answered":
        st.write(result["answer"])
        st.write("Sources: " + ", ".join(f"[{ref}]" for ref in result["citations"]))
    else:
        st.info(result["answer"])
    st.caption(
        f"Retrieval {result['retrieval_seconds']:.2f}s · "
        f"Total {result['total_seconds']:.2f}s · "
        f"{len(result['sources'])} retrieved passages"
    )

    st.subheader("Retrieved evidence")
    st.caption(
        "Hybrid ranking keeps related sections together. "
        "Cosine scores describe similarity, not confidence in an answer."
    )
    for hit in result["sources"]:
        chunk = hit["chunk"]
        cited = "CITED" if chunk["reference"] in result["citations"] else "RETRIEVED"
        label = f"[{chunk['reference']}] {chunk['title']} · {hit['score']:.3f} · {cited}"
        with st.expander(label, expanded=chunk["reference"] in result["citations"]):
            st.text(chunk["text"])
            st.caption(
                f"{chunk['source']} · section: {chunk['section']} · "
                f"version {chunk['version']} · effective {chunk['effective_date']}"
            )
            source = desk.settings.data_dir / Path(chunk["source"]).name
            st.download_button(
                "Download source document",
                source.read_text(encoding="utf-8"),
                file_name=source.name,
                mime="text/markdown",
                key=f"download_{chunk['reference']}",
            )
    with st.expander("Pipeline details"):
        st.json(
            {
                "embedding_model": result["embedding_model"],
                "llm_model": result["llm_model"],
                "top_k": desk.settings.top_k,
                "min_score": desk.settings.min_score,
                "status": result["status"],
                "retrieval_mode": desk.settings.retrieval_mode,
            }
        )

st.divider()
st.caption(
    "EventDesk retrieves passages; it does not register people or approve exceptions. "
    "Check the source documents when an answer matters."
)
