# Release study

**Keep offline rank fusion in the workspace, with BM25 available directly.** The two methods each hit 12 of 13 issues and missed different cases. Both experimental rerankers hit all 13, but training used only four reports and five positive file examples. That is insufficient evidence for switching the default. Dense retrieval alone missed five issues and costs more to run.

## Evidence

The study covers selected SWE-bench maintenance reports. It is independent of the official benchmark. [Offline measurements](release.json) and [CodeBERT measurements](codebert.json) record ranks, source revisions, environment, component timings, training settings and failures. [Reproduction instructions](../study/README.md) describe the exact commands. Both runs used the same repository SHAs and issue IDs. The stored report tests recompute metrics from the evaluator inventory.

| Method | Hit@5 | Recall@5 | MRR@5 | p50 ms | p95 ms |
|---|---:|---:|---:|---:|---:|
| BM25, offline run | 12/13 | .859 | .641 | .68 | 1.86 |
| Sparse cosine | 12/13 | .878 | .650 | 1.62 | 3.90 |
| Offline fusion | 12/13 | .859 | .635 | 2.23 | 5.78 |
| Offline logistic | 13/13 | .955 | .692 | 3.68 | 10.72 |
| BM25, dense run | 12/13 | .859 | .641 | 1.31 | 2.62 |
| CodeBERT + FAISS | 8/13 | .526 | .391 | 55.83 | 63.72 |
| CodeBERT fusion | 10/13 | .622 | .679 | 57.29 | 64.78 |
| CodeBERT + scikit-learn logistic | 13/13 | .955 | .731 | 60.72 | 66.86 |

The logistic variants differ in both vector features and solver. The MRR difference cannot be attributed solely to the model. Both methods reached 1.0 candidate recall. Each case has only 14–22 indexed files, so a top-50 pool is generous. This test says little about retrieval at large repository scale.

### Per repository

Each cell gives hits, macro recall and MRR at depth five.

| Method | Flask, 6 | Requests, 7 |
|---|---|---|
| BM25 | 5, .694, .750 | 7, 1.000, .548 |
| Sparse cosine | 6, .903, .833 | 6, .857, .493 |
| Offline fusion | 6, .861, .792 | 6, .857, .500 |
| Offline logistic | 6, .903, .833 | 7, 1.000, .571 |
| CodeBERT | 2, .222, .125 | 6, .786, .619 |
| Dense fusion | 4, .431, .472 | 6, .786, .857 |
| Dense logistic | 6, .903, .917 | 7, 1.000, .571 |

### Controls and failures

- Selected 14 test records. Requests 2678 duplicates 2674 and was excluded before scoring. All 13 unique reports resolved. No failed cases or fallback parses were recorded. Legacy source emitted invalid-escape warnings. Four Marshmallow dev cases trained the model and two were used for validation. The last was reserved. No test cases were used to fit features or tune weights.
- Removing explicit .py paths changed four test reports. Both rerankers retained their Hit@5 and Recall@5, but offline MRR fell from .692 to .654 and dense MRR from .731 to .692. Other aggregate quality scores stayed unchanged. The test leaves symbol clues intact.
- Requests 2931 illustrates a keyword win. BM25 placed requests/models.py third. Offline fusion missed it in the first five despite retrieving it. Flask 5014 illustrates the reverse. Offline fusion ranked the fix fourth and BM25 missed it. The [demo](portfolio.md) walks through the first example.
- The offline run deliberately used a missing encoder directory. The recorded FileNotFoundError selected log-tf-v1. The second run loaded the pinned checkpoint with no fallback and used scikit-learn. CodeBERT was frozen and truncated at 128 tokens. This may omit useful context. Training corpus overlap with public source is possible. Broad patches can contain incidental changes. Exact duplicates are easier to catch than paraphrases.

### Resource measurements

Apple Silicon arm64, macOS, Python 3.12.7. One in-memory query per case and variant. Latencies exclude HTTP, disk persistence and browser rendering. With 13 samples nearest-rank p95 is the maximum. Timing differences between runs can reflect other activity.

| Measurement | Offline | CodeBERT |
|---|---:|---:|
| Whole run | 6.26 s | 127.96 s |
| Peak process RSS | 44.7 MiB | 753.6 MiB |
| Cold Python import | 50 ms | 124 ms |
| Encoder load | unavailable | 18.61 s |
| Median Git read and AST parse | 323 ms | 471 ms |
| Median BM25 build | 7.94 ms | 7.94 ms |
| Median vector build | 7.51 ms | 2,226 ms |

Vector caching across revisions reduced repeated work. The dense run started with an empty vector cache and wrote 2,561 distinct source embeddings, including development data. These measurements are local observations. They do not imply a production latency guarantee.
