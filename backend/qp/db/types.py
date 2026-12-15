import json

from sqlalchemy import TypeDecorator
from sqlalchemy.dialects.mysql import LONGTEXT
from sqlalchemy.orm.attributes import NO_VALUE


class JsonText(TypeDecorator):
    impl = LONGTEXT
    cache_ok = True

    def process_bind_param(self, value, dialect):
        return None if value is None else json.dumps(value, ensure_ascii=False, allow_nan=False)

    def compare_values(self, left, right):
        # Python considers True == 1 and ignores mapping order. Both change stored JSON.
        if left is right:
            return True
        if left is NO_VALUE or right is NO_VALUE:
            return False
        return self.process_bind_param(left, None) == self.process_bind_param(right, None)

    def process_result_value(self, value, dialect):
        return None if value is None else json.loads(value)
