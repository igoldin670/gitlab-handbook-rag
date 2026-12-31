# GitLab Handbook RAG

Ask questions about GitLab's pay, benefits and time-off policies, and get answers that cite the page they came from.

I'm building this to learn how retrieval-augmented generation (RAG) works from the inside. Retrieval is written by hand, without a RAG framework, and each change will be measured against a fixed set of test questions.

**Status:** stage 2 of 6 is done. Search by meaning works across all 29 pages and finds the right text for 74% of practice questions. Answers are not built yet.

## Progress

| Stage | What it adds | Status |
|---|---|---|
| 0. Repo | Pinned data download | ✅ Done |
| 1. Basic search | Chunking, embeddings, Postgres with pgvector | ✅ Done |
| 2. Test set | 50 questions with known answers, 15 held back until the end | ✅ Done |
| 3. Better search | Keyword search, reranking, country filter, embedding model comparison | Next |
| 4. Answers | Cited answers and "I don't know", compared with using the whole handbook | |
| 5. App | Chat page showing sources and retrieved chunks | |
| 6. Results | Scores, failure analysis and demo | |

## How it works so far

```mermaid
flowchart LR
    A[29 handbook pages] --> B[Split by heading<br>and summary title]
    B --> C[951 chunks<br>under 512 tokens]
    C --> D[Embedding model<br>384 numbers each]
    D --> E[(Postgres<br>+ pgvector)]
    Q[Question] --> F[Embedding model]
    F --> G[Find the 5<br>closest chunks]
    E --> G
```

1. **Chunking** ([chunking.py](chunking.py)): each page is split at its headings and at the titles of its collapsible blocks. Every chunk keeps the path of titles above it, such as `GitLab Ireland Ltd > Health & Wellbeing > Eye Care`, so the country and topic become part of its meaning. Sections longer than the model's 512-token limit are split on line boundaries. Otherwise the model would silently ignore their ends.
2. **Embedding:** each chunk becomes 384 numbers that represent its meaning. Chunks on similar topics get similar numbers.
3. **Storage** ([ingest.py](ingest.py)): chunks and their numbers are saved in Postgres. Each page is stored with a hash of its text, so running ingest again only re-indexes pages that changed, and removes the chunks of deleted pages. Changing the chunking code re-indexes everything.
4. **Search** ([search.py](search.py)): the question is turned into numbers the same way, and Postgres returns the chunks closest to it.

### Example

```text
$ python search.py "Can I get money for new glasses in Ireland?"
0.705  GitLab Ireland Ltd > Health & Wellbeing > Eye Care > Coverage & Key Features
0.676  GitLab Ireland Ltd > Health & Wellbeing > Eye Care > How to Claim
0.658  GitLab BV (Netherlands) Benefits > Health & Wellbeing > Vision Reimbursement
0.635  GitLab Ireland Ltd > Commuter Benefits > Bike to Work & Tax Saver Schemes > Important Details
0.628  GitLab Ireland Ltd > Financial Security > Pension Plan > How to Enroll or Change Your Contributions
```

The score is how close in meaning each chunk is to the question, where 1 would be identical. (Each result also prints its source file, left out here.)

## Results

How often the right chunk is in the top 5 results (recall@5) on the practice questions:

| Version | Simple | Country | Table | Multi-page | Total |
|---|---|---|---|---|---|
| Stage 1: search by meaning only | 8 of 11 | 8 of 9 | 4 of 5 | 3 of 6 | **23 of 31 (74%)** |

- A multi-page question only counts if every chunk it needs is in the top 5.
- Four more practice questions can't be answered from the handbook. They are for stage 4, to test whether the system says "I don't know".
- 15 questions are held back in `questions_final.toml` and will be scored once, at the end. They show whether improvements work on questions the search was never adjusted for.
- With 31 questions, each one is worth about 3 points, so small differences between versions may be chance.

**How the questions were made:** AI models drafted them from the handbook pages without using the search. Every answer was then checked against its page in a separate AI review, and I checked a sample by hand.

### A known failure

For *"How many weeks of maternity leave do I get in the UK?"*, the top results are from the Netherlands, Belgium, Denmark and Singapore. The UK chunk with the answer is 9th. Embeddings treat countries as similar to each other, so the topic outweighs the country. It is now one of the test questions, and stage 3 will try keyword search and a country filter to fix it.

## What it uses

| Part | Tool | Why |
|---|---|---|
| Language | Python 3.12 | |
| Embeddings | [`BAAI/bge-small-en-v1.5`](https://huggingface.co/BAAI/bge-small-en-v1.5) via `sentence-transformers` | Small, free, and runs on a laptop CPU |
| Vector database | PostgreSQL 18 + [pgvector](https://github.com/pgvector/pgvector) | A normal database many companies already run, with vector search added |
| Environment | conda | Installs Python, Postgres and pgvector together, without admin rights |
| Exploration | Jupyter notebook ([stage1.ipynb](stage1.ipynb)) | Each step was tried here before it became a script |
| Answers (stage 4) | Claude API | Planned |

## The data

29 pages (about 71,000 words) from GitLab's public [handbook](https://handbook.gitlab.com/handbook/total-rewards/), fixed to one commit. They are hard to search well because:

- Benefits differ by country, so many pages look alike.
- Much of the detail sits in collapsible blocks with repeated titles such as "Leave Entitlement".
- Some questions need two pages, such as a global policy plus a country's own rules.

The handbook is GitLab's content and is not included in this repo. The script downloads it from GitLab.

## Get started

Tested on Linux. Needs `git` and `conda`. The environment takes about 2 GB.

```bash
./fetch_data.sh
conda env create -p ./.venv -f environment.yml
conda activate ./.venv
./db.sh start
python ingest.py
python search.py "Can I get money for new glasses in Ireland?"
```

The first `ingest.py` run takes about a minute. Later runs skip unchanged pages and finish in a few seconds. Postgres runs from inside the project folder and opens no network port. Stop it with `./db.sh stop`.

Score the search with `python score.py`.

Run the tests with `python test_ingest.py` and `python test_score.py`. They leave nothing behind in the database.

## Files

| File | What it does |
|---|---|
| [fetch_data.sh](fetch_data.sh) | Downloads the 29 handbook pages at a fixed commit |
| [db.sh](db.sh) | Starts and stops the project's own Postgres |
| [chunking.py](chunking.py) | Splits a page into chunks |
| [ingest.py](ingest.py) | Embeds the chunks and saves them, skipping unchanged pages |
| [search.py](search.py) | Prints the 5 closest chunks for a question |
| [test_ingest.py](test_ingest.py) | Tests for chunking, re-indexing and search |
| [questions.toml](questions.toml) | 35 practice questions with answers and sources |
| [questions_final.toml](questions_final.toml) | 15 held-back questions, scored once at the end |
| [score.py](score.py) | Scores search against the questions |
| [test_score.py](test_score.py) | Tests for the scoring rules |
| [stage1.ipynb](stage1.ipynb) | The notebook where stage 1 was built step by step |
