import logging
from pathlib import Path

from pypdf import PdfReader
from pypdf.errors import PdfReadError

logger = logging.getLogger(__name__)


class FileService:

    def read_pdf(self, path: Path) -> str:
        logger.info("reading pdf from %s", path)
        try:
            reader = PdfReader(path)
            content = ""
            for page in reader.pages:
                content += (page.extract_text() or "") + "\n"
            return content
        except PdfReadError:
            logger.exception("error at read_pdf for %s", path)
            raise

    def write_text_file(self, path: Path, file_name: str, content: str) -> None:
        path = Path(path)
        target = path / file_name
        logger.info("writing %s characters to %s", len(content), target)

        if target.exists():
            logger.info("file exists, it will be overwritten")
        elif path.exists():
            logger.info("file does not exist, it will be created")
        else:
            logger.info("path does not exist, creating it")

        try:
            path.mkdir(parents=True, exist_ok=True)
            target.write_text(content, encoding="utf-8")     # target, not path
        except OSError:
            logger.exception("error at write_text_file for %s", target)
            raise