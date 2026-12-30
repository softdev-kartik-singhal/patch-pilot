# Decisions for phases 0 and 1

```mermaid
flowchart LR
  Git[Approved Git subtree at SHA] --> AST[AST or line fallback]
  AST --> Cache[Local chunk JSON]
  Cache --> Postings[In-memory inverted index]
  Issue --> BM25
  Postings --> BM25 --> Files[Best chunk per file]
  Files --> Metrics
  Labels[Evaluator labels] --> Metrics
```

* A fixture commit freezes nine files. Manifest repository, base_revision and index_version identify the snapshot. issue_ids join issue text to evaluator labels. Reading blobs avoids working-tree drift and symlink traversal. A mutable directory alone cannot reproduce a past result.
* One local user owns the cache. Chunk identity uses snapshot, path, line span and symbol. SHA-256 covers normalized body text. JSON keeps the fixture inspectable. Rebuilding postings per invocation costs a linear scan. A database, persistent queries, vector IDs, build service and rollback are deferred.
* AST preserves class and direct method spans. Top-level gaps keep imports and constants searchable. Imports also supply context to definitions. Nested functions stay in their parent. Syntax failures use consecutive 40-line windows. No source is imported.
* BM25 uses whole and split tokens, repeated symbol names, paths, code and docstrings. A term in few chunks has greater inverse document frequency. Frequency saturates with k1=1.2 and length normalization b=0.75. Keep the highest scoring chunk per file so large files cannot win by accumulating weak matches. Break ties by path, start line and extraction order. Rank on unrounded scores.
* For T3, trip and summary hit trip_summary. Elapsed and minutes also reach elapsed_minutes. Grouping preserves both files. Evaluation intersects their paths with the two labels only after ranking.

## Release decisions

```mermaid
flowchart LR
  Manifest[Frozen issue IDs and SHAs] --> Git[Read pre-fix blobs]
  Git --> Chunks[AST and source ranges]
  Chunks --> BM[BM25]
  Chunks --> V[Sparse cosine or CodeBERT and FAISS]
  Report[Problem statement] --> BM
  Report --> V
  BM --> Union[Top 50 per method]
  V --> Union
  Union --> RRF[Reciprocal rank fusion]
  Union --> LR[Study only logistic reranking]
  RRF --> View[React and FastAPI]
  View --> DB[(Local SQLite reviews)]
  RRF --> Score[Held-out scoring]
  LR --> Score
  Patch[Patch labels] --> Score
  Patch --> Reveal[Explicit reveal]
```

* Phase 2 uses shallow Git objects and a checksummed local export. This limits download volume and lets the stock Git client resolve object identity. A mutable checkout would require worktree isolation.
* Phase 3 keeps sparse cosine available for fast local use. The separate CPU study can spend more time on exact dense retrieval. No approximate index is needed at these file counts.
* Phase 4 uses training-only feature scaling. The reranker is evaluated without altering the workspace ranking. Feedback data has a different collection process and is excluded from training.
* Phase 5 keeps the approved snapshots in a single process and stores query metadata and reviews in SQLite. This keeps source and ranking on the same revision and avoids a separate database service. A process restart loses the ready index but preserves reviews.
* Phase 6 uses fixed settings and matched case IDs. Historical labels and sample answers are available to the evaluator and explicit reveal route. Raw user reports never become ranking features for subsequent queries.
