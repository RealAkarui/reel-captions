"""Write captions as an ASS subtitle file, the format FFmpeg can style and draw."""

from __future__ import annotations

import re

from .captions import Caption

WIDTH = 1080  # Sizes below are for a 1080-wide reel. FFmpeg scales them to the video.
FONT = "Tajawal ExtraBold"


def _color(hex_color: str) -> str:
    """Turn #RRGGBB into ASS order, which is blue, green, red."""
    if not re.fullmatch(r"#?[0-9a-fA-F]{6}", hex_color):
        raise ValueError(f"'{hex_color}' is not a colour like #FFD400")
    h = hex_color.lstrip("#").upper()
    return f"&H{h[4:6]}{h[2:4]}{h[0:2]}&"


def _time(centiseconds: int) -> str:
    cs = centiseconds
    return f"{cs // 360000}:{cs // 6000 % 60:02}:{cs // 100 % 60:02}.{cs % 100:02}"


def _escape(text: str) -> str:
    # Braces and backslashes are commands in ASS, so swap them for plain lookalikes.
    return text.replace("\\", "/").replace("{", "(").replace("}", ")")


def to_ass(
    captions: list[Caption],
    video_width: int,
    video_height: int,
    color: str = "#FFFFFF",
    highlight: str = "#FFD400",
    size: int = 130,
    position: float = 0.68,
) -> str:
    """Draw each caption once per word, with the spoken word highlighted.

    position is how far down the screen captions sit: 0 is the top, 1 the bottom.
    """
    height = round(WIDTH * video_height / video_width)
    normal, spoken = _color(color), _color(highlight)
    lines = [
        "[Script Info]",
        "ScriptType: v4.00+",
        f"PlayResX: {WIDTH}",
        f"PlayResY: {height}",
        "WrapStyle: 0",
        "ScaledBorderAndShadow: yes",
        "",
        "[V4+ Styles]",
        "Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, "
        "BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, "
        "BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding",
        # Spacing must stay 0 or Arabic letters come apart. Encoding -1 lets each line
        # pick its own direction, so Arabic with English words in it reads correctly.
        f"Style: Reel,{FONT},{size},{normal},{normal},&H00000000,&H80000000,"
        "0,0,0,0,100,100,0,0,1,6,2,5,90,90,0,-1",
        "",
        "[Events]",
        "Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text",
    ]
    where = f"{{\\an5\\pos({WIDTH // 2},{round(height * position)})}}"
    for n, caption in enumerate(captions):
        next_start = captions[n + 1].start if n + 1 < len(captions) else float("inf")
        for i, word in enumerate(caption.words):
            # Hold each word until the next one starts, so captions do not flicker.
            if i + 1 < len(caption.words):
                end = caption.words[i + 1].start
            else:
                end = min(caption.end + 0.15, next_start)
            start_cs, end_cs = round(word.start * 100), round(end * 100)
            if end_cs <= start_cs:
                continue
            text = " ".join(
                f"{{\\1c{spoken}}}{_escape(w.text)}{{\\1c{normal}}}" if j == i else _escape(w.text)
                for j, w in enumerate(caption.words)
            )
            lines.append(
                f"Dialogue: 0,{_time(start_cs)},{_time(end_cs)},Reel,,0,0,0,,{where}{text}"
            )
    return "\n".join(lines) + "\n"
