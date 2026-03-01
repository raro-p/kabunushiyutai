"""DBの中身を確認するユーティリティ"""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from app import app
from models import db, BenefitMaster, Holding

with app.app_context():
    # BenefitMaster 統計
    total = BenefitMaster.query.count()
    distinct = db.session.query(db.func.count(db.func.distinct(BenefitMaster.stock_code))).scalar()
    print(f"=== BenefitMaster: {total} レコード / {distinct} 銘柄 ===")
    print()

    # 先頭20件
    print("--- 先頭20件 ---")
    print(f"{'コード':<6} {'銘柄名':<20} {'権利月':<6} {'優待内容'}")
    print("-" * 80)
    rows = BenefitMaster.query.order_by(BenefitMaster.stock_code).limit(20).all()
    for r in rows:
        desc = (r.description or "-")[:45]
        month = str(r.rights_month) + "月" if r.rights_month else "-"
        print(f"{r.stock_code:<6} {r.stock_name:<20} {month:<6} {desc}")

    print()

    # 末尾10件
    print("--- 末尾10件 ---")
    rows = BenefitMaster.query.order_by(BenefitMaster.stock_code.desc()).limit(10).all()
    for r in reversed(rows):
        desc = (r.description or "-")[:45]
        month = str(r.rights_month) + "月" if r.rights_month else "-"
        print(f"{r.stock_code:<6} {r.stock_name:<20} {month:<6} {desc}")

    print()

    # 優待ありの銘柄数
    has_benefit = db.session.query(db.func.count(db.func.distinct(BenefitMaster.stock_code))).filter(
        BenefitMaster.description.notlike('%優待情報なし%'),
        BenefitMaster.description.notlike('%詳細は株探%'),
    ).scalar()
    print(f"優待情報あり: {has_benefit} 銘柄")
    no_benefit = distinct - has_benefit
    print(f"優待情報なし: {no_benefit} 銘柄")

    print()

    # Holding テーブル
    holdings = Holding.query.all()
    print(f"=== 保有銘柄 (Holdings): {len(holdings)} 件 ===")
    for h in holdings:
        print(f"  {h.stock_code} {h.stock_name} / {h.quantity}株 / {h.acquisition_cost}円")
