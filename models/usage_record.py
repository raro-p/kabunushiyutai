from extensions import db


class UsageRecord(db.Model):
    """優待の利用記録・メモ"""
    __tablename__ = 'usage_records'

    id = db.Column(db.Integer, primary_key=True)
    benefit_id = db.Column(db.Integer, db.ForeignKey('benefits.id'), nullable=False)
    memo = db.Column(db.Text, nullable=True)
    used_date = db.Column(db.Date, nullable=True)

    def to_dict(self):
        return {
            'id': self.id,
            'benefit_id': self.benefit_id,
            'memo': self.memo,
            'used_date': self.used_date.isoformat() if self.used_date else None,
        }
