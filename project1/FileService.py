import logging
from pathlib import Path

from pypdf import PdfReader
from pypdf.errors import PdfReadError

logger = logging.getLogger(__name__)

class FileService:
    def readPdfFile(self, path: Path) -> str:
        path = Path(path)
        logger.info("reading pdf file from path=%s", path)

        if not path.is_file():
            logger.error("pdf file not found at %s", path)
            raise FileNotFoundError(f"PDF file not found: {path}")

        try:
            reader = PdfReader(path)
            logger.info("pdf has %s pages", reader.get_num_pages())

            content = ""
            for page in reader.pages:  # iterate the pages, not the count
                content += (page.extract_text() or "") + "\n"
        except PdfReadError:
            logger.exception("error reading pdf file %s", path)
            raise

        return content



    def writeFile(self, path: Path, file_name: str, content) -> str:
        logger.info("writing pdf file to path=%s fileName=%s", path, file_name)
        path = Path(path)
        target = path / file_name

        if path.exists() and target.exists():
            logger.info("file exists")
        elif path.exists():
            logger.info("file does not exist but path exists, creating file")
            target.touch()
        else:
            logger.info("path does not exists, creating path and file")
            path.mkdir(parents=True, exist_ok=True)
            target.touch()

        try:
            target.write_text(content, encoding="utf-8")
            return "success"
        except OSError:
            logger.exception("error writing file %s", target)
            return "failed"






