"""Pooled database connections: what one request leaves on a connection must not reach the next one. SQLite: a statement
still running on a connection (a result not read to the end, kept alive by an exception's traceback or anything else)
keeps the WAL snapshot of its start, and the pool's reset on return does not end it; that connection then missed every
row written since, so every n-th request (n = pool size) answered 401 for a sign-in made a moment before."""
import pytest
from sqlalchemy import text

from test_core import API
from test_groups import login

KEPT: list = []  # results kept alive past their session, as a traceback in a reference cycle keeps them


@pytest.fixture()
def sqlite_pool(client):
    from app import db
    if db.engine.dialect.name != "sqlite":
        pytest.skip("SQLite only: PostgreSQL's driver reads every row at once and the reset on return ends the transaction")
    size = db.engine.pool.size()
    conns = [db.engine.connect() for _ in range(size)]  # every connection of the pool exists
    for c in conns:
        c.close()
    yield size
    KEPT.clear()


def _leave_a_statement_running():
    from app import db
    session = db.SessionLocal()
    result = session.execute(text("SELECT id FROM app_user UNION ALL SELECT id FROM app_user"))  # two rows, one read
    result.fetchone()
    KEPT.append(result)
    session.close()
    return result


def test_a_result_not_read_to_the_end_leaves_no_old_snapshot_in_the_pool(client, sqlite_pool):
    from app import auth, db
    result = _leave_a_statement_running()
    with db.SessionLocal() as s:
        token = auth.make_session(s, auth.first_admin(s).id)
        s.commit()
    conns = [db.engine.connect() for _ in range(sqlite_pool)]  # all of them at once: the one the result ran on too
    try:
        found = [c.execute(text("SELECT COUNT(*) FROM auth_session WHERE id = :id"), {"id": auth._digest(token)}).scalar()
                 for c in conns]
    finally:
        for c in conns:
            c.close()
    assert found == [1] * sqlite_pool
    with pytest.raises(Exception, match="closed"):  # read after its session ended: an error, not old rows
        result.fetchone()


def test_a_sign_in_is_seen_on_every_request(client, people, sqlite_pool):
    login(client, "anna")
    _leave_a_statement_running()
    login(client, "bob")
    codes = [client.get(f"{API}/me").status_code for _ in range(2 * sqlite_pool)]
    assert codes == [200] * (2 * sqlite_pool)
