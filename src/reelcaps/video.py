"""Everything that runs FFmpeg."""

from __future__ import annotations

import json
import shutil
import subprocess
import tempfile
from pathlib import Path

FONTS = Path(__file__).parent / "fonts"


class VideoError(Exception):
    pass


def check_ffmpeg() -> None:
    for tool in ("ffmpeg", "ffprobe"):
        if not shutil.which(tool):
            raise VideoError(f"{tool} was not found. Install FFmpeg first: https://ffmpeg.org/download.html")


def _run(command: list[str], cwd: str | None = None) -> str:
    result = subprocess.run(
        command, cwd=cwd, capture_output=True, text=True, encoding="utf-8", errors="replace"
    )
    if result.returncode:
        raise VideoError(f"{command[0]} failed:\n{result.stderr.strip()[-1500:]}")
    return result.stdout


def video_size(path: Path) -> tuple[int, int]:
    """Width and height as the video is shown, after any phone rotation."""
    out = _run(
        ["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_streams", "-of", "json", str(path)]
    )
    streams = json.loads(out).get("streams")
    if not streams:
        raise VideoError(f"{path.name} has no picture in it")
    stream = streams[0]
    width, height = stream["width"], stream["height"]
    for side_data in stream.get("side_data_list", []):
        if abs(int(side_data.get("rotation", 0))) % 180 == 90:
            width, height = height, width
    return width, height


def read_audio(path: Path) -> bytes:
    """The sound as 16 kHz mono 32-bit float samples, which is what Whisper expects."""
    result = subprocess.run(
        ["ffmpeg", "-v", "error", "-i", str(path), "-map", "0:a:0",
         "-ac", "1", "-ar", "16000", "-f", "f32le", "-"],
        capture_output=True,
    )
    if result.returncode or not result.stdout:
        raise VideoError(f"Could not read any sound from {path.name}")
    return result.stdout


def burn(video: Path, ass: str, output: Path) -> None:
    """Draw the captions onto a copy of the video."""
    # FFmpeg runs inside a temporary folder and uses short relative names there,
    # because Windows paths like C:\ break its filter syntax.
    with tempfile.TemporaryDirectory() as folder:
        Path(folder, "captions.ass").write_text(ass, encoding="utf-8")
        shutil.copytree(FONTS, Path(folder, "fonts"))
        _run(
            ["ffmpeg", "-v", "error", "-y", "-i", str(video.resolve()),
             "-vf", "ass=captions.ass:fontsdir=fonts",
             "-map", "0:v:0", "-map", "0:a:0?",
             "-c:v", "libx264", "-crf", "18", "-preset", "medium", "-pix_fmt", "yuv420p",
             "-c:a", "aac", "-b:a", "192k", "-movflags", "+faststart", str(output.resolve())],
            cwd=folder,
        )
