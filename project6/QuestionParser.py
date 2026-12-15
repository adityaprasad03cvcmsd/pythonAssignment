"""
Splits the text of a question PDF into questions using regular expressions.

Expected layout:

    Chemistry                                  <- subject: first line
    Chapter 1: Basic concepts of chemistry     <- chapter heading
    1. What is the SI unit of mass?            <- question (may wrap onto more lines)
    A) Gram (g)
    B) Kilogram (kg)
    C) Pound (lB)
    D) Ounce (oz)
    Answer: B) Kilogram (kg)
"""

import logging
import re

from entity.QuestionBank import QuestionBank

logger = logging.getLogger(__name__)


# "Chapter 1: Basic concepts of chemistry" -> group "name" = "Basic concepts of chemistry"
CHAPTER_PATTERN = re.compile(
    r"^[ \t]*Chapter[ \t]+\d+[ \t]*:[ \t]*(?P<name>.+?)[ \t\r]*$",
    re.MULTILINE | re.IGNORECASE,
)

# One whole question block, from "1. ..." down to "Answer: B)".
#   re.VERBOSE  lets the pattern be split over lines with comments (spaces are ignored)
#   re.DOTALL   lets "." match line breaks too, so a question can wrap onto several lines
#   .+? / .*?   lazy: stop at the first place the rest of the pattern matches
QUESTION_PATTERN = re.compile(
    r"""
    ^[ \t]*(?P<number>\d+)\.[ \t]*(?P<text>.+?)\s*\n   # 1. What is the SI unit of mass?
    [ \t]*A\)[ \t]*(?P<a>.*?)\s*\n                     # A) Gram (g)
    [ \t]*B\)[ \t]*(?P<b>.*?)\s*\n                     # B) Kilogram (kg)
    [ \t]*C\)[ \t]*(?P<c>.*?)\s*\n                     # C) Pound (lB)
    [ \t]*D\)[ \t]*(?P<d>.*?)\s*\n                     # D) Ounce (oz)
    [ \t]*Answer[ \t]*:[ \t]*(?P<answer>[A-D])\)       # Answer: B)
    """,
    re.MULTILINE | re.DOTALL | re.VERBOSE | re.IGNORECASE,
)


def _clean(text: str) -> str:
    """Join wrapped lines and squeeze repeated spaces: 'is found \\nin stars' -> 'is found in stars'."""
    return re.sub(r"\s+", " ", text).strip()


def find_subject(text: str) -> str:
    """The subject is the first non-empty line before the first chapter heading."""
    first_chapter = CHAPTER_PATTERN.search(text)
    header = text[: first_chapter.start()] if first_chapter else text
    match = re.search(r"\S.*", header)
    return _clean(match.group()) if match else "Unknown"


def parse_questions(text: str) -> list[QuestionBank]:
    subject = find_subject(text)
    chapters = list(CHAPTER_PATTERN.finditer(text))
    if not chapters:
        logger.warning("no 'Chapter N: name' headings found in the text")
        return []

    questions: list[QuestionBank] = []
    for i, chapter in enumerate(chapters):
        # This chapter's text runs from its heading to the next heading (or the end).
        start = chapter.end()
        end = chapters[i + 1].start() if i + 1 < len(chapters) else len(text)
        chapter_name = _clean(chapter.group("name"))

        found = 0
        for m in QUESTION_PATTERN.finditer(text, start, end):
            try:
                question = QuestionBank(
                    subject_name=subject,
                    chapter_name=chapter_name,
                    question_number=int(m.group("number")),
                    question=_clean(m.group("text")),
                    option_a=_clean(m.group("a")),
                    option_b=_clean(m.group("b")),
                    option_c=_clean(m.group("c")),
                    option_d=_clean(m.group("d")),
                    answer=m.group("answer"),
                )
            except ValueError as exc:      # the entity rejected a value, e.g. an empty option
                logger.error("skipping question %s of '%s': %s",
                             m.group("number"), chapter_name, exc.args[0])
                continue
            questions.append(question)
            found += 1
        logger.info("chapter '%s': %s questions", chapter_name, found)

    logger.info("subject '%s': %s questions in %s chapters", subject, len(questions), len(chapters))
    return questions
