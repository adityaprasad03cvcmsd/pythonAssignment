"""
Read a PDF file stored in the "content" folder and write its text to
"content/output.txt".

Usage:
    python pdf_to_text.py              # uses the first PDF found in content/
    python pdf_to_text.py sample.pdf   # uses content/sample.pdf
"""

import logging
import sys
from pathlib import Path

# pypdf logs low-level warnings for damaged files; we report our own clear message instead.
logging.getLogger("pypdf").setLevel(logging.ERROR)

try:
    from pypdf import PdfReader
    from pypdf.errors import PdfReadError
except ImportError:
    print("Error: the 'pypdf' package is not installed. Run: pip install -r requirements.txt")
    sys.exit(1)

BASE_DIR = Path(__file__).resolve().parent
CONTENT_DIR = BASE_DIR / "content"
OUTPUT_FILE = CONTENT_DIR / "output.txt"


class ContentFolderNotFoundError(Exception):
    """Raised when the content folder does not exist."""


class PdfNotFoundError(Exception):
    """Raised when no PDF file is present in the content folder."""


def check_content_folder(folder: Path) -> None:
    """Make sure the content folder exists and really is a folder."""
    if not folder.exists():
        raise ContentFolderNotFoundError(
            f"The folder '{folder}' does not exist. "
            f"Create it and put a PDF file inside it."
        )
    if not folder.is_dir():
        raise ContentFolderNotFoundError(f"'{folder}' exists but is not a folder.")


def find_pdf(folder: Path, pdf_name: str | None = None) -> Path:
    """Return the PDF to read: the one named, or the first one in the folder."""
    if pdf_name:
        pdf_path = folder / pdf_name
        if not pdf_path.is_file():
            raise PdfNotFoundError(f"The PDF file '{pdf_name}' was not found in '{folder}'.")
        if pdf_path.suffix.lower() != ".pdf":
            raise PdfNotFoundError(f"'{pdf_name}' is not a PDF file.")
        return pdf_path

    pdf_files = sorted(p for p in folder.iterdir() if p.is_file() and p.suffix.lower() == ".pdf")
    if not pdf_files:
        raise PdfNotFoundError(f"No PDF file was found in '{folder}'. Add a .pdf file and try again.")
    if len(pdf_files) > 1:
        print(f"Note: {len(pdf_files)} PDF files found, using '{pdf_files[0].name}'.")
    return pdf_files[0]


def read_pdf(pdf_path: Path) -> str:
    """Extract the text of every page of the PDF."""
    try:
        reader = PdfReader(pdf_path)
    except PdfReadError as exc:
        raise PdfReadError(f"'{pdf_path.name}' could not be read; it may be damaged: {exc}") from exc

    if reader.is_encrypted:
        try:
            reader.decrypt("")
        except Exception as exc:
            raise PdfReadError(f"'{pdf_path.name}' is password protected.") from exc

    pages = []
    for number, page in enumerate(reader.pages, start=1):
        text = page.extract_text() or ""
        pages.append((number, text.strip()))

    if not any(text for _, text in pages):
        print("Warning: no text could be extracted (the PDF may contain only images).")
    return "\n\n".join(f"--- Page {n} ---\n{text}" for n, text in pages)


def ensure_output_file(output_file: Path) -> None:
    """Create output.txt if it is not there yet."""
    if output_file.exists() and not output_file.is_file():
        raise IsADirectoryError(f"'{output_file}' exists but is not a file.")
    if not output_file.exists():
        print(f"'{output_file.name}' was not found, creating it.")
        output_file.touch()


def write_output(output_file: Path, text: str) -> None:
    """Write the extracted text to output.txt."""
    ensure_output_file(output_file)
    output_file.write_text(text, encoding="utf-8")


def main() -> int:
    pdf_name = sys.argv[1] if len(sys.argv) > 1 else None

    try:
        check_content_folder(CONTENT_DIR)
        pdf_path = find_pdf(CONTENT_DIR, pdf_name)
        print(f"Reading '{pdf_path.name}'...")
        text = read_pdf(pdf_path)
        write_output(OUTPUT_FILE, text)
    except ContentFolderNotFoundError as exc:
        print(f"Error: {exc}")
        return 1
    except PdfNotFoundError as exc:
        print(f"Error: {exc}")
        return 2
    except PdfReadError as exc:
        print(f"Error: {exc}")
        return 3
    except PermissionError as exc:
        print(f"Error: permission denied: {exc.filename}")
        return 4
    except OSError as exc:
        print(f"Error: could not read or write a file: {exc}")
        return 5

    print(f"Done. Text written to '{OUTPUT_FILE}'.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
