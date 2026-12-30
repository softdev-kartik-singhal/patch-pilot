# PatchPilot

**Engineering handbook and interview guide**

Kartik Singhal · MITS Gwalior · Implementation through `2e79e9d`

A maintainer has a bug report and a Git revision. Where should they start reading? PatchPilot returns up to five Python files with symbols, line ranges and matching evidence. A reviewer can inspect the exact source version, compare methods and reveal a historical fix.

![The synthetic 59-second report in the local workspace](workspace.png)

**The result to remember.** Offline fusion found a relevant file in 12 of 13 selected historical issues. BM25 did the same, with a different miss. Both learned models hit 13 of 13. Four training issues and a small test set make that last result exploratory.

**Reading guide.** Start with the walkthrough and build history. Use the stack, algorithms and API sections for a technical interview. Use the evaluation tables to defend the results. Finish with the live demo and oral questions. The printable edition includes seven additional practice sheets.

[Repository](https://github.com/softdev-kartik-singhal/patch-pilot) · [Evaluation CSV](evaluation.csv) · [Recorded offline run](release.json) · [Recorded dense run](codebert.json)

## 01 · Follow one bug from report to source

**Report T3.** A 59-second trip displays “0 minutes.” The user expects “1 minute.” Two independent choices produce the bad text.

1. The fixture manifest pins Trailbook at `e8e8085`. The indexer reads files from that commit. Uncommitted edits in a developer’s working directory cannot change the source behind this answer.
2. The parser records the function ranges. The tokenizer keeps `trip_summary` and also produces `trip` and `summary`. The issue contains both words.
3. BM25 searches a mapping from terms to matching chunks. The browser also compares sparse vectors and merges the file ranks. Each path appears once.
4. The reviewer opens the first result. It constructs the output with a fixed plural. Opening the second reveals integer division, which drops the remainder.
5. The reviewer can record a vote, compare the baseline and explicitly reveal the expected paths. The tool leaves the source untouched.

| CLI BM25 order | Function and lines | Selected matching terms | Score |
|---|---|---|---:|
| 1 · summary.py | trip_summary, 4–7 | trip, summary, label | 14.53554 |
| 2 · duration.py | elapsed_minutes, 1–3 | elapsed, round, seconds | 9.712279 |

The scores above come from [the fixture run](baseline.json). They measure BM25 relevance. The browser’s fusion scores use a different scale. Neither score estimates the probability that the file contains the bug.

### What a developer could change

For nonnegative integer seconds, `(seconds + 59) // 60` rounds up. Choose the singular suffix only when the result equals one. Test 0, 59, 60 and 61 seconds. The original fixture deliberately keeps both mistakes so the demo stays reproducible.

### Three interfaces

| Interface | Purpose |
|---|---|
| CLI | Index an approved committed Python subtree, search with BM25 or evaluate the fixture. |
| Browser | Review approved snapshots using offline fusion or BM25. Inspect source and submit feedback. |
| Study | Compare sparse and dense retrieval, fusion and reranking against frozen historical labels. |

## 02 · Build history and decisions

The workspace began empty. Each milestone answered a question the next stage depended on. Run `git show --stat <commit>` to inspect any step.

| Commit | What changed and why |
|---|---|
| `e8e8085` | Created nine Trailbook files, three reports and isolated fix labels. Freezing the source first made the initial revision reproducible. |
| `3bb02cf` | Added AST chunks, tokenization, BM25, CLI commands and fixture metrics. Established a CPU baseline before adding ML. |
| `176a2af` | Added setup notes, interview drills and automated checks. Full Git history keeps the old fixture reachable in CI. |
| `1680ceb` | Selected historical Flask and Requests cases. Pinned pre-fix commits, grouped duplicates and extracted labels in the evaluator. |
| `00416f6` | Added sparse cosine, the optional dense encoder and reciprocal rank fusion. File-level comparisons use the same chunk boundaries. |
| `aa646cc` | Trained a candidate reranker using separate Marshmallow development cases. Kept the test repositories out of training. |
| `0a88d63` | Added FastAPI, React, snapshot selection, source inspection and SQLite reviews. |
| `b75e1ea` | Measured held-out performance, path removal, candidate coverage and the missing-encoder fallback. |
| `46f0992` | Added explicit patch reveal and pinned the CodeBERT download. This is the source revision recorded in the dense run. |
| `16a1abb` | Recorded paired CPU studies, tests, demo instructions and portfolio material. |
| `c7b5ad2` | Added replay verification to detect changed rankings, missing cases and unexpected fallback. |
| `2e79e9d` | Tightened parameters, bounded request bodies, handled corrupt inputs and tested retry flows in Chrome. |

**Scope.** The project localizes likely files for maintenance issues. It does not write fixes, execute imported programs or claim that a highlighted line is the exact defect. GitHub holds the code and measured reports. The running app is local.

## 03 · Technology map

These are the principal tools and their actual jobs. Version numbers come from the repository’s lockfiles. Supporting libraries are listed in the linked manifests.

| Layer | Tools | Responsibility |
|---|---|---|
| Runtime | Python 3.12, venv, pip | Run the CLI, API, study and tests in an isolated environment. The recorded runs used 3.12.7. |
| Versioned source | Git, subprocess, pathlib | Resolve a commit, enumerate its subtree and read file objects. GitHub stores the project and serves selected historical objects. |
| Parsing | ast, re, hashlib | Track functions, classes and lines. Split identifiers and fingerprint normalized source with SHA-256. |
| Search | Counter, defaultdict, math | Count term frequencies, build postings, score BM25 and compute normalized sparse cosine using the standard library. |
| Commands and files | argparse, JSON, tempfile, CSV | Validate commands, write replaceable indexes, store reproducible reports and export comparable rows. |
| HTTP | FastAPI 0.170.4, Starlette 1.11.2, Uvicorn 0.58.0 | Define routes, handle requests, serve built assets and run the local ASGI server. |
| Input contracts | Pydantic 2.14.4 | Enforce field types, permitted values and bounds before ranking or feedback writes. |
| Local persistence | SQLite via sqlite3 | Store query metadata and the latest explicit review for a query and path. |
| Browser | React and React DOM 19.3.1 | Render the split view and manage selection, ranking, loading, errors and reveal state. |
| Frontend build | TypeScript 5.9.3, Vite 7.3.8, Node 22, npm | Check component and response types, bundle static assets and install the locked dependency tree. |
| Presentation | HTML, CSS, browser Fetch API | Accessible controls, responsive layout, highlighted lines and same-origin JSON requests. |

[Core Python lock](../requirements.lock) · [Web lock](../web/package-lock.json) · [Build targets](../Makefile)

## 04 · Experiments, testing and developer tools

| Tool | What it contributes |
|---|---|
| Hugging Face datasets server and curl | Download selected public SWE-bench rows. The fetch script checks IDs, revisions and hashes before preparing local history. |
| Microsoft CodeBERT base | Frozen code and natural-language model for the optional retrieval experiment. The project does not train its transformer weights. |
| Transformers 4.57.3 | Load the local tokenizer and model. Create padded token batches, attention masks and truncated inputs. |
| PyTorch 2.8.0 | Run inference on CPU, mask padding, pool token states into one vector and normalize the result. |
| NumPy 2.2.6 | Store, reload and stack source embeddings in stable row order. |
| FAISS CPU 1.12.0 | Search normalized vectors by exact inner product using IndexFlatIP. |
| scikit-learn 1.7.2 | Fit the optional balanced logistic reranker. The offline experiment uses its own deterministic Python optimizer. |
| time, statistics, resource, platform | Measure durations, aggregate metrics and record process memory and machine details. |
| pytest 8.4.2, FastAPI TestClient, HTTPX2 | Check algorithms, CLI behavior, API error responses, ownership, labels and recorded study results. |
| Ruff 0.13.2, mypy 1.18.2 | Check Python formatting, lint rules and type annotations. |
| Prettier 3.10.3 and TypeScript | Format frontend files and type-check the client before a production build. |
| Playwright Core 1.66.1 and local Chrome | Exercise the real browser at 1340 and 390 pixels, including deliberately failed requests and retries. |
| Make and GitHub Actions | Provide repeatable local commands and run the lightweight checks on pushes and pull requests. |

**Installation boundary.** A developer can demonstrate Trailbook without downloading a model. The historical data and ML packages are opt-in. The dense study used the [macOS lock](../requirements-ml-macos.lock). The [workflow](../.github/workflows/check.yml) builds the browser and runs Python checks. Browser smoke tests and heavy studies run separately.

## 05 · Architecture and storage

### Draw this in an interview

```text
Approved Git revision
  -> Python blobs -> AST chunks and line ranges
                     |-> BM25 postings -----------|
Report -> tokenizer -|                            |-> file ranks
                     |-> sparse or dense vectors -|      |
                                                         v
                        top 50 per list -> candidate union
                                      |-> rank fusion
                                      |-> logistic score (study)
                                              |
                 top five -> source view or evaluator
                    |                            ^
          optional review -> SQLite        patch labels
```

The evaluator derives the target set independently. Only the training pipeline uses development labels to learn features’ weights. During test scoring the code passes report text and pre-fix source features to the rankers. The patch is used for scoring and explicit historical reveal. See the [architecture diagrams](design.md).

### Where to look in the repository

| Files | What to inspect |
|---|---|
| `fixtures/` and `evaluator/` | Synthetic package, issues and pinned manifest. Evaluation labels, patch parser, inventory and metric functions stay separate. |
| `patchpilot/index.py` and `search.py` | Git filtering, chunk creation, tokenization, postings and BM25. |
| `hybrid.py`, `encoder.py` and `rerank.py` | Cosine, rank fusion, dense inference and supervised ordering inside patchpilot. |
| `patchpilot/api.py` and `validation.py` | Catalog, build lifecycle, HTTP routes, reviews, request bounds and error handling. |
| `study/` | Fetch, split, verify, train, benchmark, replay and export. |
| `web/src/` and `web/smoke.mjs` | Client state, UI styling and browser tests. |

### Data lifetime

The CLI writes `.patchpilot/index.json` through a temporary file and an atomic replacement. The API holds separate ready snapshots in memory. Restarting drops that memory. SQLite reviews survive. The ignored history directory holds exports and Git objects. The vectors directory holds reusable source embeddings. Raw query embeddings are never cached. Keep the cache private because indexed tokens can include source details.

## 06 · Indexing and BM25

### From Git to chunks

The indexer resolves the revision, lists tracked blobs and reads approved Python files without checking out or importing them. It ignores symlinks, common generated files, dependencies and likely secret files. These are heuristic filters. Use approved input. Limits are 200,000 bytes per eligible file and 4,000,000 bytes in total.

An abstract syntax tree describes code structure. Top-level functions, classes and direct methods get chunks. Module gaps preserve file-level material. Import text supplies context to definitions. Bodies include docstrings. Class and method ranges can overlap. Nested functions stay inside their parent. A syntax failure is recorded and the file is split into 40-line fallback windows.

Each chunk stores path, inclusive one-based start and end, symbol, body digest and tokens. `DateFormatter` contributes `dateformatter`, `date` and `formatter`. An inverted index maps each term to pairs of chunk ID and count. A query visits matching postings instead of scanning every source string.

### How a match becomes a score

Let N be chunk count, df the number containing the term, tf its count in one chunk and L the chunk length in tokens. The implementation uses natural logarithms.

```text
IDF  = ln(1 + (N - df + 0.5) / (df + 0.5))
norm = 0.25 + 0.75 × L / average_length
term = IDF × (2.2 × tf) / (tf + 1.2 × norm)
```

Sum contributions for distinct non-stopword query terms. Rare terms get more weight. Repetition gives diminishing returns. Length normalization limits the advantage of large chunks.

**Whiteboard calculation.** Suppose N = 12, df = 2, tf = 3 and the chunk has average length. IDF is ln(5.2), about 1.649. The contribution is 1.649 × 6.6 / 4.2 ≈ 2.59. These illustrative counts explain the formula.

Sort by descending score, path, start line and extraction order. Keep each file’s first chunk and retain up to 50 candidates. The public response stops at five. With P visited postings and M matching chunks, scoring and sorting cost about O(P + M log M), excluding tokenization and loading.

## 07 · Vector search and rank fusion

### The browser’s sparse engine

Each term receives weight `1 + ln(count)`. Divide by the vector’s Euclidean length. The dot product of two unit vectors equals cosine similarity. For example, [3, 4] normalizes to [0.6, 0.8]. Its similarity to [1, 0] is 0.6. Sparse cosine rewards overlap. BM25 additionally considers how rare a term is across chunks.

### The optional dense engine

1. Read the verified local CodeBERT checkpoint and tokenizer. Disable training and gradients. Use batches of up to eight source chunks.
2. Tokenize source bodies or the report with a 128-token limit including special tokens. Long function endings can disappear. Method chunks may recover details hidden in a truncated class.
3. The model emits a 768-dimensional state per token. Multiply each state by its attention mask, sum and divide by the number of non-padding positions. Padding contributes nothing. Normalize the pooled vector.
4. Cache source vectors by normalized body digest and encoder fingerprint. Build the FAISS matrix in chunk order. For a query, IndexFlatIP scores all rows exactly. Search costs O(N × 768) plus encoding and sorting.

Both vector methods retain the strongest positive chunk per file. An exact index removes approximate-neighbor error from the comparison. It does not guarantee that the embeddings express the maintenance task well.

### Combining the lists

Reciprocal rank fusion adds `1 / (60 + rank)` for every list containing the file. Ranks start at one. Missing files contribute zero. Equal sums break by ascending path. This avoids treating raw BM25 and cosine magnitudes as comparable.

| Example | BM25 | Vector | Fused score |
|---|---:|---:|---:|
| A | 1 | 10 | 0.03068 |
| B | 2 | 2 | 0.03226 |
| C | 3 | absent | 0.01587 |

B wins because agreement outweighs A’s first place. For a shared path, the merged row keeps BM25’s displayed evidence and range. The vector engine may have favored a different chunk. This is an important UI limitation.

## 08 · Historical evidence and leakage

**Leakage** means the prediction benefits from information unavailable when the report was filed. A post-fix symbol, an added test or the path from a patch can give the answer away. PatchPilot pins the snapshot and limits the query to `problem_statement`.

| Export field | Project use |
|---|---|
| repo and instance_id | Identify the repository and report. |
| base_commit | Read the pre-fix Git tree. The resolved SHA must match. |
| created_at | Normalize to UTC and order reports. This is a date proxy and may reflect pull-request timing. |
| problem_statement | Supply the report text and detect duplicates within the repository. |
| patch | Derive evaluation paths and supply the optional reveal view. |

### How many reports entered each stage?

| Data | Selection | Purpose |
|---|---|---|
| Trailbook | 3 synthetic cases | Check the plumbing, line ranges and repeatability. |
| Marshmallow | 7 development reports | Earliest 4 train, next 2 validate, final 1 reserved. |
| Flask | 6 historical reports | Held-out comparison. |
| Requests | 8 selected, 7 unique | Held-out comparison after removing one duplicate. |

Requests 2678 repeated 2674 after case folding and whitespace normalization. The earlier row was retained. This detects exact normalized matches and can miss paraphrases. Test reports stayed held out regardless of date. The release was a convenience sample from [SWE-bench](https://huggingface.co/datasets/SWE-bench/SWE-bench), independent of its official patch-generation benchmark.

### How the target set is formed

The evaluator reads non-test change headers, counts a rename against its old path, and records newly added files separately. Only paths with pre-fix chunks enter the recall denominator. Documentation, generated code and unindexed paths can therefore be relevant to a maintainer yet absent from the metric. A broad patch may also include unrelated edits.

The [test manifest](../study/cases.json) and [development manifest](../study/train.json) pin metadata and content hashes. The [inventory](../evaluator/inventory.json) records resolution and label availability.

## 09 · Training the reranker

A candidate is a file that appeared in either engine’s top 50. The union contains at most 100 distinct paths. Only files already in that set can move up. The model scores candidate rows independently and sorts the scores.

| Feature | Exact input to the model |
|---|---|
| Path overlap | Fraction of unique path tokens, excluding py, also present in the query. |
| Symbol match | One if the final lowercased symbol component is an exact query token. Otherwise zero. |
| BM25 | The candidate’s lexical score or zero when missing. |
| Vector | Its cosine score or zero when missing. |

The four training issues supplied 14, 12, 14 and 15 candidates. Five of 55 were labeled positive. The other 50 were hard negatives, meaning they were retrieved as plausible matches but absent from the labeled fixes. Some negatives can still be helpful files.

### From features to ordering

Training determines the mean and population standard deviation of each column. Subtract the mean and divide by the scale. Constant columns use scale one. Add a leading one for the intercept. Both implementations use balanced classes. The offline optimizer takes 500 gradient steps with L2 regularization. The optional solver uses scikit-learn with an explicit intercept column.

| Recorded coefficient | Sparse run | Dense run |
|---|---:|---:|
| Intercept | −1.747 | −1.772 |
| Path overlap | 1.314 | 1.299 |
| Symbol match | 0.869 | 0.883 |
| BM25 | 0.509 | 0.504 |
| Vector similarity | 0.052 | 0.115 |

Rank by the dot product of weights and transformed features. A sigmoid would preserve this order. Class balancing and the tiny sample make a displayed confidence percentage unjustified. The coefficients describe this training set. They do not establish a causal effect or prove that a feature will transfer.

**Why keep fusion?** The rerankers scored well on 13 issues, but one issue changes Hit@5 by about 7.7 percentage points. Changing the vector method also changed the optimizer. More independent cases are needed before replacing the default.

## 10 · API, state and error recovery

The browser fetches the approved catalog, requests a build, then polls its state. A successful build publishes the source, indexes and manifest together. The UI uses the returned path and revision to open the highlighted code. Switching snapshots clears the previous search. The [API contract](workspace.md) has request examples.

| Route | Expected behavior |
|---|---|
| GET `/samples` | Return approved reports and revision IDs. Without the optional export, Trailbook remains available. |
| POST `/snapshots` | Accept only a snapshot ID. Return 202 and a build ID. Requests for the same ready snapshot reuse it. |
| GET `/snapshots/{key}` | Show idle, building, ready or failed. A ready manifest includes the SHA, versions and parse failures. |
| POST `/rank` | Accept snapshot, issue, optional k and method. Return ranked files, BM25 baseline, query ID and timing. |
| GET `/source/{key}` | Take exactly one path query parameter and read it from that snapshot’s source dictionary. |
| POST `/reveal/{key}/{issue}` | Require the exact sample query. Return synthetic paths or historical paths and escaped diff text in the UI. |
| POST `/feedback` | Require an owned query ID, a returned path and useful, irrelevant or unsure. Replace the previous vote. |

### Try a valid request

After building Trailbook through the browser, submit this body to `POST /rank` using the interactive API docs.

```json
{"snapshot":"trailbook","issue":"DateFormatter","k":3,"method":"bm25"}
```

Expect `dates.py`, lines 4–8, at the top. Boolean, string and fractional limits fail. Reports must contain 1–4096 characters and some non-whitespace text. Strict JSON validation rejects duplicate and unknown fields.

**Recovery map.** A 404 indicates an unknown or inaccessible result. A 409 means the snapshot is not ready. A 413 exceeds 64 KiB. A 422 calls for corrected input. A 503 can indicate unavailable SQLite or reveal data. The browser applies a 15-second timeout per request. A random session cookie ties reviews to a query. This local setup has no multi-user account system.

## 11 · Evaluation from first principles

The unit is one issue at one base commit. Let G be the set of retrievable labeled files, R the first five distinct returned paths and r the first relevant rank within R.

| Measure | Calculation | Question it answers |
|---|---|---|
| Hit@5 | 1 if G and R intersect, else 0 | Did the maintainer get at least one useful starting point? |
| Recall@5 | Count of distinct paths shared by G and R divided by the size of G | How much of a multi-file fix was covered? |
| RR@5 | 1/r for a hit and zero on a miss | How early did the first relevant file appear? |
| MRR@5 | Mean RR@5 across issues | Across issues, how quickly is the first useful result found? |
| Candidate recall | Fraction of G present in the two top-50 lists combined | Was the final ranker given the necessary files? |
| p50 and p95 | Sorted time at position ceil(p × n) | What was typical and what was slow? |

The study averages each issue’s recall equally. A file from a large patch does not automatically receive the same weight as a single-file issue.

### Two worked examples

**Illustrative.** Relevant files at ranks 2 and 8 yield Hit@5 = 1, Recall@5 = 1/2 and RR@5 = 1/2. A cutoff miss yields zero reciprocal rank. If a second issue has a complete miss, average hit is 0.5, average recall is 0.25 and MRR is 0.25.

**Observed.** On Flask 4074, offline fusion put a relevant file first but recovered only two of four relevant paths. RR@5 was 1 and Recall@5 was 0.5. The offline reranker also put one first and recovered three of four. That distinction disappears if you report only Hit@5.

### Which metrics belong here?

PatchPilot returns a short ordered list. A confusion matrix requires a defined classification threshold or a declared candidate universe. The recorded study evaluates ranking. It provides no measured precision, calibrated confidence, developer time savings or percentage of bugs automatically fixed.

## 12 · Evaluation matrix

Thirteen held-out reports, original query text, one measurement per issue and method. Times are milliseconds for in-memory ranking. Dense logistic uses CodeBERT features and scikit-learn. Offline logistic uses sparse cosine features and the Python optimizer.

| Method | Hits | Recall@5 | MRR@5 | p50 | p95 |
|---|---:|---:|---:|---:|---:|
| BM25 | 12/13 | 0.859 | 0.641 | 0.68 | 1.86 |
| Sparse cosine | 12/13 | 0.878 | 0.650 | 1.62 | 3.90 |
| Offline fusion | 12/13 | 0.859 | 0.635 | 2.23 | 5.78 |
| Offline logistic | 13/13 | 0.955 | 0.692 | 3.68 | 10.72 |
| BM25, dense run | 12/13 | 0.859 | 0.641 | 1.31 | 2.62 |
| CodeBERT | 8/13 | 0.526 | 0.391 | 55.83 | 63.72 |
| Dense fusion | 10/13 | 0.622 | 0.679 | 57.29 | 64.78 |
| Dense logistic | 13/13 | 0.955 | 0.731 | 60.72 | 66.86 |

### Repository breakdown

Cells show hits / mean recall / MRR at depth five. BM25 ranked identically in the two studies. The runs have different timings.

| Method | Flask · 6 issues | Requests · 7 issues |
|---|---:|---:|
| BM25 | 5 / 0.694 / 0.750 | 7 / 1.000 / 0.548 |
| Sparse cosine | 6 / 0.903 / 0.833 | 6 / 0.857 / 0.493 |
| Offline fusion | 6 / 0.861 / 0.792 | 6 / 0.857 / 0.500 |
| Offline logistic | 6 / 0.903 / 0.833 | 7 / 1.000 / 0.571 |
| CodeBERT | 2 / 0.222 / 0.125 | 6 / 0.786 / 0.619 |
| Dense fusion | 4 / 0.431 / 0.472 | 6 / 0.786 / 0.857 |
| Dense logistic | 6 / 0.903 / 0.917 | 7 / 1.000 / 0.571 |

**Reading the result.** Dense fusion scored higher MRR than offline fusion while hitting fewer cases. It often put a relevant file very early on Requests but lost coverage on Flask. Average rank quality and breadth of coverage can move in opposite directions.

## 13 · Issue-by-issue matrix

The cells are the first relevant rank within the first five results. A dash means no hit. The first three columns after BM25 use sparse vectors. The last three use dense vectors. LR denotes logistic regression and RRF denotes reciprocal rank fusion.

| Issue | BM25 | Sparse | RRF | LR | Dense | RRF-D | LR-D |
|---|---:|---:|---:|---:|---:|---:|---:|
| Flask 4074 | 1 | 1 | 1 | 1 | — | 3 | 1 |
| Flask 4160 | 1 | 1 | 1 | 2 | — | — | 2 |
| Flask 4642 | 1 | 1 | 1 | 1 | 2 | 1 | 1 |
| Flask 4935 | 2 | 2 | 2 | 2 | 4 | 1 | 1 |
| Flask 4992 | 1 | 1 | 1 | 1 | — | 2 | 1 |
| Flask 5014 | — | 2 | 4 | 1 | — | — | 1 |
| Requests 2413 | 2 | 1 | 2 | 1 | 2 | 1 | 1 |
| Requests 2674 | 1 | 2 | 1 | 3 | 3 | 1 | 3 |
| Requests 2873 | 4 | 5 | 4 | 3 | 1 | 1 | 3 |
| Requests 2931 | 3 | — | — | 3 | — | — | 3 |
| Requests 3362 | 2 | 2 | 2 | 2 | 1 | 1 | 2 |
| Requests 3738 | 1 | 1 | 1 | 1 | 1 | 1 | 1 |
| Requests 5087 | 4 | 4 | 4 | 2 | 2 | 1 | 2 |

### How to audit the table

Download [evaluation.csv](evaluation.csv). Filter by run (offline or dense), variant (original or no_paths) and method (bm25, vector, fusion or logistic). This gives 13 rows. Average hit_at_5, recall_at_5 and rr_at_5. Divide elapsed_ns by one million for milliseconds. Rank columns contain the predicted paths in order. A blank first-hit field means a miss at five.

The export contains 13 issues × 2 runs × 2 variants × 4 methods = 208 rows. Those are repeated observations of the same issues. Counting them as 208 independent bugs would exaggerate the evidence.

**Rebuild the CSV** with `python -m study.matrix > docs/evaluation.csv` from the repository root. It reads only the saved reports. Reproducing the actual model runs requires the separate replay command.

## 14 · Cost, controls and limitations

The recorded runs used Python 3.12.7 on an Apple Silicon Mac. Peak resident set size measures the Python process across a whole run. It excludes Git subprocesses. Median index times cover the held-out cases.

| Cost | Offline | Dense |
|---|---:|---:|
| Whole experiment | 6.26 s | 127.96 s |
| Peak process memory | 44.7 MiB | 753.6 MiB |
| Fresh interpreter and study import | 50 ms | 124 ms |
| Encoder load | Deliberately unavailable | 18.61 s |
| Median Git read and parse | 323 ms | 471 ms |
| Median BM25 construction | 7.94 ms | 7.94 ms |
| Median vector construction | 7.51 ms | 2,226 ms |

**Timing interpretation.** The run started with an empty dense vector cache, then reused unchanged bodies across revisions. The release recorded 2,561 distinct source embeddings including development cases. A warm replay can be much faster. The 13-case nearest-rank p95 is the maximum. None of the reported query times includes browser rendering, network transfer or SQLite writes.

### What did the controls show?

- **Validation.** Two Marshmallow validation reports yielded Hit@5 of 1 for every method. Rerankers reached mean recall 1.0. The other methods reached 0.75. The sample is too small for reliable model selection.
- **Path removal.** Removing explicit Python filenames changed four held-out reports. Offline logistic MRR fell from .692 to .654 and dense logistic from .731 to .692. Their Hit@5 and recall stayed the same. Symbol clues remained.
- **Candidate coverage.** Both unions reached 1.0 recall. There were only 14–22 indexed files per test case. A top-50 list per engine makes this an easy coverage test.
- **Fallback.** The offline experiment deliberately pointed to a missing folder. The dense run used the verified model and recorded no fallback. Both completed without failed cases.
- **External validity.** The sample spans only two test repositories. Patch labels are noisy and CodeBERT pretraining may overlap with public code. A stronger follow-up would freeze new repositories, larger candidate sets and later issues before choosing parameters.

## 15 · How to run and verify the project

### Fresh setup on a Mac

Use Git, Python 3.12, Node 22.18 or later in the 22 series, npm and Make. Clone the full history so the fixture commit is reachable.

```sh
git clone https://github.com/softdev-kartik-singhal/patch-pilot.git
cd patch-pilot
make setup
make check
make demo
make serve
```

Open [the browser workspace](http://127.0.0.1:8017/) and [local API docs](http://127.0.0.1:8017/docs). Expect the trip report. With the server running, use `make smoke` from a second terminal in a disposable checkout with Chrome. It writes test votes. Stop the server with Ctrl+C before changing available history.

### Historical study and optional ML

```sh
source .venv/bin/activate
make history
python -m study.train
make -s study > .patchpilot/offline-check.json
python -m pip install -r requirements-ml-macos.lock
python -m study.model
make verify-release
```

The model command explicitly downloads about 499 MB of weights. Additional packages and the historical repositories need disk space. Restart the web server after fetching history. Expect 14 snapshot choices including the synthetic fixture. See the [study guide](../study/README.md) for the frozen download and split rules.

### Verification checklist

| Action | What to inspect |
|---|---|
| `make check` | Frontend build, lint, formatting, Python types and pytest. |
| `make demo` | Twelve chunks, zero parse failures and three synthetic first hits. |
| `make smoke` | Desktop and phone widths, feedback, reveal, no results and retries. |
| `make verify-release` | Fifteen cases per run across both query variants. Ranking or fallback drift must fail. |
| `git status -sb` | Local caches and study data should stay untracked and ignored. |

The lightweight GitHub workflow runs on push and pull request. A passing workflow covers the build and automated tests. The heavier replays and browser checks are distinct evidence.

## 16 · Debugging stories you can defend

### A ranking failure in Requests 2931

**Observation.** The maintainer’s relevant file appeared third under BM25 but disappeared from offline fusion’s first five.

**Investigation.** Check the pre-fix revision, then inspect the candidate union. It contained all 14 indexed files and covered the target. The parser and first-stage search had found the file. The sparse list favored different files and reciprocal rank fusion promoted paths supported by both lists.

**Outcome.** The learned reranker placed the relevant file third. The workspace retains a visible BM25 baseline so a reviewer can recover the lead. Flask 5014 shows the other direction. BM25 missed the fix and sparse fusion ranked it fourth. Neither method dominates.

**Follow-up.** To prove how rank fusion changed the order, capture each engine’s full rank and each reciprocal contribution before truncating to five. The saved reports contain only final top-five lists and aggregate candidate coverage. Avoid inventing an exact hidden rank.

### An API failure and a regression test

**Observation.** The API accepted true, a numeric string and a floating-point value for the integer result limit. Some malformed inputs triggered a server error while producing the validation response.

**Investigation.** Send controlled inputs through the test client. Inspect status codes and confirm that error bodies never reproduce private issue text. Validation and serialization both matter.

**Change.** Enforce strict types, forbid extra fields, reject repeated JSON keys and bound the body before decoding. Return safe messages from the validation handler. Simulate storage failures and missing label files and check for a recoverable response.

**Verification.** At commit `2e79e9d`, 67 Python tests passed. Chrome recovered from injected 503 responses during ranking, feedback, source loading and reveal at 1340 and 390 pixels. The live server returned 422 for a Boolean limit. See [validation tests](../tests/test_validation.py) and [browser checks](../web/smoke.mjs).

## 17 · Interview rehearsal

### A 45-second answer

“PatchPilot helps a developer decide where to start reading when a bug report arrives. I chose a fixed Git revision because a moving checkout makes line numbers unreliable. The tool parses Python into functions and classes and ranks files with BM25 and vector search. You can see the matching lines, compare with keyword search and reveal a historical patch. I tested it on 13 selected Flask and Requests issues. Offline fusion found at least one relevant file in 12. Both learned rerankers hit all 13, but only four issues supplied training data. I kept the simple baseline visible because it recovered a file that fusion missed.”

### Two-minute live demo

| Time | Steps and talking points |
|---|---|
| 0–20 s | Show the revision and 59-second report. Ask what the expected display should be. |
| 20–45 s | Open both files, explain rounding and pluralization, vote on one result and reveal the expected files. |
| 45–75 s | Switch to Requests 2931. Read the report, inspect fusion results and expand the BM25 baseline. |
| 75–100 s | Reveal the historical patch. Explain why a file at keyword rank three can vanish after fusion. |
| 100–120 s | Return to the matrix. Explain that 12/13 measures at least one useful file in five suggestions. Mention the small sample and next experiment. |

### Keep the claims precise

- Say “file localization” when describing the output. The system does not execute a repair or verify that a patch passes tests.
- Say “used frozen CodeBERT and trained logistic regression” when describing the ML work. The encoder stayed frozen.
- Say “13 selected held-out cases.” Neither 13/13 Hit@5 nor 100% candidate recall means perfect recall of every changed file.
- Describe your own contributions accurately. Be ready to explain or change a function live and discuss any development assistance you used.

[Resume bullets and deployment options](portfolio.md) · [First ten questions](interviews/session.md) · [Next 25 questions](interviews/release.md)

## 18 · Questions an interviewer may push on

**Why use fusion when its MRR is lower than BM25?** The two methods gave complementary hits. Fusion demonstrates another ordering, and the UI preserves keyword search. For a latency-sensitive CLI I would keep BM25. The data does not establish an overall fusion win.

**Why did the larger encoder perform worse?** The run establishes lower standalone Hit@5. Truncation, mean pooling and domain mismatch are plausible explanations. I would vary one factor at a time on a separate validation set before assigning a cause.

**How could accuracy be 100% and recall below 100%?** The 100% figure is Hit@5. One matching file satisfies a hit. A four-file fix with three retrieved files gives 0.75 recall even if the first result is correct.

**What would you change for 100,000 files?** First profile parsing, posting lookups and vector scans. Cache unchanged chunks, persist versioned postings and compare approximate retrieval against exact FAISS using candidate recall. Move builds into workers and publish completed snapshots atomically.

**What would you change for a team?** Add authenticated identities, repository permissions, shared durable manifests, a retention policy, request limits, observability and tested backups. Keep raw reports out of logs. The current browser session and SQLite design target local use.

**What happens if a model is missing?** The browser still uses local sparse retrieval. The study records the fallback reason. A dense replay fails if the encoder fingerprint or fallback state differs from the saved reference.

### Practice plan

1. **First pass, 15 minutes.** Read the opening example and draw the architecture from memory. Locate the parser and ranker in the repository.
2. **Second pass, 20 minutes.** Work the BM25 and fusion examples on paper. Calculate three evaluation metrics and explain one failure without opening the answers.
3. **Final pass, 15 minutes.** Run the demo against a timer. Explain the limitations, show the regression tests and propose one follow-up experiment with a measurable success criterion.

The phase-by-phase drills include 35 additional questions, seven worked whiteboard problems and seven independent exercises.
