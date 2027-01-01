"""The reelcaps command."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

from .ass import to_ass
from .captions import Caption, Word, from_srt, group_words, strip_tashkeel, to_srt
from .video import VideoError, burn, check_ffmpeg, video_size


def _parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(
        prog="reelcaps", description="Add Arabic or English word-by-word captions to a reel."
    )
    p.add_argument("video", type=Path, help="the video to caption (it is never changed)")
    p.add_argument("--srt", type=Path, help="use this caption file instead of listening to the video")
    p.add_argument("--no-video", action="store_true", help="only write the .srt file, to fix words first")
    p.add_argument("--model", default="small",
                   help="Whisper model: tiny, base, small, medium or large-v3 (default: small)")
    p.add_argument("--language", default="auto",
                   help="spoken language: ar, en or another code (default: auto, which detects it)")
    p.add_argument("--words", type=int, default=3, help="most words on screen at once (default: 3)")
    p.add_argument("--color", default="#FFFFFF", help="text colour (default: #FFFFFF)")
    p.add_argument("--highlight", default="#FFD400", help="colour of the spoken word (default: #FFD400)")
    p.add_argument("--size", type=int, default=130, help="text size (default: 130)")
    p.add_argument("--position", type=float, default=0.68,
                   help="height on screen, 0 is the top and 1 the bottom (default: 0.68)")
    p.add_argument("--keep-tashkeel", action="store_true", help="keep the short vowel marks")
    return p


def _free_name(path: Path) -> Path:
    """Add a number if the file exists, so nothing is ever overwritten."""
    candidate, n = path, 2
    while candidate.exists():
        candidate = path.with_name(f"{path.stem}-{n}{path.suffix}")
        n += 1
    return candidate


def _read_srt(path: Path) -> str:
    try:
        return path.read_text(encoding="utf-8-sig")
    except UnicodeDecodeError:
        raise VideoError(f"{path.name} is not saved as UTF-8. Save it again with the UTF-8 encoding") from None


def run(args: argparse.Namespace) -> None:
    for path in (args.video, args.srt):
        if path and not path.is_file():
            raise VideoError(f"File not found: {path}")
    if args.srt and args.no_video:
        raise ValueError("--srt and --no-video cannot be used together")
    if args.words < 1 or args.size < 1 or not 0 <= args.position <= 1:
        raise ValueError("--words and --size must be 1 or more, and --position from 0 to 1")
    check_ffmpeg()
    width, height = video_size(args.video)
    to_ass([], width, height, args.color, args.highlight)  # Catch a bad colour before the slow part.

    if args.srt:
        # Long subtitle lines from other tools are split to fit a phone screen.
        captions = [
            short
            for caption in from_srt(_read_srt(args.srt))
            for short in group_words(list(caption.words), args.words)
        ]
    else:
        from .transcribe import transcribe

        print("Listening to the video. The first run also downloads the speech model...")
        language = None if args.language == "auto" else args.language
        captions = group_words(transcribe(args.video, args.model, language), args.words)
    if not args.keep_tashkeel:
        captions = [
            Caption(tuple(Word(strip_tashkeel(w.text), w.start, w.end) for w in c.words))
            for c in captions
        ]
    if not captions:
        raise VideoError("No captions found: there is no speech in the video, or the .srt file is empty")

    if not args.srt:
        srt = _free_name(args.video.with_suffix(".srt"))
        srt.write_text(to_srt(captions), encoding="utf-8")
        print(f"Captions: {srt}")
    if not args.no_video:
        print("Drawing the captions...")
        output = _free_name(args.video.with_name(f"{args.video.stem}-captions.mp4"))
        style = (args.color, args.highlight, args.size, args.position)
        burn(args.video, to_ass(captions, width, height, *style), output)
        print(f"Video: {output}")


def main(argv: list[str] | None = None) -> int:
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(errors="replace")  # Old Windows consoles cannot print Arabic names.
    try:
        run(_parser().parse_args(argv))
    except (VideoError, ValueError) as error:
        print(f"Error: {error}", file=sys.stderr)
        return 1
    return 0
