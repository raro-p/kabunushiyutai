#!/usr/bin/env python
"""
BenefitMaster のノイズを修正するワンショットスクリプト。

- 銘柄名から「 基本情報」を削除
- 優待内容「（詳細は株探でご確認ください）」→「優待はありません」に変更

実行: py scripts/fix_master_noise.py
"""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from app import app
from models import db, BenefitMaster

with app.app_context():
    # 銘柄名: 「 基本情報」を削除
    name_updated = 0
    for row in BenefitMaster.query.filter(BenefitMaster.stock_name.like('%基本情報%')).all():
        row.stock_name = row.stock_name.replace(' 基本情報', '').strip()
        name_updated += 1

    # 優待内容: 「（詳細は株探でご確認ください）」→「優待はありません」
    desc_updated = 0
    for row in BenefitMaster.query.filter(
        BenefitMaster.description.like('%詳細は株探でご確認ください%')
    ).all():
        row.description = '優待はありません'
        desc_updated += 1

    db.session.commit()
    print(f'銘柄名から「基本情報」を削除: {name_updated} 件')
    print(f'優待内容を「優待はありません」に変更: {desc_updated} 件')
