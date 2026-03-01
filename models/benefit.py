from datetime import datetime, date
from extensions import db


class Benefit(db.Model):
    """株主優待情報"""
    __tablename__ = 'benefits'

    id = db.Column(db.Integer, primary_key=True)
    holding_id = db.Column(db.Integer, db.ForeignKey('holdings.id'), nullable=False)
    benefit_type_id = db.Column(db.Integer, db.ForeignKey('benefit_types.id'), nullable=True)
    description = db.Column(db.Text, nullable=False)
    rights_month = db.Column(db.Integer, nullable=True)  # 権利確定月 (1-12)
    conditions = db.Column(db.Text, nullable=True)  # 保有株数などの条件
    benefit_value = db.Column(db.Numeric(10, 2), nullable=True)  # 優待の金銭的価値（円）利回り計算用
    expiry_date = db.Column(db.Date, nullable=True)  # 利用期限
    reminder_date = db.Column(db.Date, nullable=True)  # リマインド日
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    deliveries = db.relationship('Delivery', backref='benefit', lazy=True, cascade='all, delete-orphan')
    usage_records = db.relationship('UsageRecord', backref='benefit', lazy=True, cascade='all, delete-orphan')

    def to_dict(self):
        return {
            'id': self.id,
            'holding_id': self.holding_id,
            'benefit_type_id': self.benefit_type_id,
            'description': self.description,
            'rights_month': self.rights_month,
            'conditions': self.conditions,
            'benefit_value': float(self.benefit_value) if self.benefit_value else None,
            'expiry_date': self.expiry_date.isoformat() if self.expiry_date else None,
            'reminder_date': self.reminder_date.isoformat() if self.reminder_date else None,
            'created_at': self.created_at.isoformat() if self.created_at else None,
            'holding': self.holding.to_dict() if self.holding else None,
            'benefit_type': self.benefit_type.to_dict() if self.benefit_type else None,
            'delivery': self.deliveries[0].to_dict() if self.deliveries else None,
        }
