"""Turn timed words into short captions, and read and write them as SRT."""

from __future__ import annotations

import re
from dataclasses import dataclass

# Short vowel marks. Most reels leave them out because they are hard to read small.
_TASHKEEL = re.compile("[\u0610-\u061a\u064b-\u065f\u0670\u06d6-\u06dc\u06df-\u06e8\u06ea-\u06ed]")
_SENTENCE_END = (".", "!", "?", "؟", "؛", "…")
_TIME_LINE = re.compile(
    r"(\d+):(\d{2}):(\d{2})[,.](\d{1,3})\s*-->\s*(\d+):(\d{2}):(\d{2})[,.](\d{1,3})"
)


@dataclass(frozen=True)
class Word:
    text: str
    start: float
    end: float


@dataclass(frozen=True)
class Caption:
    words: tuple[Word, ...]

    @property
    def text(self) -> str:
        return " ".join(word.text for word in self.words)

    @property
    def start(self) -> float:
        return self.words[0].start

    @property
    def end(self) -> float:
        return self.words[-1].end


def strip_tashkeel(text: str) -> str:
    return _TASHKEEL.sub("", text)


def group_words(
    words: list[Word], max_words: int = 3, max_chars: int = 20, max_gap: float = 0.5
) -> list[Caption]:
    """Split words into captions at pauses, sentence ends and length limits."""
    captions: list[Caption] = []
    current: list[Word] = []
    for word in words:
        if current:
            length = sum(len(w.text) + 1 for w in current) + len(word.text)
            if (
                len(current) >= max_words
                or length > max_chars
                or word.start - current[-1].end > max_gap
                or current[-1].text.endswith(_SENTENCE_END)
            ):
                captions.append(Caption(tuple(current)))
                current = []
        current.append(word)
    if current:
        captions.append(Caption(tuple(current)))
    return captions


def _srt_time(seconds: float) -> str:
    ms = max(0, round(seconds * 1000))
    return f"{ms // 3600000:02}:{ms // 60000 % 60:02}:{ms // 1000 % 60:02},{ms % 1000:03}"


def to_srt(captions: list[Caption]) -> str:
    return "\n".join(
        f"{i}\n{_srt_time(c.start)} --> {_srt_time(c.end)}\n{c.text}\n"
        for i, c in enumerate(captions, 1)
    )


def from_srt(content: str) -> list[Caption]:
    """Read captions from SRT text.

    SRT stores one time range per caption, so each word gets a share of that
    range in proportion to its length.
    """
    captions = []
    for block in re.split(r"\n\s*\n", content.lstrip("\ufeff").replace("\r\n", "\n")):
        lines = block.strip().split("\n")
        for i, line in enumerate(lines):
            match = _TIME_LINE.search(line)
            if match:
                break
        else:
            continue
        h1, m1, s1, ms1, h2, m2, s2, ms2 = match.groups()
        start = int(h1) * 3600 + int(m1) * 60 + int(s1) + int(ms1.ljust(3, "0")) / 1000
        end = int(h2) * 3600 + int(m2) * 60 + int(s2) + int(ms2.ljust(3, "0")) / 1000
        texts = " ".join(lines[i + 1 :]).split()
        if not texts or end <= start:
            continue
        per_char = (end - start) / sum(len(t) for t in texts)
        words, at = [], start
        for text in texts:
            words.append(Word(text, at, at + len(text) * per_char))
            at = words[-1].end
        captions.append(Caption(tuple(words)))
    return captions
