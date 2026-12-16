"""Stores questions of every type in one MySQL table."""

import json
import logging

import mysql.connector

from entity.Question import MultipleChoiceQuestion, Question, SubjectiveQuestion, TrueFalseQuestion
from repository.QuestionRepository import QuestionRepository, RepositoryError

logger = logging.getLogger(__name__)

# The name saved in the question_type column for each class.
# To support a new type, write its class and add it here.
QUESTION_TYPES: dict[str, type[Question]] = {
    "SUBJECTIVE": SubjectiveQuestion,
    "TRUE_FALSE": TrueFalseQuestion,
    "MULTIPLE_CHOICE": MultipleChoiceQuestion,
}
TYPE_NAMES = {question_class: name for name, question_class in QUESTION_TYPES.items()}

CREATE_TABLE_SQL = """
CREATE TABLE IF NOT EXISTS questions (
    id            INT AUTO_INCREMENT PRIMARY KEY,
    question_type VARCHAR(30) NOT NULL,
    question_text TEXT        NOT NULL,
    options       JSON        NOT NULL,
    answer        TEXT        NOT NULL
) CHARACTER SET utf8mb4
"""


class MySqlQuestionRepository(QuestionRepository):
    def __init__(self, host: str, port: int, database: str, user: str, password: str):
        self._settings = dict(host=host, port=port, database=database, user=user,
                              password=password, connection_timeout=5)
        self._connection = None

    # Used as "with MySqlQuestionRepository(...) as repository:", which always closes the connection
    def __enter__(self) -> "MySqlQuestionRepository":
        try:
            self._connection = mysql.connector.connect(**self._settings)
            with self._connection.cursor() as cursor:
                cursor.execute(CREATE_TABLE_SQL)
        except mysql.connector.Error as exc:
            self._close()
            raise RepositoryError(f"database not available: {exc}") from exc
        logger.info("connected to database")
        return self

    def __exit__(self, exc_type, exc, tb) -> None:
        self._close()

    def _close(self) -> None:
        if self._connection is not None:
            self._connection.close()
            self._connection = None

    def _require_connection(self):
        if self._connection is None:
            raise RepositoryError("not connected, use 'with MySqlQuestionRepository(...) as repository:'")
        return self._connection

    def save(self, question: Question) -> int:
        """Store a question. If the same question is already stored, it is updated."""
        conn = self._require_connection()
        type_name = TYPE_NAMES.get(type(question))
        if type_name is None:
            raise RepositoryError(f"unknown question type: {type(question).__name__}")

        # Works for every type: each class supplies its own options and answer_text
        options = json.dumps(question.options, ensure_ascii=False)
        try:
            with conn.cursor() as cursor:
                cursor.execute(
                    "SELECT id FROM questions WHERE question_type = %s AND question_text = %s LIMIT 1",
                    (type_name, question.text),
                )
                row = cursor.fetchone()
                if row:
                    question_id = row[0]
                    cursor.execute("UPDATE questions SET options = %s, answer = %s WHERE id = %s",
                                   (options, question.answer_text, question_id))
                else:
                    cursor.execute(
                        "INSERT INTO questions (question_type, question_text, options, answer) "
                        "VALUES (%s, %s, %s, %s)",
                        (type_name, question.text, options, question.answer_text),
                    )
                    question_id = cursor.lastrowid
            conn.commit()
        except mysql.connector.Error as exc:
            try:
                conn.rollback()
            except mysql.connector.Error:
                pass        # connection lost: MySQL undoes the change itself
            raise RepositoryError(f"could not store question '{question.text}': {exc}") from exc

        question.id = question_id
        logger.info("%s %s question with id %s", "updated" if row else "stored", type_name, question_id)
        return question_id

    def find_all(self) -> list[Question]:
        conn = self._require_connection()
        try:
            with conn.cursor() as cursor:
                cursor.execute("SELECT id, question_type, question_text, options, answer "
                               "FROM questions ORDER BY id")
                rows = cursor.fetchall()
        except mysql.connector.Error as exc:
            raise RepositoryError(f"could not read questions: {exc}") from exc

        questions = []
        for question_id, type_name, text, options, answer in rows:
            try:
                question_class = QUESTION_TYPES[type_name]
                questions.append(question_class.restore(question_id, text, json.loads(options), answer))
            except (KeyError, ValueError, TypeError) as exc:
                logger.error("skipping stored question %s: %r", question_id, exc)
        return questions
