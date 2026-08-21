"""V0.2: Input folder -> Reel project package.

Takes a folder of raw media (videos/images), sorts it into a clean
`prepared/` structure, and writes a reel_manifest.json describing
everything found. This does NOT edit or trim anything yet - it just
organizes files so they're ready for CapCut import.

Usage:
    python3 prepared.py /path/to/MY_REEL/raw

Produces (next to the raw/ folder, i.e. inside MY_REEL/):
    prepared/
        videos/
        images/
        thumbnails/      (created empty - real thumbnails come later)
        reel_manifest.json
"""

import json
import shutil
import sys
from pathlib import Path

from src import discover_media, MediaAsset

# Target export spec - hardcoded for now since every Reel uses the same format.
# If that ever changes, this is the one place to edit it.
TARGET_FORMAT = "9:16"
TARGET_RESOLUTION = "1080x1920"


def create_project_structure(prepared_dir: Path) -> None:
    """Create prepared/videos, prepared/images, prepared/thumbnails."""
    (prepared_dir / "videos").mkdir(parents=True, exist_ok=True)
    (prepared_dir / "images").mkdir(parents=True, exist_ok=True)
    (prepared_dir / "thumbnails").mkdir(parents=True, exist_ok=True)


def copy_assets(assets: list[MediaAsset], prepared_dir: Path) -> None:
    """Copy each asset into prepared/videos or prepared/images.

    Uses shutil.copy2 (not move) so the original raw/ files are
    never touched - if something goes wrong here, nothing is lost.
    """
    for asset in assets:
        dest_subfolder = "videos" if asset.kind == "video" else "images"
        dest_path = prepared_dir / dest_subfolder / asset.path.name
        shutil.copy2(asset.path, dest_path)


def build_manifest(assets: list[MediaAsset]) -> dict:
    """Build the reel_manifest.json structure."""
    return {
        "format": TARGET_FORMAT,
        "target_resolution": TARGET_RESOLUTION,
        "assets": [
            {"file": asset.path.name, "type": asset.kind}
            for asset in assets
        ],
    }


def prepare_reel(raw_dir: Path) -> Path:
    """Full v0.2 pipeline: discover -> organize -> manifest.

    `raw_dir` should be the raw/ folder (e.g. MY_REEL/raw).
    Returns the path to the prepared/ folder that was created.
    """
    if not raw_dir.exists():
        raise FileNotFoundError(f"Raw folder does not exist: {raw_dir}")

    assets = discover_media(raw_dir)
    if not assets:
        print(f"Warning: no supported media found in {raw_dir}")

    # prepared/ sits alongside raw/, both inside the project folder (MY_REEL/)
    project_dir = raw_dir.parent
    prepared_dir = project_dir / "prepared"

    create_project_structure(prepared_dir)
    copy_assets(assets, prepared_dir)

    manifest = build_manifest(assets)
    manifest_path = prepared_dir / "reel_manifest.json"
    manifest_path.write_text(json.dumps(manifest, indent=2))

    print(f"Found {len(assets)} media file(s).")
    print(f"Prepared folder created at: {prepared_dir}")
    print(f"Manifest written to: {manifest_path}")

    return prepared_dir


if __name__ == "__main__":
    if len(sys.argv) != 2:
        print("Usage: python3 prepared.py /path/to/MY_REEL/raw")
        sys.exit(1)

    raw_folder = Path(sys.argv[1])
    prepare_reel(raw_folder)
