# GitLab Handbook RAG

Ask questions about GitLab's pay, benefits and time-off policies, and get answers that cite the page they came from.

This is a learning project. Retrieval is built without a RAG framework, and changes to it are measured against a fixed set of questions.

**Status:** stage 0. The data download works. Search and answers are not built yet.

## The data

29 pages (about 71,000 words) from GitLab's public [handbook](https://handbook.gitlab.com/handbook/total-rewards/), fixed to one commit. They are hard to search well because:

- Benefits differ by country, so many pages look alike.
- Much of the detail sits in collapsible blocks with repeated titles such as "Leave Entitlement".
- Some questions need two pages, such as a global policy plus a country's own rules.

The handbook is GitLab's content and is not included in this repo. The script downloads it from GitLab.

## Get started

Requires Linux or macOS, `git` and `conda`. The environment takes about 2 GB.

```bash
./fetch_data.sh
conda env create -p ./.venv -f environment.yml
./db.sh start
```

Postgres runs from inside the project folder and opens no network port. Stop it with `./db.sh stop`.

## Stages

| Stage | What it adds | Status |
|---|---|---|
| 0. Repo | Pinned data download | Done |
| 1. Basic search | Chunking, embeddings, Postgres with pgvector | Next |
| 2. Test set | 50 questions with known answers, 15 held back until the end | |
| 3. Better search | Path labels, keyword search, reranking, country filter, embedding model comparison | |
| 4. Answers | Cited answers and "I don't know", compared with using the whole handbook | |
| 5. App | Chat page showing sources and retrieved chunks | |
| 6. Results | Scores, failure analysis and demo | |
