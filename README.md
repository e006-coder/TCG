# TIP (Trading Card Intelligence Platform)

トレーディングカードの市場データを収集・蓄積し、利益・回転率・市場性・リスクを分析して仕入れ判断を支援するシステム。

## プロジェクト基本思想

1. AIに計算をさせない
2. 計算・判定はプログラムロジックで実行する
3. AIは説明・要約・補助のみ担当する
4. 全ての判断結果は後から再現可能にする
5. 一度取得したカード情報・価格情報は必ず保存する
6. 将来的に複数マーケット追加できる設計にする

## 技術スタック

| 分類 | 技術 |
|---|---|
| Backend | Python + FastAPI |
| Database | PostgreSQL 16 |
| ORM | SQLAlchemy 2.0 |
| Migration | Alembic |
| Cache | Redis（現時点では接続設定のみ準備、未使用） |
| Frontend | Next.js + TypeScript（未着手。今回はDB/API基盤優先） |

## ディレクトリ構成

```
トレカ事業/
├── backend/
│   ├── app/
│   │   ├── main.py            # FastAPIエントリポイント
│   │   ├── core/
│   │   │   ├── config.py      # 環境変数(.env)読み込み
│   │   │   ├── database.py    # SQLAlchemy engine / session
│   │   │   ├── security.py    # JWT発行/検証・パスワードハッシュ
│   │   │   └── redis.py       # Redisクライアント（準備のみ）
│   │   ├── api/                # API Layer（薄いコントローラ、判断・計算ロジックなし）
│   │   │   ├── dependencies.py
│   │   │   ├── repository.py
│   │   │   ├── routers/        # auth / analysis / recommendations / opportunities
│   │   │   └── schemas/
│   │   ├── models/            # SQLAlchemyモデル（32テーブル）
│   │   ├── schemas/           # Pydanticスキーマ
│   │   ├── services/
│   │   │   ├── analysis/      # Application Layer: 9 Engineを統合するOrchestrator
│   │   │   ├── market/        # ② Market Engine
│   │   │   ├── pricing/       # ③ Price Engine
│   │   │   ├── rules/         # ④ Rule Engine
│   │   │   ├── decision/      # ⑤ Decision Engine（Business Layer内で他Engineを呼べる唯一のEngine）
│   │   │   ├── confidence/    # ⑥ Confidence Engine
│   │   │   ├── explain/       # ⑦ Explain Engine（唯一AI利用可、文章生成のみ）
│   │   │   ├── recommendation/ # ⑧ Recommendation Engine
│   │   │   ├── opportunity/   # ⑨ Opportunity Engine
│   │   │   └── card_identity_engine.py  # ① Card Identity Engine
│   │   ├── jobs/               # Job Layer: 定期処理用CLIジョブ（Engine変更・判定ロジック追加なし）
│   │   │   ├── market_sync_job.py
│   │   │   ├── opportunity_scan_job.py
│   │   │   ├── recommendation_refresh_job.py
│   │   │   └── exceptions.py
│   │   └── static/login.html  # 簡易ログイン画面（暫定UI）
│   ├── alembic/
│   │   ├── env.py
│   │   └── versions/
│   ├── tests/                 # pytest（Engineごとの単体テスト、tests/jobsにJob Layerテスト）
│   ├── seed/
│   │   └── seed_data.py       # 初期マスターデータ投入
│   ├── requirements.txt
│   ├── requirements-dev.txt   # pytest等、開発時のみ必要な依存関係
│   ├── pytest.ini
│   ├── alembic.ini
│   └── .env.example
├── docker-compose.yml          # PostgreSQL + Redis
└── README.md
```

## テーブル一覧

| テーブル | 役割 |
|---|---|
| organizations | テナント境界。全ての業務データはorganization_idに紐付く（現時点では1組織のみ運用） |
| users | ローカルログイン前提のユーザー（将来OAuth拡張可能な設計） |
| watchlists | ユーザーごとのウォッチ登録 |
| favorites | ユーザーごとのお気に入り登録 |
| search_logs | Card Identity Engineへの検索クエリと解決結果の履歴 |
| settings | ユーザー単位のキー・バリュー設定（項目未確定のため汎用JSONB） |
| purchases | 仕入れヘッダー（仕入先・仕入日・合計金額） |
| purchase_items | 仕入れ明細（カード・グレード・状態・数量・単価ごとに1行） |
| inventory_lots | 在庫ロット。同一カードでもgrade/condition/仕入価格が異なれば別ロット。**想定利益(estimated_profit/estimated_roi)のみ保持し、確定利益は持たない**。ステータスはinventory_statuses経由 |
| inventory_statuses | 在庫ステータスのマスター（IN_STOCK/LISTED/RESERVED/SOLD/DAMAGED/LOST） |
| sales | 販売実績。**利益(net_profit)はここで確定する** |
| price_snapshots | AI判定時点の市場価格の完全保存（judge_historiesから参照、将来のAI学習・判定再現・監査用） |
| game_titles | カードゲーム管理（Pokemon / One Piece / 遊戯王 / Dragon Ball / Duel Masters / Disney） |
| series | シリーズ管理 |
| cards | カードマスター（価格情報は持たない） |
| card_update_pendings | CardMaster自動更新の保留テーブル（シリーズ/カード番号不一致・名前類似度90%未満の候補） |
| card_external_mappings | 外部サービス上のカードIDとのマッピング（1カード:複数サービス） |
| card_aliases | 検索補助用の別名 |
| card_images | カード画像メタデータ（画像本体はS3互換ストレージに保存、DBにはURL/メタデータのみ） |
| marketplaces | マーケットプレイス管理（SNKRDUNK, BIGWEB） |
| market_prices | 価格履歴（追記専用。UPDATE/DELETEはDBトリガーで禁止。source_priorityで取得元優先順位を保持） |
| judge_histories | AI判定履歴（計算結果はプログラムロジックで算出、organization_id/user_id紐付け済み） |
| judge_snapshots | 判定時点の市場データ・ルール・手数料設定の完全再現用スナップショット |
| rules | Rule Engineの絶対条件マスター（rule_name/condition_type/threshold/is_enabled/priority）。DB駆動でコード変更なしに調整可能 |
| decision_weights | Decision Engineの配点マスター（metric_name/max_points/is_enabled）。100点満点の内訳をDB駆動で管理 |
| confidence_weights | Confidence Engineの配点マスター（metric_name/max_points/is_enabled）。100点満点の内訳をDB駆動で管理 |
| explain_logs | Explain Engineが生成した説明文の保存（judge_histories.judge_idへの任意参照、監査・再現性のため） |
| recommendation_weights | Recommendation Engineの配点マスター（metric_name/max_points/is_enabled）。100点満点の内訳をDB駆動で管理 |
| opportunity_rules | Opportunity Engineの検知閾値マスター（opportunity_type/threshold/is_enabled）。DB駆動でコード変更なしに調整可能 |
| recommendation_results | API層（POST /api/v1/analysis）またはJob Layer（recommendation_refresh_job）が保存するRecommendation Engine結果。GET /api/v1/recommendationsが参照。`analysis_id`はJob Layerによる単発実行に紐付かない保存のためnullable |
| opportunity_alerts | API層（POST /api/v1/analysis）またはJob Layer（opportunity_scan_job）が保存するOpportunity Engine検知結果。GET /api/v1/opportunitiesが参照。`analysis_id`はJob Layerによる単発実行に紐付かない保存のためnullable |
| job_runs | Job Layer（app/jobs/）の実行履歴。各Jobの`run()`が開始時・終了時にRepository経由で書き込む監査ログ（job_name/started_at/finished_at/status/processed_count/success_count/failure_count/error_message） |
| analysis_runs | Card分析結果を監査可能な形で保存する履歴（card_id/executed_at/decision/score/confidence_score）。recommendation_results・opportunity_alertsはここへanalysis_idで紐付く |

### 設計上の変更点（仕様書からの調整）

- `cards.card_number` は仕様書ではテーブル全体のUNIQUEでしたが、ゲーム・シリーズをまたいで同一表記の番号が重複しうるため、`(series_id, card_number)` の複合UNIQUE制約に変更しています。
- `cards.external_id` は外部サービス識別用の単一カラムです。複数の外部サービス（SNKRDUNK, BIGWEB等）とのIDマッピングは `card_external_mappings`（`card_id` × `provider` × `external_card_id`、1カードに対して複数サービスを紐付け可能）で管理します。同じ`(provider, external_card_id)`の組み合わせを複数カードにマッピングできないようUNIQUE制約を設けています。
- `card_images` は画像データそのものをDBに保存しません。画像本体はS3互換ストレージ（例: AWS S3, Cloudflare R2, MinIO）に保存し、DBには参照情報のみを持ちます。

  | カラム | 役割 |
  |---|---|
  | `provider` | 取得元（SNKRDUNK / BIGWEB 等） |
  | `image_url` | 元画像の参照URL |
  | `storage_key` | S3互換ストレージ上のオブジェクトキー（UNIQUE） |
  | `thumbnail_url` | サムネイル画像のURL |
  | `width` / `height` | 画像サイズ（px） |
  | `mime_type` | 画像のMIMEタイプ |
  | `file_size` | ファイルサイズ（バイト） |
  | `sha256_hash` | 画像本体のSHA-256ハッシュ（UNIQUE、重複アップロード防止用） |

  画像を差し替える場合は新しい`storage_key`で新規オブジェクトをアップロードし、本レコードの`storage_key`/`image_url`等を更新する想定です（履歴を残したい場合は新規`card_images`行を追加する運用も可能）。

- `market_prices` は追記専用（append-only）の履歴テーブルです。新しい価格取得時は必ずINSERTのみを行い、既存行のUPDATE/DELETEは一切行いません。アプリ側の実装ミスでも事故が起きないよう、DBトリガー（`trg_market_prices_no_update` / `trg_market_prices_no_delete`、[0003_market_prices_append_only.py](backend/alembic/versions/0003_market_prices_append_only.py)）でUPDATE/DELETEそのものをDBレベルで拒否しています。将来的なチャート生成・AI分析のため全履歴を保持する設計です。

- `cards`（CardMaster）は自動更新を基本とします。外部ソースから取得したカード情報は [`app/services/card_master_sync.py`](backend/app/services/card_master_sync.py) の `sync_card()` で判定し、既存カードに対して次の3条件を**全て**満たす場合のみ自動UPDATEします。

  1. `series_id` が一致する
  2. `card_number` が一致する
  3. カード名の類似度（`difflib.SequenceMatcher`によるプログラムロジック計算、AI判定は不使用）が90%以上

  いずれか1つでも満たさない場合はUPDATEせず、候補データと判定理由（`SERIES_MISMATCH` / `CARD_NUMBER_MISMATCH` / `NAME_SIMILARITY_LOW`）・類似度スコア・元データ（`raw_payload`）を `card_update_pendings` に保存します。判定根拠を保存することで、後から同じ判断を再現・検証できます。

## 仕入れ〜在庫〜販売フロー

トレーディングカードは同一カードでも状態（grade/condition）・仕入価格・販売価格が個体ごとに異なるため、単純な数量管理ではなく `Purchase → InventoryLot → Sale` のロット単位で管理します。

```
Purchase（仕入れヘッダー）
  └─ PurchaseItem（仕入れ明細: card_id × grade × condition × 数量 × 単価）
       └─ InventoryLot（在庫ロット: 想定利益(estimated_profit/estimated_roi)のみ保持）
            └─ Sale（販売: net_profitで利益を確定）
```

**重要**: 利益は `InventoryLot` では確定しません。`InventoryLot.estimated_profit` / `estimated_roi` はあくまで市場価格に基づく想定値（`current_price`が更新されるたびに変わりうる）で、実際に売れた時点で `Sale.net_profit` として初めて利益が確定します。両者を混同しないよう、モデル・カラム名でも明確に分離しています。

- **`InventoryLot.status`はマスター参照**：自由文字列ではなく`inventory_statuses`テーブルへの`status_id`(FK)で管理します。初期値は`IN_STOCK`/`LISTED`/`RESERVED`/`SOLD`/`DAMAGED`/`LOST`（[seed_data.py](backend/seed/seed_data.py)で投入）。状態を増やす場合はコード変更不要でマスターに行を追加するだけで対応できます。
- **`PurchaseItem`の鑑定品・トレーサビリティ項目**：`serial_number`（シリアルナンバー）/ `psa_cert_no`（PSA鑑定番号）/ `barcode` は検索用にインデックスを張っています。`purchase_source`（仕入チャネル区分）は既存の`source`（取得元マーケットプレイス名）とは別軸の項目として追加しています。`seller_name` / `seller_id`（出品者情報）/ `purchase_method`（仕入方法）/ `invoice_no` / `receipt_url`（証憑）は会計・監査・複数スタッフ運用を見据えた項目です。
- **テナントスコープ**：`purchases`は`organization_id`と`user_id`（仕入れ担当者）の両方を持ちます。`purchase_items` / `inventory_lots` / `sales` / `price_snapshots`は`organization_id`を直接持ちますが、`user_id`は持たせていません（担当者は`purchases.user_id`から辿る想定）。

`price_snapshots` は `judge_histories` に紐づき、AI判定を行った瞬間の市場価格（マーケットプレイスごとの成約価格・出品価格・出品件数・Market Score・Confidence）を完全に保存します。将来のAI学習・判定の再現・監査のために、判定後に市場価格が変動しても当時のスナップショットを参照できるようにしています。

## 認証基盤（organizations / users）

将来の複数店舗・複数法人・SaaS化を見据え、`organizations → users → 各業務テーブル` の階層で設計しています。現時点では1組織のみ運用しますが、業務データ（`watchlists` / `favorites` / `search_logs` / `judge_histories` / `settings` / `purchases`）は `organization_id` を持ちます（カードマスター自体は共有参照データのため対象外）。`purchase_items` / `inventory_lots` / `sales` / `price_snapshots` は `organization_id` を直接持たず、`purchases`・`inventory_lots`経由で辿る設計にしています（後述の確認事項を参照）。

- **認証方式**: JWT（[`app/core/security.py`](backend/app/core/security.py)）。パスワードは`bcrypt`でハッシュ化。
- **エンドポイント**: `POST /api/v1/auth/register`, `POST /api/v1/auth/login`, `GET /api/v1/auth/me`（[`app/api/routers/auth.py`](backend/app/api/routers/auth.py)）
- **簡易ログイン画面**: `http://localhost:8000/static/login.html`。Next.js未着手のための暫定UIです。
- **OAuth拡張**: `users.hashed_password`はnullable（将来OAuth専用アカウントを許容するため）。Google/Apple連携は将来`user_oauth_identities`のような別テーブルを追加する想定で、`users`本体は変更不要です。
- **権限（roles）**: 現時点では未実装。`users`に単一の`role`カラムを持たせていないため、将来`roles`/`user_roles`（多対多）を素直に追加できます。
- **1組織前提の挙動**: `/auth/register`は既存の（唯一の）organizationへ自動的に割り当てます（[`auth_service.py`](backend/app/services/auth_service.py)の`_get_or_create_default_organization`）。複数組織対応時はこの挙動を置き換える必要があります。

## Card Identity Engine

入力文字列を `card_id` へ変換する唯一の窓口です。**画面・API・AIはすべてこのエンジンを経由して card_id を取得し、以降は card_id のみで処理します**（生の文字列を後段の判定ロジックに持ち回さない）。

- [`app/services/card_identity_engine.py`](backend/app/services/card_identity_engine.py) の `resolve(db, query)` が中核。以下7項目（4テーブル）から照合します。

  | 検索項目 | 対象カラム |
  |---|---|
  | CardMaster（カード名） | `cards.name` |
  | 型番 | `cards.card_number` |
  | Series（シリーズ） | `series.name`（`cards.series_id`経由） |
  | CardAlias（略称 / 英語名 / ひらがな / カタカナ / OCR候補） | `card_aliases.alias_text`（`alias_type`で区別: `abbreviation` / `en` / `hiragana` / `katakana` / `ocr`） |

- 判定結果は3状態のいずれか。
  - `RESOLVED` … 最上位候補が90点以上、かつ次点候補と5点以上の差がある場合のみ `card_id` を一意に確定
  - `AMBIGUOUS` … 候補はあるが一意に確定できない場合。上位候補一覧（`card_id` / スコア / 一致元）を返し、最終判断は呼び出し側（画面での選択等）に委ねる
  - `NOT_FOUND` … 候補が1件もない場合
- 判定はpg_trgmとFull Text Searchによる決定的なスコア計算のみで行い、AIによる判定は行わない。
- [`app/services/card_search.py`](backend/app/services/card_search.py) の `search_cards()`（UI一覧表示用）や [`app/services/card_master_sync.py`](backend/app/services/card_master_sync.py) の `sync_card()`（`candidate_card_id`引数）は、いずれもこのエンジンで解決した `card_id` を使う前提です。

検索方式は2つを組み合わせています。

- **pg_trgm**（`CREATE EXTENSION pg_trgm`）: 3文字グラムによるあいまい/部分一致。スペースを含まない日本語（ひらがな・カタカナ・カード名）の部分一致検索に有効。
- **Full Text Search**（`tsvector` + `websearch_to_tsquery`）: 単語単位の一致。英語名など単語区切りのあるテキストに有効。

各対象カラムに `GIN Index`（pg_trgm用・tsvector用）を張っており、`EXPLAIN`で実際に`Bitmap Index Scan`が使われることを確認済みです。`tsvector`列（`search_vector`）は`GENERATED ALWAYS AS ... STORED`で自動生成されるため、アプリ側で同期する必要はありません。

## Business Layer Engines

Business Layerは責務ごとに9つのEngineへ分離する設計です（詳細はプロジェクト内で共有した設計Artifact参照）。現時点の実装状況は以下の通りです。9 Engineを統合する[Application Layer](#application-layeranalysis)も実装済みです。

| Engine | 状態 |
|---|---|
| ① Card Identity Engine | 実装済み（[`app/services/card_identity_engine.py`](backend/app/services/card_identity_engine.py)） |
| ② Market Engine | 実装済み（[`app/services/market/`](backend/app/services/market)） |
| ③ Price Engine | 実装済み（[`app/services/pricing/`](backend/app/services/pricing)） |
| ④ Rule Engine | 実装済み（[`app/services/rules/`](backend/app/services/rules)） |
| ⑤ Decision Engine | 実装済み（[`app/services/decision/`](backend/app/services/decision)） |
| ⑥ Confidence Engine | 実装済み（[`app/services/confidence/`](backend/app/services/confidence)） |
| ⑦ Explain Engine | 実装済み（[`app/services/explain/`](backend/app/services/explain)、唯一AI利用可） |
| ⑧ Recommendation Engine | 実装済み（[`app/services/recommendation/`](backend/app/services/recommendation)） |
| ⑨ Opportunity Engine | 実装済み（[`app/services/opportunity/`](backend/app/services/opportunity)） |

**9 Engine全て実装完了。**

### Market Engine

複数マーケットの価格データを統合する。`app/services/market/`配下に`service.py`（業務ロジック）/ `schemas.py`（`MarketPriceInput` / `MarketSnapshot`）/ `repository.py`（DB読み書き）/ `exceptions.py`を分離して実装している。

- **取得元優先順位**（`determine_source_priority()`、プログラムロジックのみでAI判定は不使用）: `1=SNKRDUNK成約 → 2=SNKRDUNK出品 → 3=BIGWEB → 4=将来マーケット`。`market_prices.source_priority`に保存し、`get_best_price()`は`ORDER BY source_priority ASC, captured_at DESC`で「優先順位が最も高いソースの中で最新の1件」を返す（優先順位が新しさより優先される）。
- **INSERT専用**: `record_price()`は既存の`market_prices`追記専用制約（DBトリガー）にそのまま従う。
- **検証方法の注意**: `market_prices`はUPDATEもDELETEもDBトリガーで禁止されているため、`record_price()`（内部でcommitする）をテストデータに対して実行すると永久に削除できないゴミが残る。そのためMarket Engineの動作検証は`repository.py`の関数をROLLBACK前提のトランザクション内で直接呼び出す形で行った（`service.record_price()`のcommit経路そのものは呼んでいない）。

### Price Engine

利益額・利益率(Margin)・ROIを計算する**唯一**のEngine。`app/services/pricing/`配下に`constants.py` / `exceptions.py` / `schemas.py`（`ProfitCalculationInput` / `ProfitCalculationResult`）/ `calculator.py`（純粋計算関数）/ `service.py`（オーケストレーション）を分離して実装している。

- **DBアクセスなし・市場データ取得なし・AI判断なし・販売先推薦なし**。`db: Session`引数を一切持たず、入力値から計算するだけの純粋関数群で構成されている。
- **利益率(Margin)とROIは別指標**（分母が異なる）
  1. 総投資額 = 仕入価格 + 購入手数料 + 送料 + 鑑定費
  2. 販売手数料額 = 販売価格 × 販売手数料率
  3. 利益額 = 販売価格 − 販売手数料額 − 総投資額
  4. **利益率(Margin, %) = 利益額 ÷ 販売価格 × 100**（販売価格に対する利益割合）
  5. **ROI(%) = 利益額 ÷ 総投資額 × 100**（投下資金に対する利益割合）

  全てDecimal型で計算し、`ROUND_HALF_UP`で小数第1位に丸める。
- **単体テスト**：[`tests/services/pricing/`](backend/tests/services/pricing)に11件。指定シナリオ（仕入10,000円+手数料500円+送料200円+鑑定費1,000円、販売20,000円、販売手数料10%）で総投資額11,700円/販売手数料2,000円/利益6,300円/**利益率31.5%/ROI53.8%**（両者が異なる値であることも含めて）検証済み。販売価格・総投資額がそれぞれ0以下の場合に`InvalidPriceInputError`を送出することも確認済み。

  ```bash
  cd backend
  ./.venv/Scripts/pip install -r requirements-dev.txt
  ./.venv/Scripts/pytest
  ```

### Rule Engine

AI仕入判断の前段で絶対条件（足切り条件）を機械判定する。AIではなくプログラムロジックのみで判定する。`app/services/rules/`配下に`service.py` / `schemas.py` / `repository.py`（DB読み取りのみ）/ `evaluator.py`（純粋な判定ロジック）/ `exceptions.py` / `constants.py`を分離して実装している。

- **DB駆動型**：判定基準（`rules`テーブルの`threshold` / `is_enabled` / `priority`）はDBから取得する。閾値や有効/無効の変更にコード変更は不要。`condition_type`の命名規則（末尾`_MIN`→実測値がその値以上、`_MAX`→その値以下）をevaluatorが機械的に解釈するため、新しい指標を追加する場合のみevaluatorへの実測値取得コード追加が必要。
- **入力**：カード情報 + Price Engineの計算結果（`profit_amount` / `roi_percent` / `profit_margin_percent`）+ Market Engineの`source_priority`。Rule Engine自身は市場価格取得・AI判断・Price Engineの計算を一切行わない（呼び出し側が値を渡す設計）。
- **初期ルール**（[`constants.py`](backend/app/services/rules/constants.py)、[`seed_data.py`](backend/seed/seed_data.py)で投入済み）

  | rule_name | 条件 |
  |---|---|
  | RULE_PROFIT_MIN | 利益額 >= 3,000円 |
  | RULE_ROI_MIN | ROI >= 30% |
  | RULE_MARGIN_MIN | 利益率(Margin) >= 20% |
  | RULE_MARKET_CONFIDENCE | market source_priority <= 3 |

- **出力**：`{approved, passed_rules, failed_rules}`（+ 監査用に各ルールの実測値を含む`details`を追加）。1つでも不合格のルールがあれば`approved=false`。市場データが未取得(`None`)の場合はそのルールを安全側（不合格）に倒す。
- **単体テスト**：[`tests/services/rules/`](backend/tests/services/rules)に6件。指定シナリオ（総投資額11,700円/利益6,300円/利益率31.5%/ROI53.8% → PASS、利益額1,000円/ROI10%/利益率5% → REJECT）を含む。実DBに対しても`evaluate_purchase()`で同じ結果になることを確認済み。

### Decision Engine

Rule Engine結果・Price Engine結果・Market情報を統合し、100点満点でスコアリングしてBUY/NEGOTIATE/HOLD/PASSを返す**唯一のオーケストレーター**。`app/services/decision/`配下に`service.py` / `schemas.py` / `scorer.py`（純粋なスコア計算）/ `repository.py`（DB読み取りのみ）/ `exceptions.py` / `constants.py`を分離して実装している。

- **Market取得・Price計算・Rule判定・AIモデル利用は一切行わない**。Price Engineの`ProfitCalculationResult`とRule Engineの`RuleEvaluationResult`をそのまま受け取り、`MarketInfo`（呼び出し側が整形した市場情報）と合わせて統合するだけ。
- **配点はDB駆動**（[`decision_weights`](backend/app/models/decision_weight.py)テーブル、`seed_data.py`で初期投入済み。合計100点）

  | metric_name | 配点 | 採点方法 |
  |---|---|---|
  | ROI | 30点 | ROI 60%到達で満点、線形按分 |
  | PROFIT_AMOUNT | 20点 | 利益額6,000円到達で満点、線形按分 |
  | PRICE_ADVANTAGE | 20点 | 価格優位性15%到達で満点、線形按分 |
  | MARKET_RELIABILITY | 15点 | Market Engineのsource_priority=1で満点、4に向けて線形減衰 |
  | LIQUIDITY | 15点 | 流動性スコア(0-100)を配点に線形換算 |

  「到達で満点」の基準値（ROI60%・利益額6,000円・価格優位性15%）は[`constants.py`](backend/app/services/decision/constants.py)に定義しており、暫定値です。実運用データに合わせて調整する想定です。
- **判定しきい値**：`80点以上→BUY` / `60〜79→NEGOTIATE` / `40〜59→HOLD` / `0〜39→PASS`
- **Rule Engine不合格時は自動的にPASS**（スコア自体は監査用に算出したまま`DecisionResult`に残す）
- **出力**：`{score, decision, reasons, failed_rules}` + 監査用の`score_breakdown`（各指標の得点内訳）。金額・スコアは全てDecimal型で計算し、最終スコアのみ整数に丸める。
- **単体テスト**：[`tests/services/decision/`](backend/tests/services/decision)に4件。指定シナリオ（ROI53.8%/利益6,300円/市場信頼性良好〈source_priority=1・価格優位性15%・流動性80と仮定〉）でscore=94・decision=BUYを確認。Rule Engine不合格時に高スコアでも強制的にPASSになることも検証済み。実DBに対しても`make_decision()`で同じ結果になることを確認済み。

### Confidence Engine

市場データ・価格情報・取引情報の**信用度評価のみ**を担当する。価格計算・利益計算・Rule判定・BUY/PASS判断・AIモデル利用は一切行わない。`app/services/confidence/`配下に`service.py` / `schemas.py` / `scorer.py`（純粋な採点ロジック）/ `repository.py`（DB読み取りのみ）/ `exceptions.py` / `constants.py`を分離して実装している。

- **配点はDB駆動**（[`confidence_weights`](backend/app/models/confidence_weight.py)テーブル、`seed_data.py`で初期投入済み。合計100点。内訳30/30/20/20は仕様に明記がなかったための暫定値）

  | metric_name | 配点 | 採点基準 |
  |---|---|---|
  | MARKET_SOURCE | 30点 | source_priority: 1=100点 / 2=80点 / 3=60点 / 4=40点 |
  | DATA_FRESHNESS | 30点 | 24時間以内=100 / 7日以内=80 / 30日以内=50 / それ以上=30 |
  | DATA_VOLUME | 20点 | 100件以上=100 / 50件以上=80 / 10件以上=60 / 1件以上=40 / 0件=0 |
  | MARKET_CONSENSUS | 20点 | 複数市場価格の乖離率から算出（**仮実装**）。価格点2件未満の場合は中立値70点 |

- **出力**：`{confidence_score, grade, factors}` + 監査用の`breakdown`（各指標の素点・加重後得点）。グレードしきい値は`80点以上→HIGH` / `50〜79→MEDIUM` / `0〜49→LOW`（仕様に明記なし、暫定値）。
- **単体テスト**：[`tests/services/confidence/`](backend/tests/services/confidence)に12件。指定シナリオ（SNKRDUNK成約・24時間以内・100件以上）でconfidence_score=94・grade=HIGHを確認。実DBに対しても`calculate_confidence()`で同じ結果になることを確認済み。

### Explain Engine

Decision Engineの判断理由を**説明するだけ**の唯一のEngine。BUY/PASS判断・スコア・価格計算・利益計算・Rule判定は一切変更しない。`app/services/explain/`配下に`service.py` / `schemas.py` / `generator.py`（説明内容の組み立て）/ `repository.py`（生成結果の保存のみ）/ `exceptions.py` / `constants.py`を分離して実装している。

- **入力**：Price Engine結果・Rule Engine結果・Decision Engine結果・Confidence Engine結果をそのまま受け取る（他Engineの計算・判定は一切行わない）。
- **AIは文章生成のみに限定**：「何を伝えるか」（reasons/risksに何を含めるか）は`generator.build_reasons()` / `build_risks()`が決定的なプログラムロジックのみで決める。「どう伝えるか」（文章化）は`TextGenerator`抽象に切り出しており、既定実装は`TemplateTextGenerator`（AIを使わない決定的なテンプレート生成）。このプロジェクトにはまだAI API連携の設定がないため、AIによる文章生成は今回未実装。`TextGenerator`を実装したクラスに差し替えるだけで将来AI生成に切り替えられる設計だが、その場合もAIはreasons/risksの中身には関与しない。
- **理由(reasons)**：ROI評価・利益額評価・利益率評価・市場信頼度・Rule結果の5項目を常に含む。
- **リスク(risks)**：Confidence不足（confidence_score<70）・市場データ不足（DATA_VOLUME素点<60）・仮評価項目（MARKET_CONSENSUS等、Confidence Engine側で仮実装と明記されている指標）を該当時のみ含む。
- **出力**：`{decision, summary, reasons, risks}`。`explain_and_log()`は生成結果を新規`explain_logs`テーブルに保存する（既存の`judge_histories`は変更しない、監査・再現性のため）。
- **単体テスト**：[`tests/services/explain/`](backend/tests/services/explain)に4件。指定シナリオ（ROI53.8%/利益6,300円/Confidence94 → BUY理由生成、Rule失敗 → PASS理由生成）を確認。Explain Engineが`DecisionResult`のdecision/scoreを書き換えないことも検証済み。実DBに対しても`explain_and_log()`で`explain_logs`へ正しく保存されることを確認済み。

### Recommendation Engine

Decision Engine結果をもとに、複数の仕入候補の**優先順位付けのみ**を行う。価格計算・利益計算・Rule判定・Decisionの変更・AI判断は一切行わない。`app/services/recommendation/`配下に`service.py` / `schemas.py` / `ranker.py`（純粋な採点・順位付けロジック）/ `repository.py`（DB読み取りのみ）/ `exceptions.py` / `constants.py`を分離して実装している。

- **配点はDB駆動**（[`recommendation_weights`](backend/app/models/recommendation_weight.py)テーブル、`seed_data.py`で初期投入済み。合計100点。内訳は仕様に明記がなかったための暫定値）

  | metric_name | 配点 | 採点方法 |
  |---|---|---|
  | DECISION_SCORE | 40点 | Decision Engineのスコア(0-100)をそのまま換算 |
  | CONFIDENCE_SCORE | 25点 | Confidence Engineのスコア(0-100)をそのまま換算 |
  | CAPITAL_LOCKUP | 20点 | 資金拘束期間が短いほど高得点（7日以下で満点、90日以上で0点、線形按分） |
  | INVENTORY_STATUS | 15点 | 既存在庫が少ないほど高得点（0件で満点、5件以上で0点、過剰在庫の回避） |

- **順位付けのルール**：まず`decision`の階層（BUY→NEGOTIATE→HOLD→PASS）で並べ、同じ階層内はスコア降順。Rule不合格で`decision=PASS`になった候補は、算出スコア自体が高くても常に最下位・優先度LOWになる（`decision`の値そのものは変更しない。並べ替えの判断材料として使うのみ）。
- **出力**：候補ごとに`{card_id, rank, priority, decision, score, reasons}` + 監査用の`breakdown`。`priority`（HIGH/MEDIUM/LOW）はスコアと`decision`（PASSなら強制LOW）から決まる。
- **単体テスト**：[`tests/services/recommendation/`](backend/tests/services/recommendation)に4件。BUY候補がNEGOTIATE候補より上位に来ること、Rule不合格のPASS候補が高スコアでも最下位・LOW優先度になることを確認。実DBに対しても`rank()`で同じ結果になることを確認済み。

### Opportunity Engine

市場データから仕入機会・異常状態を**検知するだけ**の唯一のEngine。価格計算（Price Engine相当の計算）・利益計算・Rule判定・Decisionの変更・BUY判断は一切行わない。`app/services/opportunity/`配下に`service.py` / `schemas.py` / `detector.py`（純粋な検知ロジック）/ `repository.py`（DB読み取りのみ）/ `exceptions.py` / `constants.py`を分離して実装している。

- **閾値はDB駆動**（[`opportunity_rules`](backend/app/models/opportunity_rule.py)テーブル、`seed_data.py`で初期投入済み）

  | opportunity_type | 閾値 | 検知条件 |
  |---|---|---|
  | PRICE_DROP | 80% | 現在価格 <= 30日平均価格 × 80% |
  | PRICE_SPIKE | 20% | 7日間の価格変化率 >= 20% |
  | MARKET_GAP | 15% | 複数マーケット間の価格差 >= 15% |
  | SUPPLY_DROP | 30% | 出品数が30%以上減少 |

- **入力**：Market Price情報（呼び出し側が算出済みの現在価格・30日平均・7日前価格・出品数推移・複数マーケット価格）+ Recommendation Engine結果（任意）+ Confidence Engine結果（任意）。
- **1件のカードで複数タイプが同時に検知されうる**：例えばPRICE_DROPとSUPPLY_DROPが同時に成立すれば、それぞれ別の`OpportunityResult`として返す。
- **深刻度(severity)**：検知スコア（閾値をどれだけ超えたか）から`HIGH`(≥50)/`MEDIUM`(≥20)/`LOW`を判定。Confidence Engineのconfidence_scoreが50点未満の場合はデータの信頼性が低いとみなし、深刻度を1段階引き下げる（判断そのものは変えず、深刻度の表現のみ調整）。
- **出力**：検知ごとに`{card_id, opportunity_type, severity, score, reasons}`。通知対象としての永続化（`opportunity_alerts`等）は今回未実装で、将来の通知システム設計時に追加する想定。
- **単体テスト**：[`tests/services/opportunity/`](backend/tests/services/opportunity)に13件。指定シナリオ（現在価格80,000円・30日平均100,000円 → PRICE_DROP検知）を含む。複数タイプの同時検知、低Confidenceによる深刻度引き下げも検証済み。実DBに対しても`detect()`で同じ結果になることを確認済み。

## Application Layer（analysis）

Business Layerの9 Engineを統合し、Card分析フロー全体を1回の呼び出しで実行するOrchestrator。`app/services/analysis/`配下に`service.py`（公開エントリポイント`analyze()`）/ `schemas.py`（`AnalysisRequest` / `AnalysisResult`）/ `workflow.py`（実際の呼び出し順序）/ `exceptions.py` / `constants.py`を実装している。

- **呼び出し順序**：① Card Identity → ② Market → ③ Price → ④ Rule → ⑤ Confidence → ⑥ Decision → ⑦ Explain → ⑧ Recommendation → ⑨ Opportunity。各Engineの出力を次のEngineの入力へ機械的に変換して渡すだけで、**新しい判定ロジック・計算処理はここに追加していない**。既存Engineの内部（service.py等）も一切変更していない。
- **API用レスポンススキーマ**：`AnalysisResult { card, price_result, rule_result, confidence_result, decision_result, explain_result, recommendation_result, opportunity_results }`。ご指定のフィールド構成のまま実装した。
- **Engine間で埋まらないデータは呼び出し側から受け取る**：いくつかのEngineは他のEngineの出力だけでは値を得られない項目を持つ（例: Decision Engineの`price_advantage_percent` / `liquidity_score`、Recommendation Engineの`capital_lockup_days`、Opportunity Engineの`average_30d_price` / `price_7d_ago` / 出品数推移）。これらを算出する仕組みは9 Engineのどれにも存在しないため、Application Layerで新たに計算することはせず（禁止事項のため）、`AnalysisRequest`の入力項目として呼び出し側に委ねている。
  - 唯一の例外は「在庫状況（`existing_stock_quantity`）」で、`AnalysisRequest`で明示指定しない場合は`inventory_lots`の残数を単純合計する（判定ロジックではなく単なる集計のため許容範囲と判断）。
- **Market Engineに価格データが無い場合**：`sell_price_override`を指定しない限り`NoMarketDataError`を送出する（Price Engineの`sell_price`は必須のため）。
- **Card Identity Engineが解決できない場合**：`CardNotResolvedError`を送出し、以降のEngineは呼び出さない。
- **副作用なし**：`explain_and_log()`ではなく`explain()`（非永続化版）を使用しており、`judge_histories` / `explain_logs`への書き込みは行わない。呼び出す9 Engineの関数はいずれもDB書き込みを行わない（読み取り専用）ものだけを使っている。
- **テスト**：[`tests/services/analysis/`](backend/tests/services/analysis)に4件（BUYケース・PASSケース・複数Opportunityケース・Card未解決ケース）。Card Identity EngineとMarket Engineが実データをDBから検索する都合上、これらは実DB接続が必要な統合テスト（`docker compose up -d`・`seed/seed_data.py`投入済みが前提）。`market_prices`が追記専用でDELETEも禁止されているため、各テストは一切commitせずROLLBACKのみで完結させている。

## API Layer（app/api/）

Application Layerの`analyze()`を外部（将来のNext.jsフロントエンド等）から呼べるようにするFastAPI層。認証は今回未実装（`/auth`系エンドポイントとは別軸で、`/analysis`・`/recommendations`・`/opportunities`には認証をかけていない）。

```
app/api/
├── dependencies.py     # get_current_user（/auth系のみが使用。新規3エンドポイントは認証不要）
├── repository.py       # このAPI層のDBアクセスはここ経由のみ（判断・計算ロジックなし）
├── routers/
│   ├── auth.py          # 既存（app/api/v1/auth.py から移設）
│   ├── analysis.py       # POST /analysis
│   ├── recommendations.py # GET /recommendations
│   └── opportunities.py  # GET /opportunities
└── schemas/
    ├── analysis.py       # AnalysisRequest/AnalysisResultをそのまま再公開
    ├── recommendations.py
    ├── opportunities.py
    └── common.py         # ErrorResponse
```

### 1. `POST /api/v1/analysis`

[`app/services/analysis/service.py`](backend/app/services/analysis/service.py)の`analyze()`を呼ぶだけ。Request/Responseは`AnalysisRequest` / `AnalysisResult`をそのまま使用（API層で新たにフィールドを定義していない）。

- `CardNotResolvedError` → `404`、`NoMarketDataError` → `422`にマッピングするのみで、判断ロジック・計算処理はAPI層に一切書いていない。
- 呼び出し後、以下の順でRepository経由（[`app/api/repository.py`](backend/app/api/repository.py)、DB直接操作はしない）で保存する。既存テーブル・既存Engineは無変更。
  1. `analysis_runs` に監査用の履歴（`card_id` / `executed_at` / `decision` / `score` / `confidence_score`）を保存し、`analysis_id`を発行する
  2. `recommendation_results` / `opportunity_alerts` にその`analysis_id`を紐付けて保存する（GET系2エンドポイントがデータを返すための永続化）

### 2. `GET /api/v1/recommendations` / 3. `GET /api/v1/opportunities`

`POST /analysis`で保存された結果を新しい順に返す（`card_id`によるフィルタ、`limit`指定、opportunitiesは`severity`フィルタにも対応）。ここでも新たな判定・計算は行わず、`app/api/repository.py`が保存済みデータを読み取るだけ。

### Analysis履歴管理（analysis_runs）

Card分析結果を監査可能な形で保存する履歴テーブル。`recommendation_results` / `opportunity_alerts`はこの`analysis_id`に紐付き、「どの分析実行の結果か」を辿れる。保存用途のみで、判断ロジックは追加していない（`analyze()`が確定した値をそのまま保存するだけ）。今回は保存のみが目的のため、履歴を直接返す新規GETエンドポイントは追加していない（実データは`app/api/repository.py`の`get_analysis_run()`から取得可能）。

`analysis_id`は元々NOT NULL制約でしたが、後述のJob Layerが単発のAnalysis Orchestrator実行に紐付かないバッチ処理として`recommendation_results` / `opportunity_alerts`へ保存する必要があるため、[`0019_nullable_analysis_id`](backend/alembic/versions/0019_nullable_analysis_id.py)でnullableに緩和しています。API Layer（`POST /api/v1/analysis`）経由の保存は引き続き`analysis_id`を必ず紐付けます。

## Job Layer（app/jobs/）

市場データ更新・Opportunity検知・Recommendation更新を定期実行するためのJob Layer。**Engine内部（各`services/<engine>/`配下）は一切変更せず、新しい判定ロジック・計算処理もJob側に追加していない**。既存Engineの`service.py`（またはRepository経由の関数）をそのまま呼び出すだけの薄いオーケストレーションに徹している。

```
app/jobs/
├── exceptions.py                    # JobError / JobExecutionError
├── repository.py                    # job_runsへのDB操作（create_job_run/finish_job_run）+ JobRunStatus
├── market_sync_job.py               # Market Engineへの価格記録（repository.insert_price()を使用）
├── opportunity_scan_job.py          # Opportunity Engine実行（service.detect()）+ 検知結果の保存
└── recommendation_refresh_job.py    # Recommendation Engine実行（service.rank()）+ 結果の保存
```

- **DB操作はRepository経由のみ**：`market_sync_job`は`app.services.market.repository`、`opportunity_scan_job` / `recommendation_refresh_job`は`app.api.repository`（既存のAPI Layer用Repository）を使う。Jobが直接SQLを書いたりモデルに触れたりする箇所はない。
- **1回のJob実行（`run()`）はDBトランザクションとして原子的**：バッチ内の全項目を処理した後にまとめて`db.commit()`し、途中で1件でも例外が発生したら`db.rollback()`してから`JobExecutionError`を送出する。成功していた項目も含めて全てロールバックされる（部分コミットは発生しない）。
- **`market_sync_job`が`market.service.record_price()`ではなく`market.repository.insert_price()`を使う理由**：`record_price()`は呼び出しごとにcommitする設計のため、複数件のバッチをJob単位で原子的にロールバックできない。`insert_price()`（flushのみ）を使い、Job側でバッチ全体のcommit/rollbackを制御している。取得元優先順位の判定は`market.service.determine_source_priority()`（既存の純粋関数）をそのまま再利用しており、Job側で計算ロジックを再実装していない。
- **`analysis_id=None`で保存**：`opportunity_scan_job` / `recommendation_refresh_job`は単発のAnalysis Orchestrator実行に紐付かない定期バッチのため、`recommendation_results.analysis_id` / `opportunity_alerts.analysis_id`をNoneのまま保存する（上記の通りnullable化済み）。
- **手動実行可能なCLI形式**：各Jobは`argparse`でJSON入力ファイルのパスを受け取る`main()`を持ち、`python -m app.jobs.<job_name> --input path/to/items.json`で直接実行できる。
- **実行履歴（`job_runs`）**：各Jobの`run()`は開始時に`job_runs`へ`status=RUNNING`の行を作成して即`commit`し、終了時に`status`（`SUCCESS`/`FAILURE`）・`processed_count`/`success_count`/`failure_count`・`finished_at`・（失敗時のみ）`error_message`を更新してから別途`commit`する。開始時のcommitと終了時のcommitをバッチ本体のcommit/rollbackとは独立させているため、**バッチ本体が失敗してROLLBACKされても`job_runs`の記録（`status=FAILURE`とその理由）は残る**。`job_runs`自体の読み書きは新設の[`app/jobs/repository.py`](backend/app/jobs/repository.py)（`create_job_run()` / `finish_job_run()`）経由のみで行い、Job本体には判断・計算ロジックを追加していない。

  ```bash
  cd backend
  ./.venv/Scripts/python -m app.jobs.market_sync_job --input items.json
  ./.venv/Scripts/python -m app.jobs.opportunity_scan_job --input requests.json
  ./.venv/Scripts/python -m app.jobs.recommendation_refresh_job --input candidates.json
  ```

- **将来のCelery/APScheduler置換を見据えた構造**：CLIエントリポイント（`main()`）とビジネスロジック本体（`run(db, items) -> JobResult`）を分離している。`run()`は`Session`と既にパース済みの入力（Pydanticモデルのリスト）だけを受け取る純粋な関数のため、将来Celeryタスクや`APScheduler`のジョブ関数から`main()`を経由せず`run()`を直接呼び出すだけで置き換えられる。
- **テスト**：[`tests/jobs/`](backend/tests/jobs)に13件（各Jobにつき正常実行1件・失敗時Exception送出1件・バッチ全体のROLLBACK確認1件、[`test_job_runs.py`](backend/tests/jobs/test_job_runs.py)に`job_runs`記録専用の4件）。`tests/api/conftest.py`と同じSAVEPOINT方式（`tests/jobs/conftest.py`）を採用しており、`run()`内部の複数回の`db.commit()`はいずれもSAVEPOINTの解放として扱われ、テスト終了時の外側トランザクションROLLBACKで`market_prices`・`job_runs`を含め一切のデータがDBに残らないことを確認済み。`test_job_runs.py`では、失敗ケースでバッチ本体（`market_prices`）はROLLBACKされる一方、`job_runs`には`status=FAILURE`の行が記録されていることも検証済み。

  ```bash
  cd backend
  ./.venv/Scripts/pytest tests/jobs -v
  ```

### OpenAPIドキュメント

`GET /docs`・`GET /openapi.json`で確認済み。`/api/v1/analysis`（POST）・`/api/v1/recommendations`（GET）・`/api/v1/opportunities`（GET）・`/api/v1/auth/*`が正しくスキーマに登録されている。

### テスト

[`tests/api/`](backend/tests/api)に8件（BUY分析成功・PASS分析成功・Card未解決エラー・レスポンス形式確認・GET系での結果読み取り確認・**analysis_runsへの保存とrecommendation_results/opportunity_alertsとの紐付け確認**・OpenAPIスキーマ確認・`/docs`疎通確認）。

実DB接続が必要な統合テストのため、`tests/api/conftest.py`で以下の方式を採用している。

- テストが外側のトランザクションを開始し、`Session(bind=connection, join_transaction_mode="create_savepoint")`でセッションを作成する。
- FastAPIの`get_db`依存性をこの同じセッションを返すようoverrideし、TestClient経由のHTTPリクエストもテストコードと同一トランザクション上で動作させる。
- `POST /analysis`ハンドラ内の`db.commit()`はSAVEPOINTの解放として扱われるため、外側のトランザクションをテスト終了時にROLLBACKすれば、`market_prices`（追記専用）を含め一切のデータがDBに残らない。

```bash
cd backend
./.venv/Scripts/pytest tests/api -v
```

## セットアップ手順

### 1. 前提

- Docker Desktop（PostgreSQL / Redisをコンテナで起動）
- Python 3.14（`backend/.venv` に仮想環境を作成済み）

### 2. DB / Redis コンテナ起動

このプロジェクトのディレクトリ名（`トレカ事業`）に日本語が含まれるため、`docker compose` はプロジェクト名を自動推測できずエラーになります。`-p` でプロジェクト名を明示してください。

```bash
docker compose -p tip up -d
```

起動確認:

```bash
docker compose -p tip ps
```

### 3. Python仮想環境・依存関係

既に `backend/.venv` に依存関係インストール済みです。追加/再インストールする場合:

```bash
cd backend
python -m venv .venv
./.venv/Scripts/pip install -r requirements.txt
```

### 4. 環境変数

```bash
cd backend
cp .env.example .env
```

`.env` の `DATABASE_URL` / `REDIS_URL` は `docker-compose.yml` のデフォルト値（ユーザー: `tip_user` / パスワード: `tip_password` / DB名: `tip_db`）に対応しています。本番運用時は必ず変更してください。

### 5. マイグレーション実行（テーブル作成）

```bash
cd backend
./.venv/Scripts/alembic upgrade head
```

### 6. 初期seedデータ投入

```bash
cd backend
./.venv/Scripts/python -m seed.seed_data
```

`game_titles`（6ゲーム）と `marketplaces`（SNKRDUNK, BIGWEB / fee_rateは暫定0.00）を投入します。再実行しても重複登録されません。

### 7. FastAPI起動

```bash
cd backend
./.venv/Scripts/uvicorn app.main:app --reload
```

`http://localhost:8000/health` で疎通確認できます。

## マイグレーション運用

- スキーマ変更時は `alembic revision --autogenerate -m "説明"` でmigrationを生成し、内容を必ず目視レビューしてから `alembic upgrade head` を実行してください。
- `market_prices` は追記専用（append-only）テーブルで、UPDATE/DELETEはDBトリガーで拒否されます。列削除等のマイグレーションを行う際は特に注意してください（DDLはトリガーの対象外のため実行できますが、意図しないデータ消失につながる変更がないか目視レビューしてください）。

## CI（GitHub Actions）

[`.github/workflows/backend.yml`](.github/workflows/backend.yml) が `push` / `pull_request` のたびにコード品質を自動チェックします。**デプロイは行いません**（このワークフローの責務はチェックのみ）。

1. Pythonセットアップ（`actions/setup-python@v5`、Python 3.14、pipキャッシュ有効）
2. 依存ライブラリインストール（`pip install -r requirements-dev.txt`）
3. Alembic migration確認（`postgres:16`のサービスコンテナ上で、クリーンなDBに全migrationが`alembic upgrade head`で問題なく適用できることを確認）
4. pytest実行（`pytest -v`。migration確認の直後に`seed/seed_data.py`でマスターデータを投入してから実行。既存テストが依存する`marketplaces`等の初期データがない状態ではテストが失敗するため）
5. ruff（`ruff check .`）
6. black --check（`black --check .`。コードの自動整形はCIでは行わず、フォーマット崩れを検出するのみ）

全ステップが成功すると最後に`echo "All checks passed"`を実行し、ジョブのログに`All checks passed`が出力されます。各ステップには個別の`name`を付けており、途中のステップが失敗するとGitHub Actionsはその時点でジョブを停止します（以降のステップ・`All checks passed`は実行されません）。失敗したステップ名と、そのコマンドの標準出力/標準エラーがそのままログに残るため、どのチェック（migration / pytest / ruff / black）で失敗したかは常にログから特定できます。

- `on:`は`push`と`pull_request`のみに限定しており、それ以外のトリガー（`schedule`等）は設定していません。
- Postgresサービスコンテナは`docker-compose.yml`と同じイメージ・認証情報（`tip_user` / `tip_password` / `tip_db`）で起動しており、ローカル開発環境と同条件で検証します。
- `ruff` / `black`の設定は[`backend/pyproject.toml`](backend/pyproject.toml)に集約しています（`line-length = 100`）。`E501`（行長超過）はruffでは無視しています。black自体はコメント・docstringの行長を折り返さないため、この意図をruffのignore設定で明示しています（本プロジェクトは日本語コメント・docstringが多く、100文字を超える行が頻出するため）。また`app/models/*.py`はSQLAlchemy 2.0の`Mapped["ClassName"]`形式の型付きリレーションシップ（循環import回避のため、クラスをimportせず文字列の前方参照でORMのregistryに解決させる設計）を多用しており、ruffの`F821`（未定義名）が誤検知するため、このディレクトリのみ`F821`を無視しています。
- ローカルで同じチェックを実行する場合:

  ```bash
  cd backend
  ./.venv/Scripts/pip install -r requirements-dev.txt
  ./.venv/Scripts/ruff check .
  ./.venv/Scripts/black --check .
  ./.venv/Scripts/black .          # 自動整形する場合
  ```
