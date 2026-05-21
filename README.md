# YouTube Transcript Summary

A Claude skill for turning YouTube videos into organized transcripts, timestamped summaries, and PDF notes with embedded video snapshots.

## What it does

- Downloads YouTube subtitles with `yt-dlp` when available.
- Falls back to audio transcription when subtitles are missing.
- Organizes raw caption lines into readable sections without dropping content.
- Generates clickable YouTube timestamp links.
- Produces PDF output with section screenshots by default.
- Produces markdown output when the user asks for no screenshots or markdown only.

## Install

Copy this repo into your Claude skills folder:

```bash
git clone https://github.com/OWNER/youtube-transcript-summary.git ~/.claude/skills/youtube-transcript-summary
cd ~/.claude/skills/youtube-transcript-summary
python3 -m pip install -r requirements.txt
```

Replace `OWNER` with the GitHub owner after forking or installing.

## System dependencies

Install these with your platform package manager:

- `yt-dlp`
- `ffmpeg`
- Python 3.10+

Optional fallback dependencies:

- `OPENAI_API_KEY` for OpenAI Whisper API transcription.
- `openai-whisper` for local Whisper transcription.

## Configuration

Set environment variables only in your shell, Claude settings, or a local `.env` file that is not committed.

| Variable | Purpose |
|---|---|
| `YT_TRANSCRIPTS_DIR` | Output folder for generated video folders. Defaults to `youtube-transcripts/`. |
| `OPENAI_API_KEY` | Optional API key for transcription fallback when subtitles are unavailable. |
| `WHISPER_LANG` | Optional language code for Whisper, such as `en`, `zh`, or `ja`. |
| `YOUTUBE_TRANSCRIPT_SUMMARY_DIR` | Path to this installed skill. Defaults to `$HOME/.claude/skills/youtube-transcript-summary`. |
| `YTS_FONT_PATH` | Optional path to a Unicode TrueType font for PDF rendering. |

## Privacy notes

This skill can generate transcripts, audio, video clips, snapshots, and PDFs locally. Those runtime files are ignored by git and should not be committed.

Browser cookies are not used by default. If a private or members-only video requires cookies, ask the user before adding `--cookies-from-browser`, because it accesses logged-in browser session data.

Never commit `.env`, API keys, browser cookies, local Claude settings, Obsidian workspace state, generated media, or transcript outputs.

## PDF generation

The skill writes a `pdf_data.json` payload in the video folder and runs:

```bash
python3 "$YOUTUBE_TRANSCRIPT_SUMMARY_DIR/generate_pdf.py" --input pdf_data.json
```

The renderer reads the JSON, embeds available snapshots, and links timestamps to YouTube. For CJK text, set `YTS_FONT_PATH` to a glyf-based `.ttf` font when your system default fonts are insufficient.

## Development checks

```bash
python3 -m py_compile generate_pdf.py
python3 -m unittest discover -s tests
python3 scripts/check_redaction.py
```
