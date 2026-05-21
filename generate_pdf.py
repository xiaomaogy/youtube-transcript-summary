#!/usr/bin/env python3
"""Generate a timestamped YouTube transcript PDF from pdf_data.json."""

from __future__ import annotations

import argparse
import json
import os
import re
import sys
from pathlib import Path
from typing import Any, Iterable

REQUIRED_FIELDS = [
    "video_id",
    "title",
    "channel",
    "duration",
    "date",
    "output_filename",
    "summary",
    "sections",
]

DEFAULT_FONT_PATHS = [
    "/System/Library/Fonts/Supplemental/Arial Unicode.ttf",
    "/Library/Fonts/Arial Unicode.ttf",
    "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
    "/usr/share/fonts/truetype/noto/NotoSansCJK-Regular.ttc",
    r"C:\Windows\Fonts\arialuni.ttf",
    r"C:\Windows\Fonts\msyh.ttc",
]


def ts_to_seconds(timestamp: str) -> int:
    """Convert MM:SS or HH:MM:SS timestamps to seconds."""
    clean = timestamp.strip().strip("[]")
    parts = clean.split(":")
    try:
        if len(parts) == 3:
            hours, minutes, seconds = parts
            return int(hours) * 3600 + int(minutes) * 60 + int(float(seconds))
        if len(parts) == 2:
            minutes, seconds = parts
            return int(minutes) * 60 + int(float(seconds))
    except ValueError:
        return 0
    return 0


def make_yt_link(video_id: str, timestamp: str) -> str:
    """Build a YouTube URL with a timestamp anchor."""
    return f"https://www.youtube.com/watch?v={video_id}&t={ts_to_seconds(timestamp)}s"


def safe_text(value: Any, unicode_font: bool = True) -> str:
    """Normalize punctuation and optionally restrict text to built-in PDF fonts."""
    text = str(value)
    replacements = {
        "‘": "'",
        "’": "'",
        "“": '"',
        "”": '"',
        "—": "-",
        "–": "-",
        " ": " ",
    }
    for old, new in replacements.items():
        text = text.replace(old, new)
    if not unicode_font:
        text = text.encode("latin-1", "replace").decode("latin-1")
    return text


def candidate_font_paths(cli_font: str | None = None) -> Iterable[Path]:
    """Yield user-provided and common Unicode font paths."""
    for raw_path in [cli_font, os.environ.get("YTS_FONT_PATH"), *DEFAULT_FONT_PATHS]:
        if raw_path:
            yield Path(raw_path).expanduser()


def validate_data(data: dict[str, Any]) -> None:
    """Validate the minimum JSON schema expected by the PDF renderer."""
    missing = [field for field in REQUIRED_FIELDS if field not in data]
    if missing:
        raise ValueError(f"Missing required fields in pdf_data.json: {missing}")
    if not isinstance(data["summary"], list):
        raise ValueError("summary must be a list")
    if not isinstance(data["sections"], list):
        raise ValueError("sections must be a list")


def require_fpdf():
    """Import fpdf2 and show a clear install message when unavailable."""
    try:
        from fpdf import FPDF
    except ImportError as exc:
        message = "Missing dependency: install with `python3 -m pip install -r requirements.txt`."
        raise SystemExit(message) from exc
    return FPDF


def setup_font(pdf: Any, font_path: str | None = None) -> str:
    """Register the first available Unicode font and return the family name."""
    for path in candidate_font_paths(font_path):
        if not path.exists():
            continue
        family = re.sub(r"[^A-Za-z0-9_]", "_", path.stem)[:40] or "UnicodeFont"
        try:
            pdf.add_font(family, "", str(path))
            pdf.add_font(family, "B", str(path))
            pdf.add_font(family, "I", str(path))
            return family
        except Exception as exc:  # pragma: no cover - depends on local font parser support
            print(f"Warning: could not load font {path}: {exc}", file=sys.stderr)
    print("Warning: no Unicode font found; non-Latin text may be replaced.", file=sys.stderr)
    return "Helvetica"


def generate_pdf(data: dict[str, Any], font_path: str | None = None) -> Path:
    """Render the transcript summary PDF and return the output path."""
    validate_data(data)
    FPDF = require_fpdf()

    class TranscriptPDF(FPDF):
        def __init__(self) -> None:
            super().__init__()
            self.font_family_name = "Helvetica"

        def header(self) -> None:
            return None

        def footer(self) -> None:
            self.set_y(-15)
            self.set_font(self.font_family_name, "I", 8)
            self.cell(0, 10, f"Page {self.page_no()}/{{nb}}", new_x="LMARGIN", new_y="TOP", align="C")

    pdf = TranscriptPDF()
    font = setup_font(pdf, font_path)
    pdf.font_family_name = font
    unicode_font = font != "Helvetica"
    pdf.alias_nb_pages()
    pdf.set_auto_page_break(auto=True, margin=15)

    video_id = str(data["video_id"])
    output_path = Path(str(data["output_filename"]))

    pdf.add_page()
    pdf.set_font(font, "B", 24)
    pdf.multi_cell(0, 12, safe_text(data["title"], unicode_font))
    pdf.ln(10)
    pdf.set_font(font, "", 12)
    pdf.cell(0, 8, f"Channel: {safe_text(data['channel'], unicode_font)}", new_x="LMARGIN", new_y="NEXT")
    pdf.cell(0, 8, f"Duration: {safe_text(data['duration'], unicode_font)}", new_x="LMARGIN", new_y="NEXT")
    pdf.cell(0, 8, f"Date: {safe_text(data['date'], unicode_font)}", new_x="LMARGIN", new_y="NEXT")

    pdf.add_page()
    pdf.set_font(font, "B", 18)
    pdf.cell(0, 10, "Timestamped Summary", new_x="LMARGIN", new_y="NEXT")
    pdf.ln(5)

    for item in data["summary"]:
        timestamp = str(item["ts"])
        label = f"[{timestamp}]"
        link = make_yt_link(video_id, timestamp)
        pdf.set_font(font, "B", 11)
        pdf.set_text_color(0, 102, 204)
        pdf.cell(pdf.get_string_width(label) + 2, 7, label, link=link)
        pdf.set_text_color(0, 0, 0)
        pdf.set_font(font, "", 11)
        line = f" {item['title']} - {item['desc']}"
        pdf.multi_cell(0, 7, safe_text(line, unicode_font))
        pdf.ln(2)

    for section in data["sections"]:
        pdf.add_page()
        timestamp = str(section["ts"])
        heading = f"{section['title']} [{timestamp}]"
        pdf.set_font(font, "B", 16)
        pdf.set_text_color(0, 102, 204)
        pdf.multi_cell(0, 10, safe_text(heading, unicode_font), link=make_yt_link(video_id, timestamp))
        pdf.set_text_color(0, 0, 0)
        pdf.ln(4)

        snapshot = str(section.get("snapshot", ""))
        if snapshot and Path(snapshot).exists():
            try:
                pdf.image(snapshot, x=10, w=pdf.w - 20)
                pdf.ln(5)
            except Exception as exc:  # pragma: no cover - depends on image codec support
                print(f"Warning: could not embed {snapshot}: {exc}", file=sys.stderr)

        pdf.set_font(font, "", 11)
        for paragraph in section.get("paragraphs", []):
            pdf.multi_cell(0, 6, safe_text(paragraph, unicode_font))
            pdf.ln(3)

    pdf.output(str(output_path))
    return output_path


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input", default="pdf_data.json", help="Path to the transcript JSON payload")
    parser.add_argument("--output", help="Override output_filename from the JSON payload")
    parser.add_argument("--font", help="Path to a Unicode TrueType font; overrides YTS_FONT_PATH")
    return parser.parse_args()


def main() -> int:
    args = parse_args()
    input_path = Path(args.input)
    if not input_path.exists():
        print(f"Error: {input_path} not found in {Path.cwd()}", file=sys.stderr)
        return 1
    with input_path.open(encoding="utf-8") as fh:
        data = json.load(fh)
    if args.output:
        data["output_filename"] = args.output
    try:
        output_path = generate_pdf(data, args.font)
    except ValueError as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 1
    print(f"PDF generated: {output_path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
