"""Trim feature: pick a start point in a clip, cut a short (2-4s) segment.

Frame-picker workflow (manual, no Termux:API needed):
    1. Pulls a still frame every 0.5s from the source clip into a temp folder
    2. Prints the folder path (open it yourself in Files/Gallery to look) AND
       a plain list of the available timestamps
    3. You type the start timestamp you want
    4. You confirm/adjust the duration (2-4s, default 3)
    5. ffmpeg cuts that segment into prepared/trimmed/<filename>
    6. Temp frame folder is deleted

Usage:
    Single clip:  python3 trim.py raw/coat.mp4
    Whole folder: python3 trim.py raw/
"""

import shutil
import subprocess
import sys
from pathlib import Path

from src import discover_media

FRAME_INTERVAL_SECONDS = 0.5
DEFAULT_DURATION = 3.0
MIN_DURATION = 2.0
MAX_DURATION = 4.0

# Shared storage root visible to the phone's Gallery/Files app.
# Requires termux-setup-storage to have been run once already.
SHARED_OUTPUT_ROOT = Path.home() / "storage" / "shared" / "MY_REEL_output"
SHARED_FRAMES_DIR = SHARED_OUTPUT_ROOT / "reel_frames"


def get_video_duration(video_path: Path) -> float:
    """Return the clip's duration in seconds using ffprobe."""
    result = subprocess.run(
        [
            "ffprobe", "-v", "error",
            "-show_entries", "format=duration",
            "-of", "csv=p=0",
            str(video_path),
        ],
        capture_output=True, text=True, check=True,
    )
    return float(result.stdout.strip())


def extract_frames(video_path: Path, frames_dir: Path) -> list[float]:
    """Pull a still frame every FRAME_INTERVAL_SECONDS. Returns the list
    of timestamps that were actually extracted."""
    frames_dir.mkdir(parents=True, exist_ok=True)
    duration = get_video_duration(video_path)

    timestamps = []
    t = 0.0
    while t < duration:
        timestamps.append(t)
        t += FRAME_INTERVAL_SECONDS

    for ts in timestamps:
        out_path = frames_dir / f"frame_{ts:.1f}s.jpg"
        subprocess.run(
            [
                "ffmpeg", "-y", "-ss", str(ts), "-i", str(video_path),
                "-frames:v", "1", "-q:v", "3", str(out_path),
            ],
            capture_output=True, check=True,
        )
    return timestamps


def cut_clip(video_path: Path, start: float, duration: float, output_path: Path) -> None:
    """Cut `duration` seconds starting at `start` from video_path -> output_path."""
    output_path.parent.mkdir(parents=True, exist_ok=True)
    # Re-encode (no -c copy) so the cut lands on the exact timestamp/duration
    # requested. -c copy is faster but can only cut at keyframes, which
    # drifts the duration by up to a couple seconds - unacceptable for
    # tightly-timed 2-4s Reel segments.
    subprocess.run(
        [
            "ffmpeg", "-y", "-ss", str(start), "-i", str(video_path),
            "-t", str(duration),
            "-c:v", "libx264", "-c:a", "aac",
            str(output_path),
        ],
        capture_output=True, check=True,
    )


def prompt_float(prompt_text: str, default: float, minimum: float, maximum: float) -> float:
    """Ask the user for a number, falling back to default on blank input."""
    while True:
        raw = input(f"{prompt_text} [default {default}]: ").strip()
        if raw == "":
            return default
        try:
            value = float(raw)
        except ValueError:
            print("Please enter a number.")
            continue
        if minimum <= value <= maximum:
            return value
        print(f"Please enter a value between {minimum} and {maximum}.")


def trim_clip(video_path: Path, trimmed_dir: Path) -> Path:
    """Full picker workflow for ONE clip. Returns the output path."""
    print(f"\n--- {video_path.name} ---")

    frames_dir = trimmed_dir / f"_frames_{video_path.stem}"
    timestamps = extract_frames(video_path, frames_dir)

    # Mirror frames into shared storage so they're visible outside Termux.
    shared_dir = SHARED_FRAMES_DIR / video_path.stem
    if shared_dir.exists():
        shutil.rmtree(shared_dir)
    shutil.copytree(frames_dir, shared_dir)

    print(f"Frames saved to: {shared_dir}")
    print("Open 'reel_frames' (in your phone's internal storage / Files app) to look at them.")
    print("Available timestamps:")
    print(", ".join(f"{ts:.1f}s" for ts in timestamps))

    start = prompt_float("Start timestamp (seconds)", default=timestamps[0], minimum=0.0, maximum=timestamps[-1])
    duration = prompt_float("Duration (seconds)", default=DEFAULT_DURATION, minimum=MIN_DURATION, maximum=MAX_DURATION)

    output_path = SHARED_OUTPUT_ROOT / "trimmed" / video_path.name
    cut_clip(video_path, start, duration, output_path)

    shutil.rmtree(frames_dir)
    shutil.rmtree(shared_dir)

    print(f"Trimmed clip saved to: {output_path}")
    return output_path


def run_single(video_path: Path, trimmed_dir: Path) -> None:
    trim_clip(video_path, trimmed_dir)


def run_batch(raw_dir: Path, trimmed_dir: Path) -> None:
    assets = discover_media(raw_dir)
    videos = [a.path for a in assets if a.kind == "video"]

    if not videos:
        print(f"No videos found in {raw_dir}")
        return

    print(f"Found {len(videos)} video(s) to trim.")
    for video_path in videos:
        trim_clip(video_path, trimmed_dir)

    print(f"\nDone. {len(videos)} clip(s) trimmed into {trimmed_dir}")


if __name__ == "__main__":
    if len(sys.argv) != 2:
        print("Usage:")
        print("  Single clip:  python3 trim.py raw/coat.mp4")
        print("  Whole folder: python3 trim.py raw/")
        sys.exit(1)

    target = Path(sys.argv[1])

    if not target.exists():
        print(f"Path does not exist: {target}")
        sys.exit(1)

    # trimmed/ lives inside prepared/, alongside videos/images/thumbnails
    # from v0.2. Works whether target is raw/coat.mp4 or raw/ itself.
    raw_root = target if target.is_dir() else target.parent
    project_dir = raw_root.parent
    trimmed_dir = project_dir / "prepared" / "trimmed"

    if target.is_dir():
        run_batch(target, trimmed_dir)
    else:
        run_single(target, trimmed_dir)
