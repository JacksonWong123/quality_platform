from datetime import UTC, datetime

from sqlalchemy.orm import DeclarativeBase


class Base(DeclarativeBase):
    pass


def utc_now():
    return datetime.now(UTC).replace(tzinfo=None)
