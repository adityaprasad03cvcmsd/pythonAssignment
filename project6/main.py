"""
Ask for a chapter name and print its questions from the MySQL database.

Set the MySQL login in the environment variables DB_USER and DB_PASSWORD first.
"""

import logging.config
import os
import sys

from DatabaseService import (
    DatabaseNotAvailableError,
    DatabaseOperationError,
    DatabaseService,
    TableNotAvailableError,
)
from entity.QuestionBank import QuestionBank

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

DB_HOST = "localhost"
DB_PORT = 3306
DB_NAME = "genai"


def main() -> int:
    # The login comes from the environment so the password is never stored in the code
    db_user = os.environ.get("DB_USER")
    db_password = os.environ.get("DB_PASSWORD")
    if not db_user or db_password is None:
        logger.error("set the environment variables DB_USER and DB_PASSWORD first")
        return 3

    chapter_name = input("Please enter the name of the chapter: \n").strip()
    if not chapter_name:
        logger.error("chapter name cannot be empty")
        return 1

    try:
        # This program only reads, so a missing database or table is an error, not something to create
        with DatabaseService(DB_HOST, DB_PORT, DB_NAME, db_user, db_password,
                             create_if_missing=False) as db:
            db.ensure_table()
            questions: list[QuestionBank] = db.get_by_chapter(chapter_name)
            if not questions:
                logger.warning("no questions found for chapter '%s'", chapter_name)
                for subject, chapter, count in db.count_by_chapter():
                    logger.info("available: %s / %s (%s questions)", subject, chapter, count)
                return 2
            for q in questions:
                print(f"{q.question_number}. {q.question}")
    except DatabaseNotAvailableError as exc:
        logger.error("database not available: %s", exc)
        return 3
    except TableNotAvailableError as exc:
        logger.error("table not available: %s", exc)
        return 4
    except DatabaseOperationError as exc:
        logger.error("database operation failed: %s", exc)
        return 5

    logger.info("done, found %s questions in chapter '%s'", len(questions), chapter_name)
    return 0


if __name__ == "__main__":
    sys.exit(main())
