"""Media preparation helpers for short-form video workflows."""

from dataclasses import dataclass
from pathlib import Path

SUPPORTED_MEDIA = {".mp4", ".mov", ".m4v", ".webm", ".jpg", ".jpeg", ".png", ".webp"}


@dataclass(frozen=True)
class MediaAsset:
    """A source asset discovered in a media directory."""

    path: Path
    kind: str


def classify_media(path: Path) -> str | None:
    """Return ``video`` or ``image`` for supported media, otherwise None."""
    suffix = path.suffix.lower()
    if suffix in {".mp4", ".mov", ".m4v", ".webm"}:
        return "video"
    if suffix in {".jpg", ".jpeg", ".png", ".webp"}:
        return "image"
    return None


def discover_media(directory: Path) -> list[MediaAsset]:
    """Discover supported media files in one directory, sorted by filename."""
    if not directory.exists():
        raise FileNotFoundError(f"Media directory does not exist: {directory}")
    if not directory.is_dir():
        raise NotADirectoryError(f"Not a directory: {directory}")

    assets: list[MediaAsset] = []
    for path in sorted(directory.iterdir(), key=lambda item: item.name.lower()):
        if not path.is_file():
            continue
        kind = classify_media(path)
        if kind:
            assets.append(MediaAsset(path=path, kind=kind))
    return assets