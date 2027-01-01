# Reel Captions

Add Arabic or English word-by-word captions to your reels. It runs on your own computer, it is free, and your video is not uploaded anywhere.

![Four frames with Arabic and English captions, the spoken word in yellow](docs/demo.png)

- Listens to the video and writes the words with [Whisper](https://github.com/SYSTRAN/faster-whisper)
- Shows a few words at a time and highlights the one being spoken
- Detects the language, Arabic or English
- Joins Arabic letters correctly, and handles English words inside Arabic sentences
- Lets you fix any wrong word before making the final video
- Never changes your original video or overwrites a file

## Install

### Windows

Open **Terminal** from the Start menu and run these one at a time:

```
winget install Python.Python.3.12
winget install Gyan.FFmpeg
```

Close Terminal, open it again, and run:

```
py -m pip install https://github.com/RealAkarui/reel-captions/archive/refs/heads/main.zip
```

### Mac and Linux

Install [Python](https://www.python.org/downloads/) 3.10 or newer and [FFmpeg](https://ffmpeg.org/download.html), then run:

```
python3 -m pip install https://github.com/RealAkarui/reel-captions/archive/refs/heads/main.zip
```

## Use

**Windows, without typing:** download [drag-video-here.bat](drag-video-here.bat) (open it and click the download button), then drag your video onto it.

**With a command:**

```
py -m reelcaps myreel.mp4
```

On Mac and Linux, write `python3` instead of `py`.

You get two new files next to your video:

- `myreel-captions.mp4`, the finished reel
- `myreel.srt`, the words as text

The first run downloads the speech model, so it needs internet and takes longer.

### Fix wrong words

Whisper makes mistakes, mostly with dialects and names. To fix them first:

1. Run `py -m reelcaps myreel.mp4 --no-video`
2. Open `myreel.srt` in any text editor, correct the words, and save
3. Run `py -m reelcaps myreel.mp4 --srt myreel.srt`

The highlight follows the speech a little less exactly this way, because an `.srt` file only keeps the time of each caption and not of each word.

### Change the look

```
py -m reelcaps myreel.mp4 --highlight "#00E5FF" --size 150 --words 2 --position 0.5
```

| Option | What it does | Default |
| --- | --- | --- |
| `--model` | Speech model. `medium` and `large-v3` are more accurate but slower | `small` |
| `--language` | Spoken language: `ar`, `en` or another code. Set it if the wrong one is detected | `auto` |
| `--words` | Most words on screen at once | `3` |
| `--color` | Text colour | `#FFFFFF` |
| `--highlight` | Colour of the spoken word | `#FFD400` |
| `--size` | Text size | `130` |
| `--position` | Height on screen, from 0 (top) to 1 (bottom) | `0.68` |
| `--keep-tashkeel` | Keep the short vowel marks | off |

## Known limits

- It gets some words wrong, more in Arabic dialects than in English. Check the words before you post. `--model medium` or `large-v3` usually makes fewer mistakes but takes longer.
- It picks one main language per video. English words inside Arabic speech are often written in Arabic letters.
- Music or noise over the voice makes mistakes more likely.
- It has been tested on a few short reels so far, not on every kind of video.

## بالعربي

أداة مجانية تضيف كابشنز عربية أو إنجليزية للريلز كلمة بكلمة، وتشتغل على جهازك بدون رفع الفيديو لأي موقع.

1. ثبّت Python و FFmpeg بأوامر `winget` الموجودة فوق
2. ثبّت الأداة بأمر `pip install` الموجود فوق
3. اكتب `py -m reelcaps myreel.mp4`

ممكن تغلط الأداة ببعض الكلمات، خصوصًا باللهجات، فراجع الكلام قبل ما تنشر.

## Help out

Found a bug or a word that looks wrong on screen? [Open an issue](https://github.com/RealAkarui/reel-captions/issues). To work on the code:

```
pip install -e ".[dev]"
pytest
```

## License

The code is [MIT](LICENSE). The Tajawal font is by Boutros International, under the [SIL Open Font License](src/reelcaps/fonts/OFL.txt).
