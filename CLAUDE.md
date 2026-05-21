# Repo instructions

This repository is the public source for the `youtube-transcript-summary` Claude skill.

## Rules

- Keep `SKILL.md` generic and installation-location independent.
- Do not add personal absolute paths, local workspace names, or vault-specific defaults.
- Do not commit transcripts, audio, video, screenshots, generated PDFs, `pdf_data.json`, `.video_index.json`, or `raw_timestamped.txt`.
- Do not commit `.env`, API keys, browser cookies, local Claude settings, or Obsidian files.
- Keep files under 300 lines when possible.
- Run the redaction check before publishing.

## Checks

```bash
python3 -m py_compile generate_pdf.py
python3 -m unittest discover -s tests
python3 scripts/check_redaction.py
git diff --check
```
