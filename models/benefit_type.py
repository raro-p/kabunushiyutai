from extensions import db


class BenefitType(db.Model):
    """優待の種類（商品券、割引、食事など）"""
    __tablename__ = 'benefit_types'

    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(50), nullable=False, unique=True)

    benefits = db.relationship('Benefit', backref='benefit_type', lazy=True)

    def to_dict(self):
        return {
            'id': self.id,
            'name': self.name,
        }
