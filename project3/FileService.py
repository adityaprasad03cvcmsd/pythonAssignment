import logging
from pathlib import Path

from pypdf import PdfReader
from pypdf.errors import PdfReadError

logger = logging.getLogger(__name__)

class FileService:
    def readPdfFile(self, path: Path, page_number: int) -> str:
        """Return the text of one page. page_number starts at 1, like in a PDF viewer."""
        path = Path(path)
        logger.info("reading page %s of pdf file %s", page_number, path)

        if not path.is_file():
            logger.error("pdf file not found at %s", path)
            raise FileNotFoundError(f"PDF file not found: {path}")

        try:
            reader = PdfReader(path)
        except PdfReadError:
            logger.exception("error reading pdf file %s", path)
            raise

        total_pages = reader.get_num_pages()
        logger.info("pdf has %s pages", total_pages)
        if page_number < 1 or page_number > total_pages:
            logger.error("page %s is out of range (1-%s)", page_number, total_pages)
            raise ValueError(f"Page number {page_number} is out of range, the PDF has pages 1-{total_pages}")

        # reader.pages starts at 0, so page 1 is reader.pages[0]
        return reader.pages[page_number - 1].extract_text() or ""



    def writeFile(self, path: Path, file_name: str, content) -> str:
        path = Path(path)
        target = path / file_name
        logger.info("writing text file to path=%s fileName=%s", path, file_name)

        if target.exists():
            logger.info("file exists, it will be overwritten")
        elif path.exists():
            logger.info("file does not exist, it will be created")
        else:
            logger.info("path does not exist, creating path and file")

        try:
            path.mkdir(parents=True, exist_ok=True)
            target.write_text(content, encoding="utf-8")
            return "success"
        except OSError:
            logger.exception("error writing file %s", target)
            return "failed"






