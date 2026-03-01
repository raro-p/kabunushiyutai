from flask import Flask, jsonify, render_template, request, send_file
from flask_cors import CORS
from io import BytesIO

from config import Config
from models import db, Holding, Benefit, BenefitType, BenefitMaster, Delivery, UsageRecord


def create_app(config_class=Config):
    app = Flask(__name__)
    app.config.from_object(config_class)
    CORS(app)

    db.init_app(app)

    with app.app_context():
        db.create_all()
        _seed_benefit_types()
        _migrate_add_benefit_value()
        _migrate_add_benefits_scraped_at()
        _migrate_remove_benefits_scraped_at()

    @app.route('/')
    def index():
        return render_template('index.html')

    @app.route('/sw.js')
    def service_worker():
        return app.send_static_file('sw.js'), 200, {'Service-Worker-Allowed': '/'}

    @app.route('/icon/<int:size>')
    def icon(size):
        from PIL import Image
        img = Image.new('RGB', (size, size), color=(102, 126, 234))
        buf = BytesIO()
        img.save(buf, format='PNG')
        buf.seek(0)
        return send_file(buf, mimetype='image/png')

    # Master lookup (証券コードで銘柄名・優待一覧を取得)
    @app.route('/api/master/stock/<stock_code>', methods=['GET'])
    def get_master_stock(stock_code):
        rows = BenefitMaster.query.filter_by(stock_code=stock_code.strip()).all()
        if not rows:
            return jsonify({'found': False}), 404
        return jsonify({
            'found': True,
            'stock_code': rows[0].stock_code,
            'stock_name': rows[0].stock_name,
            'benefits': [r.to_dict() for r in rows],
        })

    # Holdings routes
    @app.route('/api/holdings', methods=['GET'])
    def get_holdings():
        holdings = Holding.query.order_by(Holding.created_at.desc()).all()
        return jsonify([h.to_dict() for h in holdings])

    @app.route('/api/holdings', methods=['POST'])
    def create_holding():
        data = request.get_json()
        stock_code = data.get('stock_code', '').strip()
        if not stock_code:
            return jsonify({'error': '証券コードは必須です'}), 400

        master_rows = BenefitMaster.query.filter_by(stock_code=stock_code).all()
        if master_rows:
            stock_name = master_rows[0].stock_name
        else:
            stock_name = data.get('stock_name', '').strip()
            if not stock_name:
                return jsonify({'error': 'マスタにない銘柄です。銘柄名を入力してください'}), 400

        holding = Holding(
            stock_code=stock_code,
            stock_name=stock_name,
            quantity=int(data.get('quantity', 0)),
            acquisition_cost=float(data.get('acquisition_cost', 0)),
        )
        db.session.add(holding)
        db.session.flush()

        for m in master_rows:
            benefit = Benefit(
                holding_id=holding.id,
                description=m.description,
                rights_month=m.rights_month,
                benefit_value=m.benefit_value,
                conditions=m.conditions,
            )
            db.session.add(benefit)
            db.session.flush()
            delivery = Delivery(benefit_id=benefit.id, status='pending')
            db.session.add(delivery)

        db.session.commit()
        return jsonify(holding.to_dict()), 201

    @app.route('/api/holdings/<int:id>', methods=['GET'])
    def get_holding(id):
        holding = Holding.query.get_or_404(id)
        return jsonify(holding.to_dict())

    @app.route('/api/holdings/<int:id>', methods=['PUT'])
    def update_holding(id):
        holding = Holding.query.get_or_404(id)
        data = request.get_json()
        holding.stock_code = data.get('stock_code', holding.stock_code)
        holding.stock_name = data.get('stock_name', holding.stock_name)
        holding.quantity = int(data.get('quantity', holding.quantity))
        holding.acquisition_cost = float(data.get('acquisition_cost', holding.acquisition_cost))
        db.session.commit()
        return jsonify(holding.to_dict())

    @app.route('/api/holdings/<int:id>', methods=['DELETE'])
    def delete_holding(id):
        holding = Holding.query.get_or_404(id)
        db.session.delete(holding)
        db.session.commit()
        return '', 204

    # Benefits routes
    @app.route('/api/benefits', methods=['GET'])
    def get_benefits():
        holding_id = request.args.get('holding_id', type=int)
        benefit_type_id = request.args.get('benefit_type_id', type=int)
        query = Benefit.query
        if holding_id:
            query = query.filter_by(holding_id=holding_id)
        if benefit_type_id:
            query = query.filter_by(benefit_type_id=benefit_type_id)
        benefits = query.order_by(Benefit.created_at.desc()).all()
        return jsonify([b.to_dict() for b in benefits])

    @app.route('/api/benefits', methods=['POST'])
    def create_benefit():
        data = request.get_json()
        benefit = Benefit(
            holding_id=int(data['holding_id']),
            benefit_type_id=data.get('benefit_type_id'),
            description=data.get('description', '').strip(),
            rights_month=data.get('rights_month'),
            conditions=data.get('conditions', '').strip() or None,
            benefit_value=float(data['benefit_value']) if data.get('benefit_value') else None,
            expiry_date=_parse_date(data.get('expiry_date')),
            reminder_date=_parse_date(data.get('reminder_date')),
        )
        db.session.add(benefit)
        db.session.commit()
        # Create default delivery record
        delivery = Delivery(benefit_id=benefit.id, status='pending')
        db.session.add(delivery)
        db.session.commit()
        return jsonify(benefit.to_dict()), 201

    @app.route('/api/benefits/<int:id>', methods=['GET'])
    def get_benefit(id):
        benefit = Benefit.query.get_or_404(id)
        return jsonify(benefit.to_dict())

    @app.route('/api/benefits/<int:id>', methods=['PUT'])
    def update_benefit(id):
        benefit = Benefit.query.get_or_404(id)
        data = request.get_json()
        benefit.benefit_type_id = data.get('benefit_type_id', benefit.benefit_type_id)
        benefit.description = data.get('description', benefit.description)
        benefit.rights_month = data.get('rights_month', benefit.rights_month)
        benefit.conditions = data.get('conditions', benefit.conditions) or None
        if 'benefit_value' in data:
            benefit.benefit_value = float(data['benefit_value']) if data.get('benefit_value') else None
        if 'expiry_date' in data:
            benefit.expiry_date = _parse_date(data['expiry_date'])
        if 'reminder_date' in data:
            benefit.reminder_date = _parse_date(data['reminder_date'])
        db.session.commit()
        return jsonify(benefit.to_dict())

    @app.route('/api/benefits/<int:id>', methods=['DELETE'])
    def delete_benefit(id):
        benefit = Benefit.query.get_or_404(id)
        db.session.delete(benefit)
        db.session.commit()
        return '', 204

    # Delivery routes
    @app.route('/api/benefits/<int:benefit_id>/delivery', methods=['PUT'])
    def update_delivery(benefit_id):
        benefit = Benefit.query.get_or_404(benefit_id)
        data = request.get_json()
        delivery = benefit.deliveries[0] if benefit.deliveries else Delivery(benefit_id=benefit.id)
        if not benefit.deliveries:
            db.session.add(delivery)
        delivery.status = data.get('status', delivery.status)
        delivery.received_date = _parse_date(data.get('received_date')) or delivery.received_date
        delivery.expected_date = _parse_date(data.get('expected_date')) or delivery.expected_date
        db.session.commit()
        return jsonify(delivery.to_dict())

    # Usage records routes
    @app.route('/api/benefits/<int:benefit_id>/usage', methods=['GET'])
    def get_usage_records(benefit_id):
        records = UsageRecord.query.filter_by(benefit_id=benefit_id).all()
        return jsonify([r.to_dict() for r in records])

    @app.route('/api/benefits/<int:benefit_id>/usage', methods=['POST'])
    def create_usage_record(benefit_id):
        Benefit.query.get_or_404(benefit_id)
        data = request.get_json()
        record = UsageRecord(
            benefit_id=benefit_id,
            memo=data.get('memo', '').strip() or None,
            used_date=_parse_date(data.get('used_date')),
        )
        db.session.add(record)
        db.session.commit()
        return jsonify(record.to_dict()), 201

    # Benefit types
    @app.route('/api/benefit-types', methods=['GET'])
    def get_benefit_types():
        types = BenefitType.query.all()
        return jsonify([t.to_dict() for t in types])

    # Reminders (for PWA notification)
    @app.route('/api/reminders', methods=['GET'])
    def get_reminders():
        from datetime import date
        today = date.today()
        benefits = Benefit.query.filter(
            Benefit.reminder_date <= today,
            Benefit.expiry_date >= today
        ).all()
        return jsonify([b.to_dict() for b in benefits])

    # Share: 優待の共有用データ取得（簡易版。認証なしのため機密情報は含めない）
    @app.route('/api/benefits/<int:id>/share', methods=['GET'])
    def get_share_data(id):
        benefit = Benefit.query.get_or_404(id)
        d = benefit.to_dict()
        return jsonify({
            'stock_name': d['holding']['stock_name'] if d.get('holding') else None,
            'description': d.get('description'),
            'expiry_date': d.get('expiry_date'),
        })

    # Calendar data
    @app.route('/api/calendar', methods=['GET'])
    def get_calendar():
        year = request.args.get('year', type=int)
        if not year:
            from datetime import datetime
            year = datetime.now().year
        benefits = Benefit.query.all()
        events = []
        for b in benefits:
            if b.expiry_date and b.expiry_date.year == year:
                events.append({
                    'id': b.id,
                    'title': f"{b.holding.stock_name}: {b.description[:30]}...",
                    'date': b.expiry_date.isoformat(),
                    'type': 'expiry',
                    'benefit': b.to_dict(),
                })
            if b.rights_month:
                events.append({
                    'id': f"r-{b.id}",
                    'title': f"{b.holding.stock_name}: 権利確定",
                    'date': f"{year}-{b.rights_month:02d}-01",
                    'type': 'rights',
                    'benefit': b.to_dict(),
                })
            if b.deliveries and b.deliveries[0].expected_date and b.deliveries[0].expected_date.year == year:
                d = b.deliveries[0]
                events.append({
                    'id': f"d-{b.id}",
                    'title': f"{b.holding.stock_name}: 到着予定",
                    'date': d.expected_date.isoformat(),
                    'type': 'delivery',
                    'benefit': b.to_dict(),
                })
        return jsonify(events)

    return app


def _parse_date(value):
    if not value:
        return None
    from datetime import datetime
    if isinstance(value, str):
        try:
            return datetime.strptime(value[:10], '%Y-%m-%d').date()
        except ValueError:
            return None
    return value


def _migrate_add_benefit_value():
    """benefit_value カラムがなければ追加"""
    from sqlalchemy import text
    try:
        with db.engine.connect() as conn:
            conn.execute(text("SELECT benefit_value FROM benefits LIMIT 1"))
            conn.commit()
    except Exception:
        try:
            with db.engine.connect() as conn:
                conn.execute(text("ALTER TABLE benefits ADD COLUMN benefit_value NUMERIC(10,2)"))
                conn.commit()
        except Exception:
            pass


def _migrate_add_benefits_scraped_at():
    """benefits_scraped_at カラムがなければ追加（後続マイグレーションで削除）"""
    pass


def _migrate_remove_benefits_scraped_at():
    """benefits_scraped_at カラムを削除（SQLite 3.35+ で DROP COLUMN 対応）"""
    from sqlalchemy import text
    try:
        with db.engine.connect() as conn:
            conn.execute(text("ALTER TABLE holdings DROP COLUMN benefits_scraped_at"))
            conn.commit()
    except Exception:
        pass


def _seed_benefit_types():
    defaults = ['商品券', '割引券', '食事', '飲料', 'その他']
    for name in defaults:
        if not BenefitType.query.filter_by(name=name).first():
            db.session.add(BenefitType(name=name))
    db.session.commit()


app = create_app()

if __name__ == '__main__':
    app.run(debug=True, host='0.0.0.0', port=5000)
