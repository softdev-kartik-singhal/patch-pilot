"""Only this evaluator interprets patch contents."""

import re


def labels(patch: str, available: set[str]) -> dict:
    paths: set[str] = set()
    added = []
    renamed = []
    for section in re.split(r"(?m)^diff --git ", patch)[1:]:
        header = section.splitlines()[0]
        match = re.fullmatch(r"a/(.+) b/(.+)", header)
        if not match:
            raise ValueError("unsupported patch header")
        old, new = match.groups()
        if re.search(r"(^|/)(tests?(/|_)|conftest\.py|[^/]+_test\.py)", old):
            continue
        if "\nnew file mode " in section or "\n--- /dev/null" in section:
            added.append(new)
            continue
        if old != new:
            renamed.append([old, new])
        paths.add(old)
    return dict(
        relevant=sorted(paths & available),
        unavailable=sorted(paths - available),
        added=added,
        renamed=renamed,
    )
