"""The interface for storing questions. It says what a store can do, not how."""

from abc import ABC, abstractmethod

from entity.Question import Question


class RepositoryError(Exception):
    """Questions could not be stored or read."""


class QuestionRepository(ABC):

    @abstractmethod
    def save(self, question: Question) -> int:
        """Store any type of question and return its id."""

    @abstractmethod
    def find_all(self) -> list[Question]:
        """Return all stored questions, each as its own type."""
