import re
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
        text = service.read_pdf(CONTENT_DIR / "Chemistry Questions.pdf")
        content = processText(text)
        service.write_text_file(CONTENT_DIR, "output.txt", content)
    except ValueError as exc:      # not a number, or page out of range
        logger.error("invalid page number: %s", exc)
        return
    except (FileNotFoundError, PdfReadError) as exc:
        logger.error("could not read pdf: %s", exc)
        return

    # result = service.write_file(CONTENT_DIR, "output.txt", text)
    # logger.info("write result: %s", result)

# Matches lines like "Answer: B) Kilogram (kg)"
#   ^ / $          start / end of a line (because of re.MULTILINE)
#   [ \t]*         any spaces or tabs (not \s, which would also match a line break)
#   Answer[ \t]*:  the word "Answer", optional spaces, then a colon
#   (.+?)          capture group: the answer text (as little as possible)
#   [ \t\r]*$      trailing spaces, and the \r of Windows line endings
ANSWER_PATTERN = re.compile(r"^[ \t]*Answer[ \t]*:[ \t]*(.+?)[ \t\r]*$", re.MULTILINE | re.IGNORECASE)


def processText(text: str) -> str:
    answers = ANSWER_PATTERN.findall(text)    # list of the captured answer texts
    logger.info("found %s answers", len(answers))
    return "\n".join(answers)

if __name__ == "__main__":
    main()