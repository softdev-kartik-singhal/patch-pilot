"""Optional local-only frozen CodeBERT experiment."""

from hashlib import sha256
from pathlib import Path
from tempfile import NamedTemporaryFile
from importlib import import_module
from .index import Chunk
from .hybrid import grouped


def verify_weights(path: Path) -> None:
    digest = sha256()
    with path.open("rb") as stream:
        for buf in iter(lambda: stream.read(1048576), b""):
            digest.update(buf)
    if (
        digest.hexdigest()
        != "28b61fd8fa069f6bc966f4cb9572a4026ab2a784fca8fb224020d91b744e32d6"
    ):
        raise ValueError("unexpected CodeBERT checkpoint")


class Encoder:
    def __init__(self, folder: Path):
        if not folder.is_dir():
            raise FileNotFoundError("missing local encoder")
        binary = folder / "pytorch_model.bin"
        if binary.exists():
            verify_weights(binary)
        self.np = import_module("numpy")
        self.torch = import_module("torch")
        self.faiss = import_module("faiss")
        hf = import_module("transformers")
        self.tokenizer = hf.AutoTokenizer.from_pretrained(
            str(folder), local_files_only=True
        )
        self.model = hf.AutoModel.from_pretrained(
            str(folder),
            local_files_only=True,
            use_safetensors=not binary.exists(),
            weights_only=True,
        ).eval()
        self.model.requires_grad_(False)
        digest = sha256(b"masked-mean-128-v1")
        for path in sorted(folder.iterdir()):
            if path.suffix in (".safetensors", ".bin", ".json", ".txt"):
                with path.open("rb") as stream:
                    for buf in iter(lambda: stream.read(1048576), b""):
                        digest.update(buf)
        self.name = "codebert-" + digest.hexdigest()

    def embed(self, texts: list[str]):
        tokens = self.tokenizer(
            texts, padding=True, truncation=True, max_length=128, return_tensors="pt"
        )
        with self.torch.inference_mode():
            states = self.model(**tokens).last_hidden_state
            mask = tokens.attention_mask.unsqueeze(-1)
            return self.torch.nn.functional.normalize(
                (states * mask).sum(1) / mask.sum(1).clamp(min=1), dim=1
            ).numpy()


class Dense:
    def __init__(self, chunks: list[Chunk], sources: dict[str, str], encoder: Encoder):
        self.encoder = encoder
        self.name = encoder.name
        self.chunks = chunks
        cache = Path(".patchpilot/vectors") / self.name
        cache.mkdir(parents=True, exist_ok=True)
        lines = {p: s.split("\n") for p, s in sources.items()}
        files = [cache / (c.digest + ".npy") for c in chunks]
        pending = {p: c for p, c in zip(files, chunks) if not p.exists()}
        keys = list(pending)
        for i in range(0, len(keys), 8):
            batch = keys[i : i + 8]
            inputs = [
                "\n".join(lines[c.path][c.start - 1 : c.end])
                for c in map(pending.__getitem__, batch)
            ]
            for p, v in zip(batch, encoder.embed(inputs)):
                with NamedTemporaryFile(dir=cache, delete=False) as f:
                    encoder.np.save(f, v, allow_pickle=False)
                Path(f.name).replace(p)
        self.index = encoder.faiss.IndexFlatIP(encoder.model.config.hidden_size)
        if chunks:
            self.index.add(
                encoder.np.stack(
                    [encoder.np.load(p, allow_pickle=False) for p in files]
                )
            )

    def candidates(self, query: str) -> list[dict]:
        if not self.chunks:
            return []
        distances, ids = self.index.search(
            self.encoder.embed([query]), len(self.chunks)
        )
        scores = [0.0] * len(self.chunks)
        for idx, val in zip(ids[0], distances[0]):
            scores[idx] = float(val)
        return grouped(self.chunks, scores, self.name)
