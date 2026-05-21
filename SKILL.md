---
name: youtube-transcript-summary
description: Download YouTube transcripts, organize them into readable text, and produce a timestamped summary. By default, capture video snapshots and generate a PDF with clickable YouTube timestamps. If the user says "no screenshots", "no snapshots", "no images", "markdown only", or "just text", produce markdown instead.
allowed-tools: Bash,Read,Write,AskUserQuestion
---

# YouTube Transcript & Summary

Use this skill when the user provides a YouTube URL and wants a transcript, summary, organized notes, or a PDF with timestamped snapshots.

## Defaults

- Default output: one PDF with section screenshots and clickable timestamps.
- Opt-out output: one markdown file when the user asks for no screenshots/images or markdown only.
- Output folder: `$YT_TRANSCRIPTS_DIR` when set, otherwise `youtube-transcripts/` under the current working directory.
- One video gets one dedicated subfolder named from the sanitized video title.
- Runtime files are local only; clean up audio, video, snapshots, and JSON after finishing.

## Workflow

Replace `YOUTUBE_URL` with the user's URL before running commands.

### 1. Prepare metadata and folder

```bash
ORIGINAL_DIR=$(pwd)
BASE_DIR="${YT_TRANSCRIPTS_DIR:-youtube-transcripts}"
mkdir -p "$BASE_DIR"

VIDEO_ID=$(python3 - <<'PY'
import re, sys
url = "YOUTUBE_URL"
patterns = [r"(?:v=|/v/|youtu\.be/)([A-Za-z0-9_-]{11})", r"embed/([A-Za-z0-9_-]{11})"]
for pattern in patterns:
    match = re.search(pattern, url)
    if match:
        print(match.group(1))
        raise SystemExit(0)
print("Could not parse YouTube video ID", file=sys.stderr)
raise SystemExit(1)
PY
)

INDEX_FILE="$BASE_DIR/.video_index.json"
EXISTING_DIR=""
if [ -f "$INDEX_FILE" ]; then
  EXISTING_DIR=$(VIDEO_ID="$VIDEO_ID" INDEX_FILE="$INDEX_FILE" python3 - <<'PY' 2>/dev/null || true
import json, os
with open(os.environ["INDEX_FILE"], encoding="utf-8") as fh:
    print(json.load(fh).get(os.environ["VIDEO_ID"], ""))
PY
)
fi

if [ -n "$EXISTING_DIR" ] && [ -d "$BASE_DIR/$EXISTING_DIR" ]; then
  VIDEO_DIR="$BASE_DIR/$EXISTING_DIR"
  cd "$VIDEO_DIR"
  if ls *.pdf *.md >/dev/null 2>&1; then
    echo "Output already exists in $VIDEO_DIR"
    ls *.pdf *.md 2>/dev/null
  fi
else
  METADATA=$(yt-dlp --print "%(title)s|||%(channel)s|||%(duration_string)s|||%(upload_date)s|||%(id)s" "YOUTUBE_URL")
  TITLE=$(printf '%s' "$METADATA" | python3 -c 'import sys; print(sys.stdin.read().split("|||")[0])')
  DIR_NAME=$(BASE_DIR="$BASE_DIR" VIDEO_ID="$VIDEO_ID" VIDEO_TITLE="$TITLE" python3 - <<'PY'
import json, os, re
base_dir = os.environ["BASE_DIR"]
video_id = os.environ["VIDEO_ID"]
title = os.environ["VIDEO_TITLE"]
name = re.sub(r'[/\\:*?"<>|]', '', title).strip('. ')[:80].strip() or video_id
base = name
idx_path = os.path.join(base_dir, '.video_index.json')
idx = {}
if os.path.exists(idx_path):
    with open(idx_path, encoding='utf-8') as fh:
        idx = json.load(fh)
count = 2
while os.path.isdir(os.path.join(base_dir, name)) and idx.get(video_id) != name:
    name = f"{base}_{count}"
    count += 1
print(name)
PY
)
  VIDEO_DIR="$BASE_DIR/$DIR_NAME"
  mkdir -p "$VIDEO_DIR"
  BASE_DIR="$BASE_DIR" VIDEO_ID="$VIDEO_ID" DIR_NAME="$DIR_NAME" python3 - <<'PY'
import json, os
idx_path = os.path.join(os.environ["BASE_DIR"], ".video_index.json")
idx = {}
if os.path.exists(idx_path):
    with open(idx_path, encoding="utf-8") as fh:
        idx = json.load(fh)
idx[os.environ["VIDEO_ID"]] = os.environ["DIR_NAME"]
with open(idx_path, "w", encoding="utf-8") as fh:
    json.dump(idx, fh, ensure_ascii=False, indent=2)
PY
  cd "$VIDEO_DIR"
fi
```

If `yt-dlp` reports that browser cookies are needed for authorized content, ask the user for explicit permission before adding `--cookies-from-browser` to commands. Browser cookies access logged-in session data.

### 2. Check tools

```bash
command -v yt-dlp
command -v ffmpeg
python3 -m pip show fpdf2 >/dev/null || python3 -m pip install fpdf2
```

If `yt-dlp` or `ffmpeg` is missing, install them with the platform package manager or tell the user what to install.

### 3. Download subtitles

```bash
yt-dlp --list-subs "YOUTUBE_URL" 2>&1
```

Choose the best subtitle language. Prefer manual subtitles, then automatic captions. Use `zh.*` for Chinese, `en.*` for English, or omit `--sub-langs` when unsure.

```bash
yt-dlp --write-sub --sub-langs "en.*" --skip-download --output "transcript_temp" "YOUTUBE_URL" || true
if ! ls transcript_temp*.vtt >/dev/null 2>&1; then
  yt-dlp --write-auto-sub --sub-langs "en.*" --skip-download --output "transcript_temp" "YOUTUBE_URL" || true
fi
```

For non-English videos, rerun the same commands with the appropriate language pattern.

### 4. Fallback transcription when no subtitles exist

Only use this when no `.vtt` file exists. It requires `OPENAI_API_KEY` in the environment and may incur API cost. If the key is absent, use local Whisper when available.

```bash
if ! ls transcript_temp*.vtt >/dev/null 2>&1; then
  yt-dlp -x --audio-format mp3 --output "audio_%(id)s.%(ext)s" "YOUTUBE_URL"
  AUDIO_FILE=$(ls audio_*.mp3 | head -n 1)
  ffmpeg -i "$AUDIO_FILE" -ac 1 -ar 16000 -b:a 48k audio_compressed.mp3 -y
  rm -f "$AUDIO_FILE"
  if [ -n "$OPENAI_API_KEY" ]; then
    python3 - <<'PY'
from openai import OpenAI
import os
client = OpenAI()
language = os.environ.get("WHISPER_LANG") or None
with open("audio_compressed.mp3", "rb") as audio:
    kwargs = {"model": "whisper-1", "file": audio, "response_format": "verbose_json", "timestamp_granularities": ["segment"]}
    if language:
        kwargs["language"] = language
    result = client.audio.transcriptions.create(**kwargs)
with open("transcript_temp.vtt", "w", encoding="utf-8") as out:
    out.write("WEBVTT\n\n")
    for seg in result.segments:
        start, end = float(seg.start), float(seg.end)
        out.write(f"00:{int(start//60):02d}:{start%60:06.3f} --> 00:{int(end//60):02d}:{end%60:06.3f}\n{seg.text.strip()}\n\n")
PY
  else
    command -v whisper >/dev/null || python3 -m pip install openai-whisper
    whisper audio_compressed.mp3 --model base --output_format vtt
    mv audio_compressed.vtt transcript_temp.vtt
  fi
fi
```

### 5. Download video for snapshots unless opted out

Skip this step only when the user asked for no screenshots/images or markdown only.

```bash
yt-dlp -f "bestvideo[height<=480]+bestaudio/best[height<=480]" --merge-output-format mp4 --output "video_temp.%(ext)s" "YOUTUBE_URL" || \
  yt-dlp -f "best[height<=480]" --output "video_temp.%(ext)s" "YOUTUBE_URL"
```

### 6. Parse VTT into timestamped raw text

```bash
VTT_FILE=$(ls transcript_temp*.vtt 2>/dev/null || ls *.vtt 2>/dev/null | head -n 1)
VTT_FILE="$VTT_FILE" python3 - <<'PY' > raw_timestamped.txt
import os, re
entries = []
current = "[00:00]"
seen = set()
with open(os.environ["VTT_FILE"], encoding="utf-8") as fh:
    for line in fh:
        line = line.strip()
        if "-->" in line:
            m = re.match(r"(?:(\d+):)?(\d{2}):(\d{2})", line)
            if m:
                h = int(m.group(1) or 0); minute = int(m.group(2)); sec = int(m.group(3))
                current = f"[{h:02d}:{minute:02d}:{sec:02d}]" if h else f"[{minute:02d}:{sec:02d}]"
        elif line and not line.startswith(("WEBVTT", "Kind:", "Language:")) and not re.match(r"^\d+$", line):
            text = re.sub(r"<[^>]*>", "", line).replace("&amp;", "&").replace("&gt;", ">").replace("&lt;", "<").strip()
            if text and text not in seen:
                seen.add(text)
                entries.append((current, text))
for ts, text in entries:
    print(f"{ts} {text}")
PY
```

Read `raw_timestamped.txt` with the Read tool.

### 7. Organize content

Use your language understanding, not another script.

- Preserve every raw transcript line's meaning in order.
- Group captions into readable paragraphs.
- Create section headings at major topic shifts, usually every 2-5 minutes.
- Write a timestamped summary with 5-15 bullets depending on video length.
- Make each timestamp link to `https://www.youtube.com/watch?v=VIDEO_ID&t=SECONDSs`.
- Keep the speaker's meaning; fix caption artifacts but do not rewrite claims.

### 8. Extract section frames for PDF mode

Run one command per section timestamp.

```bash
VIDEO_FILE=$(ls video_temp.* 2>/dev/null | head -n 1)
ffmpeg -ss MM:SS -i "$VIDEO_FILE" -frames:v 1 -q:v 2 snapshot_MMSS.jpg -y
```

Use filenames like `snapshot_0000.jpg`, `snapshot_0215.jpg`, and `snapshot_1000.jpg`.

### 9. Write output

For markdown mode, write `{Sanitized Video Title}.md` in the video folder with the summary and organized transcript.

For PDF mode, use Write to create `pdf_data.json` in the video folder:

```json
{
  "video_id": "VIDEO_ID",
  "title": "Video Title",
  "channel": "Channel Name",
  "duration": "12:34",
  "date": "2026-01-01",
  "output_filename": "Video Title.pdf",
  "summary": [{"ts": "00:00", "title": "Introduction", "desc": "Opening context."}],
  "sections": [{"title": "Introduction", "ts": "00:00", "snapshot": "snapshot_0000.jpg", "paragraphs": ["Organized transcript text."]}]
}
```

Then run:

```bash
SKILL_DIR="${YOUTUBE_TRANSCRIPT_SUMMARY_DIR:-$HOME/.claude/skills/youtube-transcript-summary}"
python3 "$SKILL_DIR/generate_pdf.py" --input pdf_data.json
```

### 10. Clean up and report

```bash
rm -f transcript_temp*.vtt audio_*.mp3 audio_compressed.mp3 video_temp.* snapshot_*.jpg pdf_data.json video_data.json
cd "$ORIGINAL_DIR"
```

Tell the user the final file path and show the timestamped summary.