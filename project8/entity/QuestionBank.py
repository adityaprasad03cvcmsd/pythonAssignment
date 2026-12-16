from datetime import datetime

from attrs import define, field
from attrs.validators import and_, ge, in_, instance_of, min_len, optional


def _text():
    """A required, non-empty string field."""
    return field(validator=and_(instance_of(str), min_len(1)))


def _to_upper(value):
    return value.strip().upper() if isinstance(value, str) else value


# @define is the equivalent of Lombok's @Data: it generates __init__, __repr__ and __eq__.
# Converters and validators run in the constructor and on every assignment, like a setter.
# kw_only=True means fields are passed by name, similar to @Builder.
@define(kw_only=True)
class QuestionBank:
    id: int | None = field(default=None, validator=optional(instance_of(int)))  # set by the database
    subject_name: str = _text()
    chapter_name: str = _text()
    question_number: int = field(validator=and_(instance_of(int), ge(1)))
    question: str = _text()
    option_a: str = _text()
    option_b: str = _text()
    option_c: str = _text()
    option_d: str = _text()
    answer: str = field(converter=_to_upper)
    created_at: datetime = field(factory=datetime.now)  # factory: runs for each new object
