from pathlib import Path
from pypdf.errors import PdfReadError
from FileService import FileService

import logging.config


logging.config.dictConfig({
    "version": 1,
    "disable_existing_loggers": False,
    "formatters": {
        "standard": {"format": "%(asctime)s %(levelname)s %(name)s - %(message)s"},
    },
    "handlers": {
        "console": {"class": "logging.StreamHandler", "formatter": "standard"},
    },
    "root": {"level": "INFO", "handlers": ["console"]},   # your code: INFO and above
    "loggers": {
        "pypdf": {"level": "ERROR"},                        # pypdf: ERROR and above only
    },
})
logger = logging.getLogger(__name__)

CONTENT_DIR = Path(__file__).resolve().parent / "content"


def main() -> None:
    service = FileService()
    try:
        page_number = int(input("enter the page number to be read\n"))

        text = service.readPdfFile(CONTENT_DIR / "Chemistry Questions.pdf", page_number)
        # content = processText(text)
        service.writeFile(CONTENT_DIR, "output.txt", text)
    except ValueError as exc:      # not a number, or page out of range
        logger.error("invalid page number: %s", exc)
        return
    except (FileNotFoundError, PdfReadError) as exc:
        logger.error("could not read pdf: %s", exc)
        return

    # result = service.write_file(CONTENT_DIR, "output.txt", text)
    # logger.info("write result: %s", result)


if __name__ == "__main__":
    main()