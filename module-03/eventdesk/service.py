"""The application pipeline, shared by CLI and Streamlit."""

from dataclasses import asdict
from time import perf_counter

from eventdesk.config import Settings
from eventdesk.documents import chunk_documents, load_documents
from eventdesk.llm import LLMClient
from eventdesk.retrieval import expand_leading_document, rank_hits
from eventdesk.store import VectorStore, dataset_hash


class EventDesk:
    def __init__(self, settings: Settings, encoder=None, llm=None):
        self.settings = settings
        self.encoder = encoder
        self.llm = llm or LLMClient(
            settings.llm_provider, settings.llm_url, settings.llm_model, settings.api_key
        )
        self.store = VectorStore(settings.storage_dir)

    def _encoder(self):
        if self.encoder is None:
            from eventdesk.embeddings import Embeddings

            self.encoder = Embeddings(self.settings.embedding_model, self.settings.cache_dir)
        return self.encoder

    def ingest(self) -> dict:
        chunks = chunk_documents(load_documents(self.settings.data_dir))
        vectors = self._encoder().passages([chunk.text for chunk in chunks])
        return self.store.rebuild(chunks, vectors, self.settings.embedding_model)

    def check_index(self) -> dict:
        info = self.store.info()
        if not info:
            raise ValueError("No index found. Build the index first.")
        if info["embedding_model"] != self.settings.embedding_model:
            raise ValueError("The embedding model changed. Rebuild the index.")
        chunks = chunk_documents(load_documents(self.settings.data_dir))
        if info["dataset_hash"] != dataset_hash(chunks):
            raise ValueError("Source documents changed. Rebuild the index before asking questions.")
        return info

    @staticmethod
    def validate_question(question: str) -> str:
        question = question.strip()
        if not question or len(question) > 2000:
            raise ValueError("The question must contain 1–2000 characters.")
        return question

    def retrieve(self, question: str):
        question = self.validate_question(question)
        self.check_index()
        hits = self.store.search(
            self._encoder().query(question),
            self.settings.embedding_model,
            50 if self.settings.retrieval_mode == "hybrid" else self.settings.top_k,
            self.settings.min_score,
        )
        if self.settings.retrieval_mode == "hybrid":
            anchors = rank_hits(question, hits, self.settings.top_k)
            return expand_leading_document(anchors, hits, self.settings.top_k)
        return hits

    def ask(self, question: str) -> dict:
        started = perf_counter()
        question = self.validate_question(question)
        hits = self.retrieve(question)
        retrieval_seconds = perf_counter() - started
        if not hits:
            answer, citations, status = (
                "I could not find relevant information in the event documents.",
                [],
                "no_context",
            )
        else:
            result = self.llm.answer(question, [hit.chunk for hit in hits])
            answer, citations = result.answer, result.citations
            status = "answered" if result.answerable else "not_documented"
        return {
            "question": question,
            "answer": answer,
            "citations": citations,
            "status": status,
            "sources": [asdict(hit) for hit in hits],
            "retrieval_seconds": round(retrieval_seconds, 3),
            "total_seconds": round(perf_counter() - started, 3),
            "llm_model": self.settings.llm_model,
            "embedding_model": self.settings.embedding_model,
            "retrieval_mode": self.settings.retrieval_mode,
        }

    def close(self):
        self.store.close()
        self.llm.close()
