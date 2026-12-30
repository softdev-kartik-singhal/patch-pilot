# Phase 0

1. Why freeze a SHA? A branch can move and invalidate line numbers.
2. Why synthetic bugs? We can verify causes cheaply and control input rights.
3. What is leakage? Feeding the answer into prediction, for example indexing a post-fix patch.
4. Why label two files? Correct rounding still leaves the display saying 1 minutes.
5. Why store issue IDs? Text can change while the evaluation join stays stable.

**Whiteboard** Trace 59, 60 and 61 seconds. Floor division gives 0, 1 and 1. For nonnegative seconds add 59 then divide by 60 with integer division to obtain 1, 1 and 2. Choose singular only at 1.

**Exercise** Write a separate test table for the intended display at zero and minute boundaries. Leave the frozen snapshot intact.

# Phase 1

1. What is a posting? A chunk ID and term count in a list keyed by a token such as formatter.
2. Why split identifiers? DateFormatter matches formatter while retaining dateformatter for exact evidence.
3. What does ranking cost? After loading, visit P matching postings and sort M matching chunks in O(P + M log M) plus query processing.
4. How do you detect stale results? Compare repository, SHA and version with the requested snapshot.
5. How do retrieval and ranking failures differ? An absent candidate needs better retrieval. A relevant candidate below the cutoff needs better ordering.

**Whiteboard** Relevant files occupy positions 2 and 8. At depth five only position 2 survives. Hit is 1, recall is 1/2 and reciprocal rank is 1/2. Average reciprocal ranks across issues for MRR.

**Exercise** Construct six equal-scoring files in reverse order. Test that path ties resolve alphabetically and only five files survive.
