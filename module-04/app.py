"""Improved EventDesk. Evaluation labels are never used for retrieval."""
import json
from pathlib import Path

import streamlit as st

from advanced_rag.service import AdvancedEventDesk

ROOT = Path(__file__).resolve().parent
st.set_page_config(page_title='EventDesk Advanced RAG', page_icon='🎟️', layout='wide')
st.title('EventDesk: focused answers from event documents')
st.caption('Fictional student hackathon. Local embeddings, Qdrant, cross-encoder and Qwen.')


@st.cache_resource
def get_app():
    app = AdvancedEventDesk()
    if not app.store.info():
        app.ingest()
    return app


try:
    app = get_app()
except Exception as error:
    st.error(str(error))
    st.stop()

summary_file = ROOT / 'results' / 'summary.json'
if summary_file.exists():
    measured = json.loads(summary_file.read_text())
    first, second, third = st.columns(3)
    first.metric('Held-out context precision', f"{measured['improved']['precision']:.1%}",
        f"{measured['relative_precision_gain']:.1%} relative gain")
    second.metric('Required-fact coverage', f"{measured['improved']['coverage']:.1%}")
    third.metric('Baseline context precision', f"{measured['baseline']['precision']:.1%}")
    st.caption('Aggregate benchmark results, not a quality score for an arbitrary question.')

question = st.text_input('Ask about registration, teams, venue or rules',
    'Are GPU servers and paid API keys provided?')
compare, answer = st.columns(2)
if compare.button('Compare retrieved evidence'):
    try:
        with st.spinner('Ranking passages locally...'):
            baseline = app.retrieve_baseline(question)
            improved = app.retrieve(question)
        left, right = st.columns(2)
        for column, title, hits in [(left, 'Original Module 3 context', baseline),
                                   (right, 'Improved context', improved)]:
            with column:
                st.subheader(title)
                st.write(f'{len(hits)} passages, {sum(len(h.chunk["text"].split()) for h in hits)} words')
                for hit in hits:
                    with st.expander(hit.chunk['reference'] + ' | ' + hit.chunk['section']):
                        st.write(hit.chunk['text'])
                        if hasattr(hit, 'rerank_score'):
                            st.caption(f'Cross-encoder score: {hit.rerank_score:.3f} (not probability)')
    except Exception as error:
        st.error(str(error))
if answer.button('Ask improved EventDesk', type='primary'):
    try:
        with st.spinner('Retrieving evidence and generating a local answer...'):
            result = app.ask(question)
        st.subheader('Answer')
        st.write(result['answer'])
        st.write('Citations:', ', '.join(result['citations']) or 'None')
        st.caption(f"Status: {result['status']} | Total: {result['total_seconds']:.2f}s")
        for source in result['sources']:
            with st.expander(source['chunk']['reference']):
                st.write(source['chunk']['text'])
    except Exception as error:
        st.error(str(error))
with st.expander('Measured experiment report'):
    if (ROOT / 'REPORT.md').exists():
        st.markdown((ROOT / 'REPORT.md').read_text())
st.caption('Answer-level correctness and unsupported questions require further evaluation. Event policies are synthetic.')
