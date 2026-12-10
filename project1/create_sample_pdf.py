"""Create a small two-page sample PDF at content/sample.pdf (no extra libraries needed)."""

from pathlib import Path

CONTENT_DIR = Path(__file__).resolve().parent / "content"

PAGES = [
    ["Sample PDF - Page 1", "This file was created to test pdf_to_text.py.", "Python can read PDF files with pypdf."],
    ["Sample PDF - Page 2", "The extracted text is written to content/output.txt."],
]


def escape(text: str) -> str:
    return text.replace("\\", "\\\\").replace("(", "\\(").replace(")", "\\)")


def build_pdf(pages: list[list[str]]) -> bytes:
    n = len(pages)
    font_id = 3 + 2 * n
    objects = [
        b"<< /Type /Catalog /Pages 2 0 R >>",
        ("<< /Type /Pages /Kids [%s] /Count %d >>"
         % (" ".join(f"{3 + 2 * i} 0 R" for i in range(n)), n)).encode(),
    ]
    for i, lines in enumerate(pages):
        content = "BT /F1 14 Tf 72 740 Td 20 TL " + " ".join(f"({escape(l)}) Tj T*" for l in lines) + " ET"
        objects.append(
            (f"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 612 792] "
             f"/Resources << /Font << /F1 {font_id} 0 R >> >> /Contents {4 + 2 * i} 0 R >>").encode()
        )
        objects.append(f"<< /Length {len(content)} >>\nstream\n{content}\nendstream".encode())
    objects.append(b"<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>")

    out = bytearray(b"%PDF-1.4\n")
    offsets = []
    for num, obj in enumerate(objects, start=1):
        offsets.append(len(out))
        out += f"{num} 0 obj\n".encode() + obj + b"\nendobj\n"
    xref = len(out)
    out += f"xref\n0 {len(objects) + 1}\n0000000000 65535 f \n".encode()
    out += b"".join(f"{o:010d} 00000 n \n".encode() for o in offsets)
    out += f"trailer\n<< /Size {len(objects) + 1} /Root 1 0 R >>\nstartxref\n{xref}\n%%EOF\n".encode()
    return bytes(out)


if __name__ == "__main__":
    CONTENT_DIR.mkdir(exist_ok=True)
    target = CONTENT_DIR / "sample.pdf"
    target.write_bytes(build_pdf(PAGES))
    print(f"Created {target}")
