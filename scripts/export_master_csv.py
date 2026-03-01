"""BenefitMasterテーブルをCSVにエクスポート"""
import sys, csv
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from app import app
from models import db, BenefitMaster

OUTPUT = Path(__file__).resolve().parent.parent / 'data' / 'benefit_master_dump.csv'

with app.app_context():
    rows = BenefitMaster.query.order_by(BenefitMaster.stock_code).all()
    with open(OUTPUT, 'w', encoding='utf-8-sig', newline='') as f:
        w = csv.writer(f)
        w.writerow(['ID', '証券コード', '銘柄名', '優待内容', '権利確定月', '優待価値(円)', '条件', '更新日時'])
        for r in rows:
            w.writerow([r.id, r.stock_code, r.stock_name, r.description, r.rights_month, r.benefit_value, r.conditions, r.updated_at])
    print(f'{len(rows)}件を {OUTPUT} に出力しました')
