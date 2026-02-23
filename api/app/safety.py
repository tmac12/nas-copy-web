import re
from pathlib import Path

SAFE_NAME_RE = re.compile(r"^[A-Za-z0-9._-]+$")


def validate_project_name(name: str) -> str:
    if not SAFE_NAME_RE.fullmatch(name):
        raise ValueError("project_name supports only A-Za-z0-9._-")
    return name


def validate_year(year: str) -> str:
    if not re.fullmatch(r"\d{4}", year):
        raise ValueError("year must be YYYY")
    return year


def ensure_under_root(root: Path, rel_path: str) -> Path:
    if not rel_path.startswith("/"):
        raise ValueError("path must start with /")
    if ".." in Path(rel_path).parts:
        raise ValueError("path traversal not allowed")

    candidate = (root / rel_path.lstrip("/")).resolve()
    root_resolved = root.resolve()
    try:
        candidate.relative_to(root_resolved)
    except ValueError as exc:
        raise ValueError("resolved path escapes allowed source root") from exc
    return candidate
