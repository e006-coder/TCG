"""API層テスト用の共通フィクスチャ。

POST /api/v1/analysis はハンドラ内で db.commit() を呼ぶ（recommendation_results /
opportunity_alertsへの保存）。加えてテストデータとして挿入するmarket_pricesは
追記専用でDELETEもDBトリガーで禁止されているため、素朴にcommitするとテストデータが
DBに永久に残ってしまう。

そのため、外部トランザクション + SAVEPOINT のパターンを使う。
  1. テストが自前でコネクションを取得しトランザクションを開始する。
  2. そのコネクションに束縛したSessionを `join_transaction_mode="create_savepoint"` で
     作成する。これにより、アプリケーションコード側の db.commit() はSAVEPOINTの
     解放として扱われ、外側のトランザクションはコミットされない。
  3. テスト終了時に外側のトランザクションをROLLBACKし、SAVEPOINT越しにcommitされた
     ように見えたデータも含めて全て破棄する。
  4. FastAPIの `get_db` 依存性をこの同じSessionを返すようにoverrideし、
     TestClient経由のリクエストもテストコードと同じトランザクション内で動くようにする。
"""

import pytest
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session as SQLASession

from app.core.database import engine, get_db
from app.main import app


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


@pytest.fixture
def client(db):
    def _override_get_db():
        yield db

    app.dependency_overrides[get_db] = _override_get_db
    try:
        yield TestClient(app)
    finally:
        app.dependency_overrides.pop(get_db, None)
