# project1 – PDF to text

Reads a PDF stored in the `content/` folder and writes its text to `content/output.txt`.

## Setup

```
pip install -r requirements.txt
```

## Run

```
python pdf_to_text.py              # reads the first PDF in content/
python pdf_to_text.py sample.pdf   # reads a specific PDF in content/
```

`python create_sample_pdf.py` regenerates `content/sample.pdf` for testing.

## Error handling

| Case | What happens | Exit code |
|---|---|---|
| `content/` folder missing (or not a folder) | Error message, nothing written | 1 |
| No PDF in `content/`, or the named PDF is missing | Error message, nothing written | 2 |
| PDF damaged or password protected | Error message | 3 |
| `output.txt` not present | Message shown and the file is created, then written | 0 |
| No permission to read the PDF or write `output.txt` | Error message | 4 |
| `output.txt` exists but is a folder, or another file error | Error message | 5 |
| PDF has no extractable text (scanned images) | Warning, empty pages written | 0 |
