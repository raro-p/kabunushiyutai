from datetime import datetime
from extensions import db


class Holding(db.Model):
    """保有銘柄"""
    __tablename__ = 'holdings'

    id = db.Column(db.Integer, primary_key=True)
    stock_code = db.Column(db.String(10), nullable=False)
    stock_name = db.Column(db.String(100), nullable=False)
    quantity = db.Column(db.Integer, nullable=False, default=0)
    acquisition_cost = db.Column(db.Numeric(12, 2), nullable=False, default=0)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    benefits = db.relationship('Benefit', backref='holding', lazy=True, cascade='all, delete-orphan')

    def to_dict(self):
        return {
            'id': self.id,
            'stock_code': str(self.stock_code),
            'stock_name': self.stock_name,
            'quantity': self.quantity,
            'acquisition_cost': float(self.acquisition_cost),
            'created_at': self.created_at.isoformat() if self.created_at else None,
        }
