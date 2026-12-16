"""
Store different types of questions in MySQL, then read them back and print them.

Set the MySQL login in the environment variables DB_USER and DB_PASSWORD first.
"""

import logging.config
import os
import sys

from entity.Question import MultipleChoiceQuestion, Question, SubjectiveQuestion, TrueFalseQuestion
from repository.MySqlQuestionRepository import MySqlQuestionRepository
from repository.QuestionRepository import QuestionRepository, RepositoryError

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
})
logger = logging.getLogger(__name__)

DB_HOST = "localhost"
DB_PORT = 3306
DB_NAME = "genai"


def sample_questions() -> list[Question]:
    return [
        TrueFalseQuestion(text="Earth is round", correct_answer=True),
        MultipleChoiceQuestion(
            text="What is the color of a leaf typically?",
            choices=["Red", "Blue", "Green", "White"],
            correct_choice="Green",
        ),
        SubjectiveQuestion(
            text="Describe the properties of steel",
            model_answer="Steel is an alloy of iron and carbon. It is strong, hard and ductile, "
                         "conducts heat and electricity, and can rust unless it is protected.",
        ),
    ]


def store_and_show(repository: QuestionRepository, questions: list[Question]) -> None:
    """Uses only the interface, so it works with any kind of store and any kind of question."""
    for question in questions:
        repository.save(question)

    for number, question in enumerate(repository.find_all(), start=1):
        print(f"\nQ{number} - {question.display()}")
        print(f"  [{type(question).__name__}] Answer: {question.answer_text}")


def main() -> int:
    # The login comes from the environment so the password is never stored in the code
    db_user = os.environ.get("DB_USER")
    db_password = os.environ.get("DB_PASSWORD")
    if not db_user or db_password is None:
        logger.error("set the environment variables DB_USER and DB_PASSWORD first")
        return 1

    try:
        with MySqlQuestionRepository(DB_HOST, DB_PORT, DB_NAME, db_user, db_password) as repository:
            store_and_show(repository, sample_questions())
    except RepositoryError as exc:
        logger.error("%s", exc)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
