# Recording the EventDesk demo

Target: 2–3 minutes, with your own spoken comments. Record the running application and repository documentation. Do not show passwords, tokens, authentication windows or unrelated personal tabs.

Before recording, run EventDesk, wait for model downloads, ask one test question to warm up the model and open this module's README in another tab. Make the browser text large enough to read. On macOS, press **Shift + Command + 5**, select the screen area and choose your microphone under **Options**. Keep the recording below three minutes.

## Suggested sequence and spoken text

### 0:00–0:20: introduce the tool

Show the app and its sidebar.

> This is EventDesk, a RAG assistant for a fictional student hackathon. It helps participants find registration rules, schedules and exceptions. All event details are synthetic, so this demo contains no real participant data.

### 0:20–0:45: source documents and design

Show `data/knowledge/01-registration.md`, including its metadata, and the architecture diagram in the README.

> The dataset has fifteen Markdown documents with identifiers, categories, versions and effective dates. I split the documents by section and keep the title with each passage. The default dataset produces forty-five searchable passages.

### 0:45–1:05: embeddings and database

Return to the app. Show the embedding model, 384 dimensions and indexed passage count. Optionally click **Build / rebuild index**; the embedding model should already be downloaded.

> A local embedding model converts the passages into three hundred and eighty-four dimensional vectors. Qdrant stores the vectors, source text and metadata locally. Rebuilding the index reads the source files again and replaces the previous collection.

### 1:05–1:45: complete request and evidence

Select and submit:

`Where and when is the RAG workshop after the room change?`

Expand a cited passage and **Pipeline details**.

> The question is embedded with the same model and used for vector search. Keyword ranking and related sections help select the final context. The application sends the original question and those passages to a local language model. The answer should use the updated Room Lake location. These panels show the retrieved text and source references.

### 1:45–2:10: missing information

Submit:

`How much money does the first-place team win?`

> The documents do not specify prize amounts. The assistant should acknowledge missing information rather than invent a number. Source identifiers are checked in code, but a valid citation alone cannot guarantee that every sentence is correct.

### 2:10–2:40: evaluation and limits

Show `evaluation/README.md` and the real results, or the relevant README section.

> I also prepared twenty development questions separately from the indexed dataset. They cover normal questions, exceptions, missing facts and a prompt injection example. Initial tests exposed errors, so I refined retrieval and the prompt and saved both runs. This is a small local prototype; a future improvement would be to test a reranker on new questions.

Use the actual observed behaviour when speaking. If a test fails, explain it or fix it before recording; do not describe an unobserved result as successful.

## Publish and check access

1. Upload the video to a service that allows link-based viewing, such as an unlisted YouTube video or a shared cloud drive.
2. Enable viewing for anyone with the link, or explicitly grant access to the reviewer.
3. Check the link in a signed-out or private window.
4. Replace the pending-video line in the project README with the real shared link and commit it.
5. Put the same link into `Module_3_RAG_Aliaskar_Avgust.txt` with the EPAM email and repository URL.

Do not upload the final assignment file while the video link is missing. The learning platform allows one upload attempt. A missed deadline must be resolved with the coordinator; a working project does not itself reopen submission.
