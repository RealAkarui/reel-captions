import shutil
import subprocess
from types import SimpleNamespace

import pytest

from reelcaps import cli, transcribe
from reelcaps.ass import to_ass
from reelcaps.captions import Word, from_srt, group_words, strip_tashkeel, to_srt
from reelcaps.video import read_audio, video_size

WORDS = [
    Word("خد", 0.0, 0.3), Word("الفكرة", 0.3, 0.8), Word("بس", 0.8, 1.0),
    Word("لا", 1.0, 1.2), Word("تنسخ.", 1.2, 1.6), Word("تمام", 1.6, 1.9),
]
needs_ffmpeg = pytest.mark.skipif(not shutil.which("ffmpeg"), reason="FFmpeg is not installed")


def texts(captions):
    return [c.text for c in captions]


def test_groups_by_word_count_and_sentence_end():
    assert texts(group_words(WORDS)) == ["خد الفكرة بس", "لا تنسخ.", "تمام"]


def test_groups_split_on_pause_and_length():
    assert texts(group_words([Word("a", 0, 1), Word("b", 2, 3)])) == ["a", "b"]
    assert texts(group_words([Word("a" * 15, 0, 1), Word("b" * 15, 1, 2)])) == ["a" * 15, "b" * 15]


def test_srt_round_trip():
    captions = group_words(WORDS)
    again = from_srt(to_srt(captions))
    assert texts(again) == texts(captions)
    assert [(c.start, pytest.approx(c.end)) for c in again] == [(c.start, c.end) for c in captions]


def test_srt_from_windows_notepad():
    captions = from_srt("\ufeff1\r\n00:00:01,000 --> 00:00:02,500\r\nمرحبا\r\nبكم\r\n\r\n")
    assert texts(captions) == ["مرحبا بكم"]
    assert captions[0].start == 1.0


def test_strip_tashkeel_keeps_letters():
    assert strip_tashkeel("مُحَمَّدٌ أَآإ") == "محمد أآإ"


def test_ass_highlights_one_word_at_a_time_without_gaps():
    ass = to_ass(group_words(WORDS[:3]), 720, 1280, highlight="#FF8000")
    lines = [line for line in ass.splitlines() if line.startswith("Dialogue")]
    assert len(lines) == 3
    assert all(line.count("\\1c&H0080FF&") == 1 for line in lines)
    times = [line.split(",")[1:3] for line in lines]
    assert times[0][1] == times[1][0] and times[1][1] == times[2][0]
    assert "PlayResY: 1920" in ass


def test_ass_rejects_bad_colour():
    with pytest.raises(ValueError):
        to_ass([], 720, 1280, color="yellow")


def test_joins_split_words():
    pieces = [(" A", 0, 1), (".I", 1, 2), (".", 2, 3), (" Editor", 3, 4)]
    words = transcribe.join_pieces(SimpleNamespace(word=w, start=s, end=e) for w, s, e in pieces)
    assert words == [Word("A.I.", 0, 3), Word("Editor", 3, 4)]


def test_uses_processor_when_graphics_card_fails(monkeypatch):
    pytest.importorskip("numpy")
    devices = []

    def listen(audio, model_name, language, device):
        devices.append(device)
        if device != "cpu":
            raise RuntimeError("Library cublas64_12.dll is not found or cannot be loaded")
        return WORDS

    monkeypatch.setattr(transcribe, "read_audio", lambda video: b"\0" * 8)
    monkeypatch.setattr(transcribe, "_listen", listen)
    assert transcribe.transcribe("clip.mp4") == WORDS
    assert devices == ["auto", "cpu"]


@pytest.fixture
def clip(tmp_path):
    path = tmp_path / "my reel's clip.mp4"
    subprocess.run(
        ["ffmpeg", "-v", "error", "-f", "lavfi", "-i", "color=navy:s=180x320:d=2:r=10",
         "-f", "lavfi", "-i", "sine=d=2", "-shortest", str(path)], check=True)
    return path


@needs_ffmpeg
def test_full_run_never_overwrites(clip, monkeypatch, capsys):
    monkeypatch.setattr(transcribe, "transcribe", lambda *a: WORDS)
    before = clip.read_bytes()
    assert cli.main([str(clip)]) == 0
    srt = clip.with_suffix(".srt")
    assert "خد الفكرة بس" in srt.read_text(encoding="utf-8")
    assert cli.main([str(clip), "--srt", str(srt)]) == 0
    assert video_size(clip.with_name("my reel's clip-captions.mp4")) == (180, 320)
    assert clip.with_name("my reel's clip-captions-2.mp4").exists()
    assert clip.read_bytes() == before


@needs_ffmpeg
def test_rotated_phone_video_is_portrait(clip, tmp_path):
    rotated = tmp_path / "phone.mp4"
    subprocess.run(["ffmpeg", "-v", "error", "-display_rotation", "90", "-i", str(clip),
                    "-c", "copy", str(rotated)], check=True)
    assert video_size(rotated) == (320, 180)


@needs_ffmpeg
def test_reads_sound_at_16_khz(clip):
    seconds = len(read_audio(clip)) / 4 / 16000
    assert seconds == pytest.approx(2, abs=0.1)


@needs_ffmpeg
def test_srt_in_another_encoding_is_a_clear_error(clip, tmp_path, capsys):
    srt = tmp_path / "old.srt"
    srt.write_bytes("1\n00:00:00,000 --> 00:00:01,000\nمرحبا\n".encode("cp1256"))
    assert cli.main([str(clip), "--srt", str(srt)]) == 1
    assert "UTF-8" in capsys.readouterr().err


def test_missing_file_is_a_clear_error(capsys):
    assert cli.main(["nope.mp4"]) == 1
    assert "File not found" in capsys.readouterr().err
