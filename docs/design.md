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
