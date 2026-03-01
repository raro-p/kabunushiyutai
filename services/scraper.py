"""
株主優待データのスクレイピングサービス

各銘柄につき1回だけ実行し、取得した優待情報をDBに保存する用途。
株価は取得しない。以降の更新は手動で行う。

注意: 利用前に対象サイトの利用規約(ToS)とrobots.txtを確認してください。
"""

import re
import time
import requests
from bs4 import BeautifulSoup
from urllib.robotparser import RobotFileParser


def _fetch(url, delay=1.5):
    """指定URLを取得。負荷軽減のためdelay秒待機。"""
    time.sleep(delay)
    headers = {
        'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (compatible; KabunushiyutaiApp/1.0)'
    }
    try:
        r = requests.get(url, headers=headers, timeout=10)
        r.raise_for_status()
        return r.text
    except Exception:
        return None


def _parse_benefit_value(text):
    """テキストから金銭価値（円）を抽出。例: 500円、1,000円相当"""
    if not text:
        return None
    m = re.search(r'(\d{1,3}(?:,\d{3})*)\s*円', text)
    if m:
        return int(m.group(1).replace(',', ''))
    return None


def fetch_kabutan_benefit(stock_code):
    """
    kabutan.jp の株主優待ページから情報を取得（要ToS確認）

    Args:
        stock_code: 証券コード（例: 7203）

    Returns:
        dict: { stock_code, stock_name, benefits: [{ description, benefit_value, rights_month }] } または None
    """
    url = f'https://kabutan.jp/stock/yutai?code={stock_code}'
    html = _fetch(url)
    if not html:
        return None

    soup = BeautifulSoup(html, 'html.parser')
    result = {'stock_code': stock_code, 'stock_name': None, 'benefits': []}

    # 銘柄名（例: トヨタ自動車(7203) 株主優待）
    title_el = soup.find('h1')
    if title_el:
        name = title_el.get_text(strip=True)
        name = re.sub(r'\(\d+\)\s*株主優待.*', '', name)
        name = name.replace(' 基本情報', '').strip()
        result['stock_name'] = name or None

    # 優待内容の概要（テーブルから）
    for table in soup.select('table'):
        rows = table.find_all('tr')
        for row in rows:
            cells = row.find_all(['th', 'td'])
            if len(cells) >= 2:
                label = cells[0].get_text(strip=True)
                value = cells[1].get_text(strip=True)
                if '優待内容' in label and value:
                    result['benefits'].append({
                        'description': value,
                        'benefit_value': _parse_benefit_value(value),
                        'rights_month': None,
                    })
                    break
                if '権利確定月' in label and value:
                    m = re.search(r'(\d{1,2})', value)
                    if m and result['benefits']:
                        result['benefits'][-1]['rights_month'] = int(m.group(1))
                    break

    # 優待内容詳細セクション（h3見出しとテーブル）
    for section in soup.select('h3'):
        section_text = section.get_text(strip=True)
        if '権利確定月' in section_text or ('優待' in section_text and '詳細' not in section_text):
            desc_parts = [section_text]
            next_el = section.find_next_sibling()
            while next_el and next_el.name not in ['h3', 'h2']:
                if next_el.name == 'table':
                    for tr in next_el.select('tr'):
                        ths = tr.find_all('th')
                        tds = tr.find_all('td')
                        if len(tds) >= 2:
                            label = ths[0].get_text(strip=True) if ths else ''
                            if '優待内容' in label or '必要株数' in label:
                                desc_parts.append(tds[1].get_text(strip=True)[:200])
                next_el = next_el.find_next_sibling()
            if len(desc_parts) > 1:
                full_desc = ' / '.join(desc_parts[:3])[:500]
                if not any(b['description'] == full_desc for b in result['benefits']):
                    result['benefits'].append({
                        'description': full_desc,
                        'benefit_value': _parse_benefit_value(full_desc),
                        'rights_month': None,
                    })

    # 概要が取れなかった場合、ページからテキストを抽出
    if not result['benefits']:
        main = soup.select_one('main') or soup
        text = main.get_text(separator=' ', strip=True)
        if '優待' in text:
            result['benefits'].append({
                'description': '優待はありません',
                'benefit_value': None,
                'rights_month': None,
            })

    return result


def can_fetch_kabutan(skip_check=None):
    """kabutan.jp の robots.txt でスクレイピングが許可されているか確認"""
    import os
    if skip_check is None:
        skip_check = os.environ.get('SKIP_ROBOTS_CHECK', '').lower() in ('1', 'true', 'yes')
    if skip_check:
        return True  # ネットワーク等でrobots.txt取得に失敗する環境用
    rp = RobotFileParser()
    try:
        rp.set_url('https://kabutan.jp/robots.txt')
        rp.read()
        return rp.can_fetch('KabunushiyutaiApp', 'https://kabutan.jp/stock/yutai')
    except Exception:
        return False
