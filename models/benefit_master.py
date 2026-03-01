from datetime import datetime
from extensions import db


class BenefitMaster(db.Model):
    """東証プライム銘柄の優待マスタ（事前構築）"""
    __tablename__ = 'benefit_masters'

    id = db.Column(db.Integer, primary_key=True)
    stock_code = db.Column(db.String(10), nullable=False, index=True)
    stock_name = db.Column(db.String(100), nullable=False)
    description = db.Column(db.Text, nullable=False)
    rights_month = db.Column(db.Integer, nullable=True)
    benefit_value = db.Column(db.Numeric(10, 2), nullable=True)
    conditions = db.Column(db.Text, nullable=True)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    def to_dict(self):
        return {
            'id': self.id,
            'stock_code': str(self.stock_code),
            'stock_name': self.stock_name,
            'description': self.description,
            'rights_month': self.rights_month,
            'benefit_value': float(self.benefit_value) if self.benefit_value else None,
            'conditions': self.conditions,
            'updated_at': self.updated_at.isoformat() if self.updated_at else None,
        }
