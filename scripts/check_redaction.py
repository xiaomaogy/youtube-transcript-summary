#!/usr/bin/env python3
"""Fail if public files contain private paths, tokens, or generated artifacts."""

from __future__ import annotations

import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
TEXT_EXTENSIONS = {".md", ".py", ".txt", ".yml", ".yaml", ".json", ".example", ""}
PRIVATE_PATTERN_PARTS = [
    ["vinc", "entgao"],
    ["/Us", "ers/"],
    ["Desktop/", "claude_code"],
    ["vault/raw/", "transcripts"],
    ["VIP", "直播"],
    ["2028年", "AI"],
    ["sk-", "[A-Za-z0-9]"],
    ["ghp_", "[A-Za-z0-9]"],
    ["OPENAI_", "API_KEY=", "\\S+"],
]
PRIVATE_PATTERNS = [re.compile("".join(parts)) for parts in PRIVATE_PATTERN_PARTS]
GENERATED_NAMES = {
    "audio_compressed.mp3",
    "pdf_data.json",
    "raw_timestamped.txt",
    "video_data.json",
    ".video_index.json",
    "settings.local.json",
}
GENERATED_SUFFIXES = {".mp3", ".mp4", ".m4a", ".webm", ".wav", ".vtt", ".srt", ".jpg", ".jpeg", ".png", ".pdf"}
SKIP_DIRS = {".git", "__pycache__", ".pytest_cache", ".mypy_cache", ".ruff_cache"}


def iter_files() -> list[Path]:
    files: list[Path] = []
    for path in ROOT.rglob("*"):
        if any(part in SKIP_DIRS for part in path.parts):
            continue
        if path.is_file():
            files.append(path)
    return files


def main() -> int:
    errors: list[str] = []
    for path in iter_files():
        rel = path.relative_to(ROOT)
        if path.name in GENERATED_NAMES or path.suffix.lower() in GENERATED_SUFFIXES:
            errors.append(f"generated/private artifact present: {rel}")
            continue
        if path.suffix not in TEXT_EXTENSIONS and not path.name.endswith(".example"):
            continue
        try:
            text = path.read_text(encoding="utf-8")
        except UnicodeDecodeError:
            continue
        for pattern in PRIVATE_PATTERNS:
            if pattern.search(text):
                errors.append(f"private pattern {pattern.pattern!r} in {rel}")
    if errors:
        for error in errors:
            print(error, file=sys.stderr)
        return 1
    print("redaction check passed")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
