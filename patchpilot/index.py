import ast
import hashlib
import re
import subprocess
from dataclasses import dataclass
from pathlib import Path

VERSION = "bm25-v1"


@dataclass(frozen=True)
class Chunk:
    path: str
    start: int
    end: int
    symbol: str
    digest: str
    terms: list[str]


def tokenize(text: str) -> list[str]:
    result = []
    for word in re.findall(r"[A-Za-z_]\w*", text):
        full = word.lower()
        parts = re.findall(r"[A-Z]+(?=[A-Z][a-z]|$)|[A-Z]?[a-z]+|[A-Z]+|\d+", word)
        result.append(full)
        result.extend(p.lower() for p in parts if p.lower() != full)
    return result


def parse(path: str, source: str) -> tuple[list[Chunk], bool]:
    lines = source.split("\n")
    if lines[-1] == "":
        lines.pop()
    chunks = []

    def add(start: int, end: int, name: str, context: str = "") -> None:
        body = "\n".join(lines[start - 1 : end])
        terms = tokenize(f"{path} {name} {context} {body}")
        chunks.append(
            Chunk(
                path, start, end, name, hashlib.sha256(body.encode()).hexdigest(), terms
            )
        )

    try:
        tree = ast.parse(source)
    except (SyntaxError, ValueError, RecursionError):
        for start in range(1, len(lines) + 1, 40):
            add(start, min(start + 39, len(lines)), "<fallback>")
        return chunks, True

    context = " ".join(
        ast.unparse(n) for n in tree.body if isinstance(n, (ast.Import, ast.ImportFrom))
    )
    cursor = 1
    for node in tree.body:
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
            start = min([node.lineno] + [d.lineno for d in node.decorator_list])
            if cursor < start and any(s.strip() for s in lines[cursor - 1 : start - 1]):
                add(cursor, start - 1, "<module>")
            end = node.end_lineno or node.lineno
            add(start, end, node.name, context)
            if isinstance(node, ast.ClassDef):
                for method in node.body:
                    if isinstance(method, (ast.FunctionDef, ast.AsyncFunctionDef)):
                        add(
                            method.lineno,
                            method.end_lineno or method.lineno,
                            node.name + "." + method.name,
                            context,
                        )
            cursor = end + 1
    if cursor <= len(lines):
        add(cursor, len(lines), "<module>")
    return chunks, False


def build(
    repository: str,
    base_revision: str,
    *,
    sources: dict[str, str] | None = None,
    production: bool = False,
) -> tuple[str, list[Chunk], list[str]]:
    root = Path(repository).resolve(strict=True)

    def git(*args: str) -> bytes:
        return subprocess.check_output(
            ["git", "-C", str(root), *args], stderr=subprocess.PIPE
        )

    if not root.is_dir():
        raise ValueError("expected a directory")
    sha = (
        git("rev-parse", "--verify", "--end-of-options", base_revision + "^{commit}")
        .decode()
        .strip()
    )
    chunks = []
    failures = []
    total = 0
    for entry in git("ls-tree", "-rlz", sha, "--", ".").split(b"\0"):
        if not entry:
            continue
        meta, raw = entry.split(b"\t", 1)
        mode, _, oid, size = meta.split()
        path = raw.decode()
        if mode not in (b"100644", b"100755") or not path.endswith(".py"):
            continue
        if re.search(
            r"(^|/)(\.|venv/|env/|vendor/|third_party/|node_modules/|site-packages/|dist/|build/|generated/|evaluator/)|secret|credential|private_key|config_local|settings_local|_pb2|generated",
            path,
            re.I,
        ):
            continue
        if production and re.search(
            r"(^|/)(tests?|docs?|examples?|packages|benchmarks|testing_data)/|(^|/)(test_.*|.*_test|conftest|setup)\.py$",
            path,
        ):
            continue
        total += int(size)
        if int(size) > 200_000 or total > 4_000_000:
            raise ValueError("snapshot exceeds source size limit")
        source = (
            git("cat-file", "blob", oid.decode())
            .decode("utf-8-sig")
            .replace("\r\n", "\n")
            .replace("\r", "\n")
        )
        if re.search(
            r"@generated|auto.generated|do not edit|BEGIN .*PRIVATE KEY|(?:password|api_key|token)\s*=\s*['\"]",
            source,
            re.I,
        ):
            continue
        if sources is not None:
            sources[path] = source
        items, failed = parse(path, source)
        chunks.extend(items)
        if failed:
            failures.append(path)
    return sha, chunks, failures
