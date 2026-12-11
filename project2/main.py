import logging
import logging.config
import sys
from pathlib import Path

from pypdf.errors import PdfReadError

from FileService import FileService

logging.config.dictConfig({
    "version": 1,
    "disable_existing_loggers": False,
    "formatters": {
        "standard": {"format": "%(asctime)s %(levelname)s %(name)s - %(message)s"},
    },
    "handlers": {
        "console": {"class": "logging.StreamHandler", "formatter": "standard"},
    },
    "root": {"level": "INFO", "handlers": ["console"]},
    "loggers": {"pypdf": {"level": "ERROR"}},
})
logger = logging.getLogger(__name__)

CONTENT_DIR = Path(__file__).resolve().parent / "content"


def main() -> None:
    if not CONTENT_DIR.is_dir():
        logger.error("content folder not found: %s", CONTENT_DIR)
        sys.exit(1)

    service = FileService()
    for folder, subfolders, files in CONTENT_DIR.walk():
        logger.info("folder: %s, subfolders: %s, files: %s", folder, subfolders, files)
        for file in files:
            if file.lower().endswith(".pdf"):
                try:
                    content = service.read_pdf(folder / file)
                    service.write_text_file(folder, "output.txt", content)
                except (PdfReadError, OSError):
                    logger.exception("failed on %s", folder / file)
                    continue        # skip this PDF, keep going


if __name__ == "__main__":
    main()