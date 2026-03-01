#!/usr/bin/env python
"""
東証プライム／スタンダード銘柄の優待マスタを構築するバッチスクリプト。

実行:
  py scripts/build_benefit_master.py                    # data/prime_stocks.txt を処理
  py scripts/build_benefit_master.py data/standard_stocks.txt  # 指定ファイルを処理

data/prime_stocks.txt 等に証券コードを1行1件で配置すると、その銘柄のみ処理。
ファイルがなければサンプル銘柄（7203, 2503等）のみ処理。
"""

import sys
from pathlib import Path

# プロジェクトルートをパスに追加
ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from app import app
from models import db, BenefitMaster
from services.scraper import fetch_kabutan_benefit

DEFAULT_STOCKS_FILE = ROOT / 'data' / 'prime_stocks.txt'
SAMPLE_CODES = ['7203', '2503', '6758', '9984', '6861']  # トヨタ, キリン, ソニー, ソフトバンクG, キーエンス


def get_stock_codes(stocks_file):
    """処理対象の証券コード一覧を取得"""
    if stocks_file.exists():
        codes = [line.strip() for line in stocks_file.read_text(encoding='utf-8').splitlines() if line.strip()]
        return [c for c in codes if c.isdigit()]
    return SAMPLE_CODES


def main():
    # 第1引数で銘柄リストファイルを指定可能（省略時は prime_stocks.txt）
    if len(sys.argv) >= 2:
        stocks_file = Path(sys.argv[1])
        if not stocks_file.is_absolute():
            stocks_file = ROOT / stocks_file
    else:
        stocks_file = DEFAULT_STOCKS_FILE

    codes = get_stock_codes(stocks_file)
    print(f'処理対象: {len(codes)}銘柄（{stocks_file.name}）')
    if not stocks_file.exists():
        print(f'注意: {stocks_file} がありません。サンプル銘柄のみ処理します。')

    with app.app_context():
        for i, code in enumerate(codes, 1):
            print(f'[{i}/{len(codes)}] {code}...', end=' ', flush=True)
            result = fetch_kabutan_benefit(code)
            if not result:
                print('取得失敗')
                continue

            # 既存を削除
            BenefitMaster.query.filter_by(stock_code=code).delete()

            stock_name = result.get('stock_name') or f'銘柄{code}'
            benefits = result.get('benefits', [])
            if not benefits:
                benefits = [{'description': '優待はありません', 'benefit_value': None, 'rights_month': None}]

            for b in benefits:
                if b.get('description'):
                    m = BenefitMaster(
                        stock_code=code,
                        stock_name=stock_name,
                        description=b['description'],
                        rights_month=b.get('rights_month'),
                        benefit_value=b.get('benefit_value'),
                        conditions=None,
                    )
                    db.session.add(m)
            db.session.commit()
            print(f'OK ({len(benefits)}件)')

    print('完了')


if __name__ == '__main__':
    main()
