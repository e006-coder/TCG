"""Job Layerテスト用の共通フィクスチャ。

各Jobの run() はDBトランザクションを内部でcommit/rollbackする。market_sync_jobが
書き込む market_prices は追記専用でDELETEもDBトリガーで禁止されているため、
素朴にcommitさせるとテストデータがDBに永久に残ってしまう。

そのため、外部トランザクション + SAVEPOINT のパターンを使う（tests/api/conftest.py
と同じ方式）。テストが外側のトランザクションを保持し、run()内のcommit()は
SAVEPOINTの解放として扱われる。テスト終了時に外側のトランザクションをROLLBACKすれば、
run()が「成功した」ケースも含めて全てのデータがDBから消える。
"""

import pytest
from sqlalchemy.orm import Session as SQLASession

from app.core.database import engine


@pytest.fixture
def db():
    connection = engine.connect()
    trans = connection.begin()
    session = SQLASession(bind=connection, join_transaction_mode="create_savepoint")
    try:
        yield session
    finally:
        session.close()
        trans.rollback()
        connection.close()
