import json

from sqlalchemy import TypeDecorator
from sqlalchemy.dialects.mysql import LONGTEXT


class JsonText(TypeDecorator):
    impl = LONGTEXT
    cache_ok = True

    def process_bind_param(self, value, dialect):
        return None if value is None else json.dumps(value, ensure_ascii=False, allow_nan=False)

    def process_result_value(self, value, dialect):
        return None if value is None else json.loads(value)
