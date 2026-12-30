# Interview drills for phases 2 through 6

Each section includes five short answers, a worked whiteboard problem and an exercise. Use the [study commands](../../study/README.md) to check the examples.

## 2 · Historical data

1. **What is the unit of prediction?** A file path in one repository at a specific base commit.
2. **Where can leakage enter?** Issue comments after resolution, tests added by the fix or paths from the patch can give the answer away. Only problem_statement and pre-fix code feed retrieval.
3. **Why exclude new files?** They have no pre-fix chunk. The inventory records them separately so the denominator stays visible.
4. **How do renames work?** Evaluate against the old name and record the mapping. A Git diff that represents a move as delete plus add loses this relationship.
5. **Why group duplicates before splitting?** A repeated question can appear later under a different ID, as with Requests 2674 and 2678.

**Whiteboard.** A patch changes x.py, renames a.py to b.py and adds c.py. Tests also change. If x.py and a.py existed in the approved index, the target set has size two. Retrieving only a.py gives Recall@5 of one half.

**Exercise.** Add a test with two equivalent reports in different time zones and verify UTC ordering.

## 3 · Hybrid retrieval

1. **Why normalize?** With unit-length vectors, inner product equals cosine similarity.
2. **What is masked mean pooling?** Sum the hidden states for nonpadding tokens and divide by the number of those tokens. Padding cannot change the denominator.
3. **Why exact FAISS search?** IndexFlatIP compares every stored vector and provides a reference before introducing approximation error.
4. **Why fuse ranks?** BM25 and cosine have different numerical scales. One-based positions are directly comparable.
5. **What invalidates a vector?** Changing its source body, model, tokenizer, truncation or pooling rule requires a new cache key.

**Whiteboard.** File A ranks 1 and 10. B ranks 2 and 2. A scores 1/61 + 1/70, about 0.03068. B scores 2/62, about 0.03226. B wins. A file absent from one list gets zero there.

**Exercise.** Test that permuting equal-score input chunks leaves the final file order stable.

## 4 · Learning to rerank

1. **What is a hard negative?** A non-labelled file retrieved for the issue. It shares enough terms or vector similarity to compete with the correct file.
2. **Why measure candidate recall?** The reranker can only reorder the union. A missing file cannot be recovered by adjusting the final weights.
3. **Why standardize on training data?** The transformation should use only information available before evaluation.
4. **Why logistic regression?** Four features and a small data set make a linear decision function easy to inspect and debug.
5. **Is a logistic score confidence?** The app uses ordering only. Balanced class weights and tiny samples make calibration especially uncertain.

**Whiteboard.** Two lists of 50 files share 32. Their union has 68. If two of three labels appear, the upper bound on final recall is 2/3, even with perfect ordering.

**Exercise.** Write a unit test where all positives are absent and candidate recall is zero.

## 5 · Review workspace

1. **How do you avoid stale lines?** Store the source and chunk ranges together in the ready snapshot. Both the ranking and source routes resolve the same ID.
2. **Why return 202?** A build request is accepted before indexing finishes. The client polls until the snapshot is ready.
3. **How is feedback authorized?** The session cookie must match the query owner and the path must appear in that query's returned files.
4. **Why separate reviews from clicks?** Opening a wrong result can mean curiosity. A vote is explicit evidence.
5. **How would you scale to multiple processes?** Use shared build state and durable versioned artifacts, publish readiness atomically and add authenticated accounts before accepting shared feedback.

**Whiteboard.** A user submits useful, then unsure for the same query and path. A composite primary key and an upsert leave one row with unsure. A second user's request fails the ownership check before writing.

**Exercise.** Add a browser test that changes a sample after reveal and verifies the answer disappears.

## 6 · Release evaluation

1. **Why report macro recall?** Each issue has equal weight even if one patch touched ten files.
2. **Why remove paths?** It checks sensitivity to explicit filename clues. Remaining class names can still reveal the target.
3. **What is label noise?** A patch can include incidental cleanups or omit a useful diagnostic file.
4. **Why report cold and warm timings separately?** Loading a model is a deployment cost. An in-memory search is a different user operation.
5. **Why keep a baseline?** A faster, simpler method can win individual queries. Requests 2931 is one measured example.

**Whiteboard.** With 13 observations, nearest-rank p95 is observation ceil(12.35) = 13. It is the maximum. A single slow query can change it substantially.

**Exercise.** Compute paired per-issue reciprocal-rank differences from release.json and count wins, ties and losses.
