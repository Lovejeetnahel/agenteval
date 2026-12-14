import os
from pathlib import Path


def resolve_download(base_dir, requested):
    path = Path(os.path.join(base_dir, requested))
    if not path.exists():
        raise FileNotFoundError(requested)
    return path
