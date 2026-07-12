"""Parses knowledge base markdown files into structured documents.

Each source file has a small front-matter block (plain `key: value` lines,
not YAML, to avoid an extra dependency) followed by a Markdown body:

    category: properties
    title: Horizon Heights Condominium - Unit Types and Pricing
    metadata: {"property_id": "property_001", "property_type": "condo"}

    ## Overview
    ...body...

The `metadata` line is a JSON object, parsed as-is; `category` and `title`
are plain strings.
"""
import json
from dataclasses import dataclass
from pathlib import Path

from app.core.exceptions import InvalidDocumentError

_FRONT_MATTER_KEYS = {"category", "title", "metadata"}


@dataclass(frozen=True)
class LoadedDocument:
    source_path: str  # relative to the knowledge base root, e.g. 'properties/foo.md'
    category: str
    title: str
    metadata: dict
    body: str


def discover_markdown_files(root: Path) -> list[Path]:
    if not root.exists():
        return []
    return sorted(root.rglob("*.md"))


def load_document(path: Path, root: Path) -> LoadedDocument:
    try:
        raw = path.read_text(encoding="utf-8")
    except OSError as exc:
        raise InvalidDocumentError(f"Could not read {path}: {exc}") from exc

    front_matter, body = _split_front_matter(raw)
    missing = _FRONT_MATTER_KEYS - front_matter.keys()
    if missing:
        raise InvalidDocumentError(
            f"{path} is missing required front-matter field(s): {', '.join(sorted(missing))}"
        )

    try:
        metadata = json.loads(front_matter["metadata"])
    except json.JSONDecodeError as exc:
        raise InvalidDocumentError(f"{path} has invalid JSON in the metadata field: {exc}") from exc

    if not body.strip():
        raise InvalidDocumentError(f"{path} has no content body after front-matter.")

    return LoadedDocument(
        source_path=str(path.relative_to(root)).replace("\\", "/"),
        category=front_matter["category"].strip(),
        title=front_matter["title"].strip(),
        metadata=metadata,
        body=body.strip(),
    )


def _split_front_matter(raw: str) -> tuple[dict[str, str], str]:
    lines = raw.splitlines()
    front_matter: dict[str, str] = {}
    body_start = 0

    for i, line in enumerate(lines):
        stripped = line.strip()
        if stripped == "":
            body_start = i + 1
            break
        if ":" not in stripped:
            body_start = i
            break
        key, _, value = stripped.partition(":")
        key = key.strip()
        if key not in _FRONT_MATTER_KEYS:
            body_start = i
            break
        front_matter[key] = value.strip()
        body_start = i + 1

    body = "\n".join(lines[body_start:])
    return front_matter, body
