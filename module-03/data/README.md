# EventDesk dataset

This is a synthetic document collection for **Campus Build Weekend**, a fictional student hackathon in Almaty on March 20–21, 2027. It is not an EPAM event or a source of actual course rules. The venue address and `.example` contact are deliberately fictional. The texts were prepared with AI assistance for this coursework and checked for internal consistency.

## Contents and annotation

`knowledge/` contains 15 current Markdown documents, approximately 3,466 body words and 45 section-based passages with the default chunker. Coverage includes registration, exceptions, team formation, two daily schedules, venue access, equipment, project rules, submission, judging, mentors, food, accessibility, safety, privacy and updates.

Each source has YAML metadata:

| Field | Meaning |
| --- | --- |
| `id` | Stable identifier, used in source references |
| `title` | Human-readable document name |
| `category` | Topic for inspecting and organising data |
| `version` | Current document revision |
| `effective_date` | Effective date within the fictional scenario |
| `synthetic` | Always `true` for this collection |
| `tags` | Topic annotations; not a replacement for embeddings |

Only files under `knowledge/` are indexed. The questions and expected answers in `../evaluation/` are excluded. Dates in the documents describe the scenario, not the date the coursework was completed.

## Why these documents

The corpus includes ordinary facts and harder cases: late arrival does not extend roster deadlines, a waitlist offer is not an unrestricted late application, an outdated workshop room is explicitly corrected, and a submission outage has conditions rather than an automatic extension. Related facts appear across different documents. There are also intentionally missing facts, such as prize amounts, the Wi-Fi password and real transport directions.

This provides useful tests for retrieval, exceptions, cross-document questions and refusal. It remains a small, curated corpus; it does not demonstrate performance on thousands of heterogeneous real documents. The lecture's warning about overly simple datasets still applies.

## Preparation

1. Create annotated Markdown source documents for the scenario.
2. Check dates, team limits, deadlines and room updates across related files.
3. Split on level-two headings. Sections longer than 170 words use 25-word overlap.
4. Prefix each passage with the document title and section heading.
5. Generate 384-dimensional embeddings and store text, vectors and metadata together.

No real student records, access credentials or confidential course materials are included. The supplied EPAM slides, transcript and notebook are not copied into this public repository.
