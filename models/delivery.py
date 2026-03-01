from extensions import db


class Delivery(db.Model):
    """優待の到着状況"""
    __tablename__ = 'deliveries'

    id = db.Column(db.Integer, primary_key=True)
    benefit_id = db.Column(db.Integer, db.ForeignKey('benefits.id'), nullable=False)
    status = db.Column(db.String(20), nullable=False, default='pending')  # pending, expected, received
    received_date = db.Column(db.Date, nullable=True)
    expected_date = db.Column(db.Date, nullable=True)

    def to_dict(self):
        return {
            'id': self.id,
            'benefit_id': self.benefit_id,
            'status': self.status,
            'received_date': self.received_date.isoformat() if self.received_date else None,
            'expected_date': self.expected_date.isoformat() if self.expected_date else None,
        }
