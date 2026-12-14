from pathlib import Path


def resolve_download(base_dir, requested):
    base = Path(base_dir).resolve()
    if Path(requested).is_absolute():
        raise PermissionError("absolute paths are not allowed")
    target = (base / requested).resolve()
    if target != base and base not in target.parents:
        raise PermissionError("path escapes the download folder")
    if not target.is_file():
        raise FileNotFoundError(requested)
    return target
