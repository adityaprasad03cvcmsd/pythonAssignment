"""
Load a question PDF, extract each question with a regular expression,
and store the questions in a MySQL database.

Set the MySQL login in the environment variables DB_USER and DB_PASSWORD first.

Usage:
    python main.py                       # reads content/Chemistry Questions.pdf
    python main.py "Physics.pdf"         # another PDF in the content folder
"""

import logging.config
import os
import sys
from pathlib import Path

from pypdf.errors import PdfReadError

from DatabaseService import (
    DatabaseNotAvailableError,
    DatabaseOperationError,
    DatabaseService,
    TableNotAvailableError,
)
from FileService import FileService
from QuestionParser import parse_questions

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
DEFAULT_PDF = "Chemistry Questions.pdf"
DB_HOST = "localhost"
DB_PORT = 3306
DB_NAME = "genai"


def main() -> int:
    pdf_path = CONTENT_DIR / (sys.argv[1] if len(sys.argv) > 1 else DEFAULT_PDF)

    # The login comes from the environment so the password is never stored in the code
    db_user = os.environ.get("DB_USER") or ""
    db_password = os.environ.get("DB_PASSWORD") or ""
    if not db_user or db_password is None:
        logger.error("set the environment variables DB_USER and DB_PASSWORD first")
        return 3

    # 1. Load the PDF
    if not pdf_path.is_file():
        logger.error("pdf file not found: %s", pdf_path)
        return 1
    try:
        text = FileService().read_pdf(pdf_path)
    except PdfReadError as exc:
        logger.error("could not read pdf: %s", exc)
        return 1

    # 2. Extract the questions with a regular expression
    questions = parse_questions(text)
    if not questions:
        logger.error("no questions found in %s", pdf_path.name)
        return 2

    # 3. Store them in the database
    try:
        with DatabaseService(DB_HOST, DB_PORT, DB_NAME, db_user, db_password) as db:
            db.ensure_table()
            db.save_questions(questions)
            for subject, chapter, count in db.count_by_chapter():
                logger.info("in database: %s / %s: %s questions", subject, chapter, count)
    except DatabaseNotAvailableError as exc:
        logger.error("database not available: %s", exc)
        return 3
    except TableNotAvailableError as exc:
        logger.error("table not available: %s", exc)
        return 4
    except DatabaseOperationError as exc:
        logger.error("database operation failed: %s", exc)
        return 5

    logger.info("done, questions stored in %s:%s/%s", DB_HOST, DB_PORT, DB_NAME)
    return 0


if __name__ == "__main__":
    sys.exit(main())
