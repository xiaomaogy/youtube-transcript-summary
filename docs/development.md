# Development

Run checks before committing:

```bash
python3 -m py_compile generate_pdf.py scripts/check_redaction.py
python3 -m unittest discover -s tests
python3 scripts/check_redaction.py
```

Generated transcript folders, media, screenshots, PDFs, and local environment files must stay untracked.
