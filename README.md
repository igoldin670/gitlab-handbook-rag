<img src="web/logo.svg" alt="" width="72" height="72">

# GitLab Handbook RAG

[![Tests](https://github.com/igoldin670/gitlab-handbook-rag/actions/workflows/tests.yml/badge.svg?branch=main)](https://github.com/igoldin670/gitlab-handbook-rag/actions/workflows/tests.yml)

Ask questions about GitLab's pay, benefits and time-off policies, and get answers that cite the page they came from.

I'm building this to learn how retrieval-augmented generation (RAG) works from the inside. Retrieval is written by hand, without a RAG framework, and each change is measured against a fixed set of test questions.

**Result:** on 15 questions held back until the end, a small model on my laptop answered **12 correctly (80%)**, as graded by a stronger model. Search found the right text for 11 of the 13 that the handbook can answer. Nothing is sent to an online service to answer a question. [See the final exam and its 3 mistakes](#final-exam).

![The chat page. On the left, an answer with numbered sources. On the right, a 3D map of all 951 handbook chunks, with paths from the question to the 5 chunks the search found.](assets/app.png)

*Each point is one chunk of the handbook, placed by meaning. Colored paths join the question to the 5 chunks the search found. Filled numbers are cited in the answer.*

**Demo (46 seconds, no sound):**

https://github.com/user-attachments/assets/a773683e-94bc-41fd-ab9f-35ce3eb7654b

## How it works

RAG means **finding the right text first, then giving it to a language model to answer from**. Here is what happens to one real question:

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="assets/how-it-works-dark.svg">
  <img src="assets/how-it-works-light.svg" alt="How it works. Once, before anyone asks: read 29 pages, split them into 951 chunks, turn each chunk into 384 numbers, and save them in Postgres. Every time someone asks: turn the question into numbers, keep only chunks about the country it names, and find the 5 closest. A model on my laptop then reads only those 5 chunks and writes the answer with its source: up to 52 weeks, with the first 39 paid." width="100%">
</picture>

The numbers in steps 3 and 6 are the real first six for this question and the chunk that answers it. The map in step 8 is a sketch, because the real one has 384 dimensions instead of 2.

1. **Chunking** ([chunking.py](chunking.py)): each page is split at its headings and at the titles of its collapsible blocks. Every chunk keeps the path of titles above it, such as `GitLab Ireland Ltd > Health & Wellbeing > Eye Care`, so the country and topic become part of its meaning. Sections longer than the model's 512-token limit are split on line boundaries. Otherwise the model would silently ignore their ends.
2. **Embedding:** each chunk becomes 384 numbers that represent its meaning. Chunks on similar topics get similar numbers.
3. **Storage** ([ingest.py](ingest.py)): chunks and their numbers are saved in Postgres. Each page is stored with a hash of its text, so running ingest again only re-indexes pages that changed, and removes the chunks of deleted pages. Changing the chunking code re-indexes everything.
4. **Search** ([search.py](search.py)): the question is turned into numbers the same way, and Postgres returns the chunks closest to it. If the question names a country, chunks about other countries are skipped ([countries.py](countries.py)).

5. **Answer** ([answer.py](answer.py)): the 5 chunks are numbered and sent to a small language model with the question. Its rules are to use only those chunks, cite each fact, never use one country's rule for another, and say "I don't know" if the answer isn't there.

### Example

```text
$ python answer.py "How much can I claim for computer glasses in Ireland?"

In Ireland, you can claim up to €140 for computer glasses if they are medically required for VDU use [1]. To claim, submit eligible costs through VHI first, then submit remaining receipts via Navan and email your prescription to total-rewards@gitlab.com [2].

[1] GitLab Ireland Ltd > Health & Wellbeing > Eye Care > Coverage & Key Features
[2] GitLab Ireland Ltd > Health & Wellbeing > Eye Care > How to Claim
```

The search on its own shows the chunks and how close they are:

```text
$ python search.py "Can I get money for new glasses in Ireland?"
0.705  GitLab Ireland Ltd > Health & Wellbeing > Eye Care > Coverage & Key Features
0.676  GitLab Ireland Ltd > Health & Wellbeing > Eye Care > How to Claim
0.635  GitLab Ireland Ltd > Commuter Benefits > Bike to Work & Tax Saver Schemes > Important Details
0.628  GitLab Ireland Ltd > Financial Security > Pension Plan > How to Enroll or Change Your Contributions
0.626  GitLab Ireland Ltd > Financial Security > Pension Plan > NEW (January 2026) - Pension Auto Enrolment Regulation
```

The score is how close in meaning each chunk is to the question, where 1 would be identical. (Both commands also print each source file, left out here.)

## Progress

| Stage | What it adds | Status |
|---|---|---|
| 0. Repo | Pinned data download | ✅ Done |
| 1. Basic search | Chunking, embeddings, Postgres with pgvector | ✅ Done |
| 2. Test set | 50 questions with known answers, 15 held back until the end | ✅ Done |
| 3. Better search | Country filter, after also testing keyword search, reranking and a larger embedding model | ✅ Done |
| 4. Answers | Cited answers and "I don't know" from a model on a laptop, after also testing query rewriting and two other models | ✅ Done |
| 5. App | Chat page with a 3D map of every chunk, showing what the search found and what the answer cites | ✅ Done |
| 6. Results | Final exam, failure analysis, automated test runs and demo video | ✅ Done |

## Results

### Final exam

I improved the system using 35 practice questions, so those scores could be flattering. Another 15 questions were set aside and scored once, after every choice was made:

| | Practice questions | Final exam |
|---|---|---|
| Search found the right text | 27 of 31 (87%) | **11 of 13 (85%)** |
| Answer was right | 27 of 35 (77%) | **12 of 15 (80%)** |

- **The scores held up on new questions.** But 15 is a small test: the true share of right answers could plausibly be anywhere from 55% to 93% (95% Wilson interval).
- **Both questions that the handbook can't answer** got an "I don't know".
- **The grades were checked.** GPT-6.1 Terra graded the answers, and a second AI review of all 15 agreed with every grade. Every answer is in [answers_final.json](answers_final.json).

The 3 wrong answers:

| Question | What went wrong | Kind of failure |
|---|---|---|
| How do I correct a time-off entry from two months ago? | The 30-day limit for editing was in the text, but the model said two months ago was less than 30 days. | Answer: wrong reasoning |
| For computer glasses in the Netherlands and Ireland, what do I send to Total Rewards, and what comes before the Navan claim? | Both pages were found. The model said to email the Irish receipts, which should go through Navan. | Answer: mixed up two steps |
| Who is GitLab's Principal Compensation Partner? | The right chunk ranked 38th. The model answered "Compass", which is where to send compensation questions, not a person. | Search, and then no "I don't know" |

The third is the most serious, because the model made up an answer when the text wasn't there. Search probably missed it because the name sits in a table of 10 people with different jobs. All 10 share one set of numbers, so no single job stands out.

One right answer was partly luck. Search missed the chunk that explains which company value fits a bonus, but another chunk listed the values and the model picked the right one.

I haven't changed the system to fix these. Doing that and scoring the same 15 again would turn them into practice questions. With a fresh set of questions, I would first try:

1. **Splitting tables into rows**, so each person or job gets its own numbers.
2. **Checking each answer against its sources** before showing it, and replacing unsupported ones with "I don't know".

### Search

How often the right chunk is in the top 5 results (recall@5) on the practice questions:

| Version | Simple | Country | Table | Multi-page | Total |
|---|---|---|---|---|---|
| Stage 1: search by meaning only | 8 of 11 | 8 of 9 | 4 of 5 | 3 of 6 | 23 of 31 (74%) |
| Stage 3: with the country filter | 8 of 11 | 9 of 9 | 5 of 5 | 5 of 6 | **27 of 31 (87%)** |

- A multi-page question only counts if every chunk it needs is in the top 5.
- Four more practice questions can't be answered from the handbook. They test whether the system says "I don't know".
- With 31 questions, each one is worth about 3 points, so small differences between versions may be chance.

**How the questions were made:** AI models drafted them from the handbook pages without using the search. Every answer was then checked against its page in a separate AI review, and I checked a sample by hand.

### Answers

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="assets/stage-4-answers-dark.svg">
  <img src="assets/stage-4-answers-light.svg" alt="27 of 35 answers are right. When search found the text, 23 of 27 answers were right. When search missed it, 0 of 4 were. All 4 questions that the handbook can't answer got an I don't know." width="100%">
</picture>

- **The grader is a stronger model** (GPT-6.1 Terra), which compares each answer with the correct one. I graded 5 answers by hand first. It agreed with only 2 of my grades, because it marked answers down for leaving out details nobody asked about. After I rewrote its instructions, it agreed with all 5.
- **The score moves a little.** Grading the same answers again usually changes it by 1 or 2 questions, and sometimes by up to 4.
- **The 4 mistakes made with the right text in hand** include saying "Yes, you qualify" and then explaining why you don't. The model commits to a verdict before working it out.

### What I tried in stage 3

Each idea was scored on the same questions, one at a time:

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="assets/stage-3-scores-dark.svg">
  <img src="assets/stage-3-scores-light.svg" alt="Bar chart of questions found, out of 31. Meaning only: 23. The country filter: 27, the version that was kept. The table below has every score." width="100%">
</picture>

| Search | Found | Kept? |
|---|---|---|
| Meaning only | 23 of 31 | |
| Meaning + keyword search, equal weight | 21 | No |
| Meaning + keyword search, keywords at 0.25 | 24 | No |
| Meaning + reranking the top 10 | 24 | No: 2 seconds slower per question on a laptop CPU |
| **Meaning + country filter** | **27** | **Yes** |
| Country filter + keyword search at 0.25 | 27 | No: fixed one question, broke another |
| Country filter + reranking the top 10 | 27 | No: fixed one question, broke another |
| Country filter + a larger embedding model | 26 | No |

The most common failure was the right topic in the wrong country. "How many weeks of maternity leave do I get in the UK?" returned the Netherlands first and the UK 9th, because embeddings treat countries as similar to each other. Each chunk is now stored with the countries it is about, and a question that names countries skips chunks about other ones. The UK answer is now first.

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="assets/country-filter-dark.svg">
  <img src="assets/country-filter-light.svg" alt="For the UK maternity question, the top 5 used to be the Netherlands, Belgium, Denmark and Singapore twice, with the UK answer 9th. With the country filter, the UK answer is 1st." width="100%">
</picture>

**Limits:**

- The filter was built after looking at these failures, so 27 could have been optimistic. The final exam came out close to it (85% against 87%), including 4 of 4 country questions.
- It only helps when the question names a country.

### What I tried in stage 4

Better search doesn't always mean better answers. Each version answered all 35 practice questions, and the grader marked each set three times:

| Version | Text found | Answers right |
|---|---|---|
| **5 chunks from the question (kept)** | 27 of 31 | 27, 27, 28 of 35 |
| 5 chunks from a rewritten question | 28 | 25, 26, 24 |
| 5 chunks from each | 29 | 27, 27, 28 |
| 10 chunks from the question | 28 | 26, 27, 29 |
| Rule: "facts first, conclusion last" | 27 | 28 to 29 (four gradings) |

Rewriting turns "covering my manager's job" into "temporary manager coverage" and finds the bonus formula, but the small model then makes new mistakes with the extra text.

I also tried two other models that fit in 6 GB of graphics memory, with the same 5 chunks:

| Model | Answers right, of 35 | Seconds per answer |
|---|---|---|
| **Qwen3.5 4B (kept)** | 27, 27, 28 | 1.4 |
| Qwen3.5 9B | 24, 26, 28 | 2.6 |
| Qwen3.8 4B distill, which thinks before answering | 23 to 28 (two runs, graded nine times in total) | 2.8 |

These results only show that neither model is clearly better. I had also planned to compare this with putting the whole handbook in the prompt, but that much text doesn't fit in 6 GB of graphics memory.

These experiments ran on an older llama.cpp (build 8681). The kept version scored 27 again on 1.3.0.

### A known search failure

Three of the four remaining practice misses use different words from the handbook. "How much extra do I get paid for covering my manager's job?" doesn't find the section on "interim roles". Neither keyword search nor the larger embedding model fixed these. Rewriting the question first fixes this one, but not the other two.

## What it uses

| Part | Tool | Why |
|---|---|---|
| Language | Python 3.12 | |
| Embeddings | [`BAAI/bge-small-en-v1.5`](https://huggingface.co/BAAI/bge-small-en-v1.5) via `sentence-transformers` | Small, free, and runs on a laptop CPU |
| Vector database | PostgreSQL 18 + [pgvector](https://github.com/pgvector/pgvector) | A normal database many companies already run, with vector search added |
| Environment | conda | Installs Python, Postgres and pgvector together, without admin rights |
| Exploration | Jupyter notebook ([stage1.ipynb](stage1.ipynb)) | Each step was tried here before it became a script |
| Answers | [Qwen3.5 4B](https://huggingface.co/unsloth/Qwen3.5-4B-GGUF) via [llama.cpp](https://github.com/ggml-org/llama.cpp) 1.3.0 | Free, private, and fits a laptop graphics card with 6 GB |
| Grading | GPT-6.1 Terra via the Codex CLI | A stronger model from a different company, so it isn't marking its own work |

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

To get written answers, unpack [llama.cpp 1.3.0](https://github.com/ggml-org/llama.cpp/releases/tag/b13865) into `.llama`. This build works on most graphics cards:

```bash
mkdir -p .llama
curl -L https://github.com/ggml-org/llama.cpp/releases/download/b13865/llama-b13865-bin-ubuntu-vulkan-x64.tar.gz | tar xz -C .llama --strip-components=1
```

Start the model in one terminal and ask in another. It runs on your own computer, so there is no account or cost per question. The first start downloads 2.7 GB.

```bash
./model.sh
python answer.py "How much can I claim for computer glasses in Ireland?"
```

For the chat page, keep `./model.sh` running, start the app and open <http://127.0.0.1:8000>. Only your own computer can open it. After running `ingest.py` again, restart the app to redraw its map.

```bash
python app.py
```

Score the search with `python score.py`, and the written answers with `python score_answers.py`. The second one needs the model running and the [Codex CLI](https://github.com/openai/codex) signed in, because GPT-6.1 Terra does the grading.

Run the tests with `python test_ingest.py`, `python test_score.py`, `python test_answer.py` and `python test_app.py`. They leave nothing behind in the database. GitHub also runs them on a clean computer for every pull request and every change to `main`, after installing the project with the steps above ([tests.yml](.github/workflows/tests.yml)).

## Files

| File | What it does |
|---|---|
| [fetch_data.sh](fetch_data.sh) | Downloads the 29 handbook pages at a fixed commit |
| [db.sh](db.sh) | Starts and stops the project's own Postgres |
| [chunking.py](chunking.py) | Splits a page into chunks |
| [countries.py](countries.py) | Spots which countries a question or chunk is about |
| [ingest.py](ingest.py) | Embeds the chunks and saves them, skipping unchanged pages |
| [search.py](search.py) | Prints the 5 closest chunks for a question |
| [model.sh](model.sh) | Runs the answering model (Qwen3.5 4B) on your computer |
| [answer.py](answer.py) | Answers a question from the 5 chunks and names its sources |
| [app.py](app.py) | The chat page's server: the map, the search and the answer |
| [web/](web) | The chat page. [DESIGN.md](web/DESIGN.md) explains its design system. The map uses [three.js](https://threejs.org) (MIT license) |
| [test_app.py](test_app.py) | Tests for the chat page's server |
| [test_answer.py](test_answer.py) | Tests for the prompt and the source numbers |
| [test_ingest.py](test_ingest.py) | Tests for chunking, re-indexing and search |
| [questions.toml](questions.toml) | 35 practice questions with answers and sources |
| [questions_final.toml](questions_final.toml) | The 15 final exam questions, scored once at the end |
| [score.py](score.py) | Scores search against the questions |
| [score_answers.py](score_answers.py) | Scores the written answers, using a stronger model as the grader |
| [answers.json](answers.json) | Every practice answer and grade from the latest run |
| [answers_final.json](answers_final.json) | Every final exam answer and grade |
| [test_score.py](test_score.py) | Tests for the scoring rules |
| [keyword_try.py](keyword_try.py), [hybrid_try.py](hybrid_try.py), [rerank_try.py](rerank_try.py), [embedding_try.py](embedding_try.py) | Stage 3 experiments that were not kept |
| [rewrite_try.py](rewrite_try.py) | Stage 4 experiment: rewriting the question before searching |
| [assets/make_visuals.py](assets/make_visuals.py) | Draws the pictures in this README |
| [stage1.ipynb](stage1.ipynb) | The notebook where stage 1 was built step by step |

## Credits

Unofficial learning project, not affiliated with GitLab Inc. GITLAB is a trademark of GitLab Inc. in the United States and other countries and regions.

The handbook pages come from the [GitLab handbook](https://handbook.gitlab.com). The chat page's 3D map uses [three.js](https://threejs.org).
