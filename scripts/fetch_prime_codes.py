#!/usr/bin/env python
"""
JPX公式データから東証プライム全銘柄の証券コードを取得して data/prime_stocks.txt に保存する。

実行: py scripts/fetch_prime_codes.py

データソース: https://www.jpx.co.jp/markets/statistics-equities/misc/01.html
"""

import requests
import io
import xlrd
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
OUTPUT = ROOT / 'data' / 'prime_stocks.txt'

JPX_URL = 'https://www.jpx.co.jp/markets/statistics-equities/misc/tvdivq0000001vg2-att/data_j.xls'


def main():
    print('JPX東証上場銘柄一覧を取得中...')
    r = requests.get(JPX_URL, timeout=15)
    r.raise_for_status()
    print(f'ダウンロード完了 ({len(r.content):,} bytes)')

    wb = xlrd.open_workbook(file_contents=r.content)
    ws = wb.sheet_by_index(0)
    print(f'総行数: {ws.nrows - 1} 銘柄')

    codes = []
    for i in range(1, ws.nrows):
        market = ws.cell_value(i, 3)
        code_raw = ws.cell_value(i, 1)

        # 市場区分に「プライム」を含むもの（内国株・外国株）
        # xlrd は Shift_JIS/CP932 でエンコードされた文字列をそのまま返す場合がある
        market_bytes = market.encode('latin-1', errors='ignore') if isinstance(market, str) else b''
        try:
            market_decoded = market_bytes.decode('cp932', errors='ignore')
        except Exception:
            market_decoded = market

        is_prime = 'プライム' in market or 'プライム' in market_decoded

        if not is_prime:
            continue

        # 4桁数字のコードのみ（167A等のアルファベット混在は除外）
        code_str = str(code_raw).replace('.0', '').strip()
        if code_str.isdigit() and len(code_str) == 4:
            codes.append(code_str)

    codes.sort()

    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    OUTPUT.write_text('\n'.join(codes) + '\n', encoding='utf-8')
    print(f'\n完了: プライム銘柄 {len(codes)} 件を {OUTPUT} に保存')


if __name__ == '__main__':
    main()
