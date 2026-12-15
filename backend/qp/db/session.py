from sqlalchemy.engine import make_url
from sqlalchemy.ext.asyncio import create_async_engine


def make_engine(database_url):
    url = make_url(database_url)
    connect_args = {}
    if url.host in {"127.0.0.1", "localhost", "::1", "mysql"} and not url.query:
        connect_args["allow_public_key_retrieval"] = True
    return create_async_engine(url, pool_pre_ping=True, connect_args=connect_args)
