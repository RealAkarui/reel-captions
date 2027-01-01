"""Turn speech into timed words with Whisper, running on this computer."""

from __future__ import annotations

from pathlib import Path

from .captions import Word
from .video import VideoError, read_audio


def transcribe(video: Path, model_name: str = "small", language: str | None = None) -> list[Word]:
    # Imported here because it is slow to load and not needed with --srt.
    import numpy as np

    # Read the sound with FFmpeg, because faster-whisper's own reader breaks on
    # some versions of the PyAV library.
    audio = np.frombuffer(read_audio(video), dtype=np.float32)
    try:
        return _listen(audio, model_name, language, "auto")
    except RuntimeError:
        # Many PCs have an NVIDIA card but not the CUDA files Whisper needs to use it.
        # That only shows up once it starts listening, not when the model loads.
        print("The graphics card could not be used, so the processor is doing the work instead...")
    try:
        return _listen(audio, model_name, language, "cpu")
    except RuntimeError as error:
        raise VideoError(f"The speech model stopped working.\nDetails: {error}") from error


def _listen(audio, model_name: str, language: str | None, device: str) -> list[Word]:
    from faster_whisper import WhisperModel

    try:
        model = WhisperModel(model_name, device=device, compute_type="auto")
    except RuntimeError:
        raise
    except Exception as error:
        raise VideoError(
            f"Could not load the speech model '{model_name}'. The first run needs internet to "
            f"download it, so check your connection and the model name.\nDetails: {error}"
        ) from error
    segments, _ = model.transcribe(
        audio, language=language, word_timestamps=True, vad_filter=True
    )
    # Listening happens while this loop runs, so it has to stay inside this function.
    return join_pieces(word for segment in segments for word in segment.words or [])


def join_pieces(pieces) -> list[Word]:
    """Whisper splits some words, such as A.I., into pieces. New words start with a space."""
    words: list[Word] = []
    for piece in pieces:
        text = piece.word.strip()
        if not text:
            continue
        if words and not piece.word[0].isspace():
            words[-1] = Word(words[-1].text + text, words[-1].start, piece.end)
        else:
            words.append(Word(text, piece.start, piece.end))
    return words
