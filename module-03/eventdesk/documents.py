"""Load annotated Markdown and split sections into searchable passages."""

import hashlib
import re
from dataclasses import asdict, dataclass
from pathlib import Path
from uuid import NAMESPACE_URL, uuid5

import yaml


@dataclass(frozen=True)
class Document:
    metadata: dict
    source: str
    body: str


@dataclass(frozen=True)
class Chunk:
    id: str
    reference: str
    document_id: str
    source: str
    title: str
    section: str
    category: str
    version: str
    effective_date: str
    tags: list[str]
    text: str

    def payload(self) -> dict:
        return asdict(self)


def load_documents(directory: Path) -> list[Document]:
    documents, seen = [], set()
    required = {"id", "title", "category", "version", "effective_date", "synthetic", "tags"}
    for path in sorted(directory.glob("*.md")):
        raw = path.read_text(encoding="utf-8")
        match = re.match(r"\A---\s*\n(.*?)\n---\s*\n(.*)\Z", raw, re.S)
        if not match:
            raise ValueError(f"Missing metadata in {path.name}")
        metadata = yaml.safe_load(match[1])
        if not isinstance(metadata, dict) or not required.issubset(metadata):
            raise ValueError(f"Incomplete metadata in {path.name}")
        if not re.fullmatch(r"[a-z0-9-]+", str(metadata["id"])):
            raise ValueError(f"Invalid document id in {path.name}")
        if metadata["id"] in seen:
            raise ValueError(f"Duplicate document id: {metadata['id']}")
        if metadata["synthetic"] is not True or not isinstance(metadata["tags"], list):
            raise ValueError(f"Invalid metadata labels in {path.name}")
        if not match[2].strip():
            raise ValueError(f"Empty document: {path.name}")
        seen.add(metadata["id"])
        documents.append(Document(metadata, path.name, match[2].strip()))
    if not documents:
        raise ValueError(f"No Markdown documents found in {directory}")
    return documents


def chunk_documents(documents: list[Document], max_words=170, overlap=25) -> list[Chunk]:
    if not 0 <= overlap < max_words:
        raise ValueError("Chunk overlap must be smaller than chunk size")
    chunks = []
    for doc in documents:
        sections = re.split(r"^##\s+(.+)$", doc.body, flags=re.M)
        introduction = re.sub(r"^# .+\n?", "", sections[0]).strip()
        section_pairs = list(zip(sections[1::2], sections[2::2], strict=True))
        if introduction:
            section_pairs.insert(0, ("Overview", introduction))
        number = 0
        for section, body in section_pairs:
            words = body.split()
            for start in range(0, len(words), max_words - overlap):
                number += 1
                content = " ".join(words[start : start + max_words])
                text = f"{doc.metadata['title']}\n{section.strip()}\n{content}"
                reference = f"{doc.metadata['id']}:{number}"
                digest = hashlib.sha256(text.encode()).hexdigest()
                chunks.append(
                    Chunk(
                        id=str(uuid5(NAMESPACE_URL, f"eventdesk/{reference}/{digest}")),
                        reference=reference,
                        document_id=doc.metadata["id"],
                        source=doc.source,
                        title=doc.metadata["title"],
                        section=section.strip(),
                        category=doc.metadata["category"],
                        version=str(doc.metadata["version"]),
                        effective_date=str(doc.metadata["effective_date"]),
                        tags=doc.metadata["tags"],
                        text=text,
                    )
                )
                if start + max_words >= len(words):
                    break
    return chunks
