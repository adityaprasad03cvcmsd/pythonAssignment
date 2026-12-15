"""
Stores questions in a MySQL database.

Error handling:
  - database not available  -> DatabaseNotAvailableError (server down, wrong login, ...).
                              If only the database itself is missing, it is created when
                              create_if_missing=True.
  - table not available     -> created if create_if_missing=True, otherwise TableNotAvailableError
                              (also raised if the table exists but is missing columns)
  - any other DB error      -> DatabaseOperationError; a failed batch is rolled back so the
                              database is never left half-written
"""

import logging

import mysql.connector
from mysql.connector import errorcode

from entity.QuestionBank import QuestionBank

logger = logging.getLogger(__name__)

TABLE_NAME = "question_bank"

# The column names match the fields of the QuestionBank entity.
CREATE_TABLE_SQL = f"""
CREATE TABLE {TABLE_NAME} (
    id              INT AUTO_INCREMENT PRIMARY KEY,
    subject_name    VARCHAR(100) NOT NULL,
    chapter_name    VARCHAR(255) NOT NULL,
    question_number INT          NOT NULL,
    question        TEXT         NOT NULL,
    option_a        TEXT         NOT NULL,
    option_b        TEXT         NOT NULL,
    option_c        TEXT         NOT NULL,
    option_d        TEXT         NOT NULL,
    answer          VARCHAR(255) NOT NULL,
    created_at      DATETIME     NOT NULL,
    UNIQUE KEY uq_question (subject_name, chapter_name, question_number)
) CHARACTER SET utf8mb4
"""

REQUIRED_COLUMNS = {
    "id", "subject_name", "chapter_name", "question_number", "question",
    "option_a", "option_b", "option_c", "option_d", "answer", "created_at",
}

# %s are placeholders: the driver fills them in safely, which prevents SQL injection.
FIND_SQL = f"""
SELECT id FROM {TABLE_NAME}
WHERE subject_name = %s AND chapter_name = %s AND question_number = %s
LIMIT 1
"""

INSERT_SQL = f"""
INSERT INTO {TABLE_NAME}
    (question, option_a, option_b, option_c, option_d, answer,
     subject_name, chapter_name, question_number, created_at)
VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
"""

UPDATE_SQL = f"""
UPDATE {TABLE_NAME}
SET question = %s, option_a = %s, option_b = %s, option_c = %s, option_d = %s, answer = %s
WHERE id = %s
"""

SELECT_BY_CHAPTER_SQL = f"""
SELECT id, subject_name, chapter_name, question_number, question,
       option_a, option_b, option_c, option_d, answer, created_at
FROM {TABLE_NAME}
WHERE chapter_name = %s
ORDER BY subject_name, question_number
"""


class DatabaseNotAvailableError(Exception):
    """The MySQL server or the database cannot be reached."""


class TableNotAvailableError(Exception):
    """The table is missing or does not have the expected columns."""


class DatabaseOperationError(Exception):
    """A query or insert failed."""


class DatabaseService:
    def __init__(self, host: str, port: int, database: str, user: str, password: str,
                 create_if_missing: bool = True):
        self.host = host
        self.port = port
        self.database = database
        self.user = user
        self.password = password
        self.create_if_missing = create_if_missing
        self.connection = None

    # ---- connection -------------------------------------------------------

    def _open(self, **extra):
        return mysql.connector.connect(
            host=self.host, port=self.port, user=self.user, password=self.password,
            connection_timeout=5, **extra,
        )

    def connect(self) -> None:
        """Open the connection. Error case 1: the database is not available."""
        logger.info("connecting to mysql %s:%s/%s", self.host, self.port, self.database)
        try:
            try:
                self.connection = self._open(database=self.database)
            except mysql.connector.Error as exc:
                if exc.errno != errorcode.ER_BAD_DB_ERROR or not self.create_if_missing:
                    raise
                logger.warning("database '%s' not found, creating it", self.database)
                self.connection = self._open()
                with self.connection.cursor() as cursor:
                    cursor.execute(f"CREATE DATABASE `{self.database}` CHARACTER SET utf8mb4")
                    cursor.execute(f"USE `{self.database}`")
        except mysql.connector.Error as exc:
            self.close()
            raise DatabaseNotAvailableError(
                f"Cannot connect to {self.host}:{self.port}/{self.database}: {exc}"
            ) from exc
        logger.info("connected to database")

    def close(self) -> None:
        if self.connection is not None:
            self.connection.close()
            self.connection = None
            logger.info("database connection closed")

    # Lets the service be used as "with DatabaseService(...) as db:", which always closes it.
    def __enter__(self) -> "DatabaseService":
        self.connect()
        return self

    def __exit__(self, exc_type, exc, tb) -> None:
        self.close()

    def _require_connection(self):
        if self.connection is None:
            raise DatabaseNotAvailableError("Not connected to the database, call connect() first")
        return self.connection

    # ---- table ------------------------------------------------------------

    def ensure_table(self) -> None:
        """Error case 2: the table is not available."""
        conn = self._require_connection()
        try:
            with conn.cursor() as cursor:
                cursor.execute(
                    "SELECT column_name FROM information_schema.columns "
                    "WHERE table_schema = %s AND table_name = %s",
                    (self.database, TABLE_NAME),
                )
                columns = {row[0].lower() for row in cursor.fetchall()}

                if not columns:
                    if not self.create_if_missing:
                        raise TableNotAvailableError(f"Table '{TABLE_NAME}' does not exist")
                    logger.warning("table '%s' not found, creating it", TABLE_NAME)
                    cursor.execute(CREATE_TABLE_SQL)
                    return
        except mysql.connector.Error as exc:
            raise DatabaseOperationError(f"Could not prepare table '{TABLE_NAME}': {exc}") from exc

        missing = REQUIRED_COLUMNS - columns
        if missing:
            raise TableNotAvailableError(
                f"Table '{TABLE_NAME}' is missing columns: {', '.join(sorted(missing))}"
            )
        logger.info("table '%s' is ready", TABLE_NAME)

    # ---- data -------------------------------------------------------------

    def save_questions(self, questions: list[QuestionBank]) -> int:
        """
        Error case 3: errors in DB operations.
        Questions already stored (same subject, chapter and number) are updated, so running
        the program twice does not create duplicates. Everything is one transaction: if the
        database fails part way, nothing is stored. A single question the table rejects is
        skipped and logged, and the rest are still saved.
        """
        conn = self._require_connection()
        saved = 0
        try:
            conn.rollback()                                  # start from a clean transaction
            with conn.cursor() as cursor:
                for q in questions:
                    try:
                        self._save_one(cursor, q)
                        saved += 1
                    except (mysql.connector.IntegrityError, mysql.connector.DataError) as exc:
                        logger.error("skipping question %s of '%s': %s",
                                     q.question_number, q.chapter_name, exc)
            conn.commit()
        except mysql.connector.Error as exc:                 # the database itself failed
            try:
                conn.rollback()
            except mysql.connector.Error:
                pass                                         # connection lost: MySQL rolls back itself
            raise DatabaseOperationError(f"Could not save questions, nothing was stored: {exc}") from exc

        logger.info("saved %s of %s questions", saved, len(questions))
        return saved

    @staticmethod
    def _save_one(cursor, q: QuestionBank) -> None:
        key = (q.subject_name, q.chapter_name, q.question_number)
        values = (q.question, q.option_a, q.option_b, q.option_c, q.option_d, q.answer)

        cursor.execute(FIND_SQL, key)
        row = cursor.fetchone()
        if row:
            cursor.execute(UPDATE_SQL, (*values, row[0]))
        else:
            cursor.execute(INSERT_SQL, (*values, *key, q.created_at))

    def count_by_chapter(self) -> list[tuple[str, str, int]]:
        conn = self._require_connection()
        try:
            with conn.cursor() as cursor:
                cursor.execute(
                    f"SELECT subject_name, chapter_name, count(*) FROM {TABLE_NAME} "
                    f"GROUP BY subject_name, chapter_name ORDER BY subject_name, chapter_name"
                )
                return cursor.fetchall()
        except mysql.connector.Error as exc:
            raise DatabaseOperationError(f"Could not read questions: {exc}") from exc

    def get_by_chapter(self, chapter_name: str) -> list[QuestionBank]:
        """Return the chapter's questions in order; an empty list if there are none."""
        conn = self._require_connection()
        try:
            # dictionary=True returns each row as {"column": value} instead of a tuple
            with conn.cursor(dictionary=True) as cursor:
                cursor.execute(SELECT_BY_CHAPTER_SQL, (chapter_name,))
                rows = cursor.fetchall()
        except mysql.connector.Error as exc:
            raise DatabaseOperationError(f"Could not read questions: {exc}") from exc

        questions = []
        for row in rows:
            try:
                questions.append(QuestionBank(**row))        # column names match the entity fields
            except ValueError as exc:                        # the entity rejected a stored value
                logger.error("skipping row with id %s: %s", row["id"], exc.args[0])
        return questions
