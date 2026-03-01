# 株主優待アプリ

東証株主優待を管理するウェブアプリケーションです。

## 技術スタック

- **バックエンド**: Python 3.x + Flask + SQLAlchemy
- **データベース**: SQLite
- **フロントエンド**: HTML5 + CSS3 + JavaScript (Vanilla JS)
- **PWA**: Service Worker、Web App Manifest 対応

## 主な機能

- 保有銘柄の登録（証券コードのみ入力で銘柄名・優待を自動取得）
- 優待情報の登録・一覧表示（マスタから自動紐づけ）
- 到着状況の管理（未着/着予定/着済）
- 利用期限・リマインド日の管理
- 優待種類別フィルタ
- 利用メモ・記録
- 年間カレンダー表示
- リマインド通知（PWA + Notification API）
- 利回り表示
- 優待マスタの事前構築（バッチでkabutan.jpから取得、要ToS確認）
- 優待の共有（コピー、Web Share API）

## プロジェクト構造

```
kabunushiyutai/
├── app.py                 # Flask エントリポイント
├── config.py              # 設定
├── extensions.py          # SQLAlchemy インスタンス
├── requirements.txt
├── models/                # データモデル
├── scripts/               # バッチ（マスタ構築等）
├── data/                  # 銘柄コード一覧（prime_stocks.txt）
├── services/              # ビジネスロジック（スクレイパー等）
├── templates/
├── static/
│   ├── css/
│   ├── js/
│   ├── sw.js              # Service Worker
│   └── manifest.json      # PWA マニフェスト
└── instance/
    └── kabunushiyutai.db  # SQLite DB
```

## セットアップ

### 1. 仮想環境の作成（推奨）

```bash
python -m venv venv
venv\Scripts\activate  # Windows
source venv/bin/activate  # macOS/Linux
```

### 2. 依存関係のインストール

```bash
pip install -r requirements.txt
```

### 3. アプリケーションの起動

```bash
python app.py
# または
py app.py
```

### 4. ブラウザでアクセス

```
http://localhost:5000
```

## PWA について

- ブラウザの「アプリとしてインストール」でホーム画面に追加可能
- オフライン時はキャッシュされた静的ファイルを表示
- リマインド日を過ぎた優待がある場合、通知を表示（要許可）

## 優待マスタについて

- 東証プライム銘柄の優待情報を事前にDBに構築
- 証券コードを入力するだけで銘柄名・優待が自動表示・登録
- マスタ構築: `py scripts/build_benefit_master.py`
- `data/prime_stocks.txt` に証券コードを1行1件で配置するとその銘柄を処理。なければサンプル5銘柄のみ
- JPXの東証上場銘柄一覧からプライム銘柄を抽出して prime_stocks.txt を作成することを推奨

## ライセンス

MIT
