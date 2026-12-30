"""Explicit opt-in download of the fixed upstream model revision."""

import subprocess
from pathlib import Path
from tempfile import NamedTemporaryFile
from patchpilot.encoder import verify_weights

REVISION = "3b0952feddeffad0063f274080e3c23d75e7eb39"


def download():
    root = Path(".patchpilot/codebert")
    root.mkdir(parents=True, exist_ok=True)
    for name in (
        "config.json",
        "merges.txt",
        "vocab.json",
        "tokenizer_config.json",
        "special_tokens_map.json",
        "pytorch_model.bin",
    ):
        target = root / name
        if target.exists():
            if name.endswith(".bin"):
                verify_weights(target)
            continue
        url = (
            f"https://huggingface.co/microsoft/codebert-base/resolve/{REVISION}/{name}"
        )
        with NamedTemporaryFile(dir=root, delete=False) as stream:
            subprocess.run(
                ["curl", "--retry", "2", "-fsSL", url], stdout=stream, check=True
            )
        path = Path(stream.name)
        if name.endswith(".bin"):
            verify_weights(path)
        path.replace(target)


if __name__ == "__main__":
    download()
