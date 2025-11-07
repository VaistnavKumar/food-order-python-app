import os
from flask import Flask, render_template, request, redirect, url_for, flash, session, jsonify
from flask_sqlalchemy import SQLAlchemy
from werkzeug.security import generate_password_hash, check_password_hash
from datetime import datetime
from flask_login import LoginManager, UserMixin, login_user, login_required, logout_user, current_user
from flask_cors import CORS

app = Flask(__name__)
CORS(app)
app.config['SECRET_KEY'] = os.getenv('SECRET_KEY','devkey_food')
app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///food.db'
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False

db = SQLAlchemy(app)
login_manager = LoginManager(app)
login_manager.login_view = 'login'

# Models
class User(UserMixin, db.Model):
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(120))
    email = db.Column(db.String(120), unique=True, nullable=False)
    password_hash = db.Column(db.String(200))
    role = db.Column(db.String(20), default='customer')  # customer or admin

class MenuItem(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(200))
    price = db.Column(db.Float)
    description = db.Column(db.String(400))
    category = db.Column(db.String(120))

class Order(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('user.id'))
    status = db.Column(db.String(50), default='Received')
    total = db.Column(db.Float, default=0.0)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

class OrderItem(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    order_id = db.Column(db.Integer, db.ForeignKey('order.id'))
    menu_item_id = db.Column(db.Integer, db.ForeignKey('menu_item.id'))
    quantity = db.Column(db.Integer, default=1)

@login_manager.user_loader
def load_user(user_id):
    return User.query.get(int(user_id))

@app.before_first_request
def create_tables():
    db.create_all()
    # create default admin and some items
    admin = User.query.filter_by(email='admin@food.com').first()
    if not admin:
        admin = User(name='Admin', email='admin@food.com', role='admin', password_hash=generate_password_hash('admin123'))
        db.session.add(admin)
        db.session.commit()
    if MenuItem.query.count()==0:
        items = [
            MenuItem(name='Margherita Pizza', price=299, description='Classic cheese pizza', category='Pizza'),
            MenuItem(name='Veg Burger', price=149, description='Veg burger with fries', category='Burger'),
            MenuItem(name='Paneer Momo', price=199, description='Steamed paneer momos', category='Momos'),
        ]
        db.session.bulk_save_objects(items)
        db.session.commit()

# Routes
@app.route('/')
def index():
    items = MenuItem.query.all()
    return render_template('index.html', items=items)

@app.route('/register', methods=['GET','POST'])
def register():
    if request.method=='POST':
        name = request.form['name']
        email = request.form['email']
        password = request.form['password']
        if User.query.filter_by(email=email).first():
            flash('Email already registered', 'danger')
            return redirect(url_for('register'))
        u = User(name=name, email=email, password_hash=generate_password_hash(password))
        db.session.add(u)
        db.session.commit()
        flash('Registered. Please login.', 'success')
        return redirect(url_for('login'))
    return render_template('register.html')

@app.route('/login', methods=['GET','POST'])
def login():
    if request.method=='POST':
        email = request.form['email']
        password = request.form['password']
        u = User.query.filter_by(email=email).first()
        if not u or not check_password_hash(u.password_hash, password):
            flash('Invalid credentials', 'danger')
            return redirect(url_for('login'))
        login_user(u)
        flash('Logged in', 'success')
        return redirect(url_for('index'))
    return render_template('login.html')

@app.route('/logout')
@login_required
def logout():
    logout_user()
    flash('Logged out', 'info')
    return redirect(url_for('index'))

# Cart management (session-based)
def _get_cart():
    return session.get('cart', {})

def _save_cart(cart):
    session['cart'] = cart
    session.modified = True

@app.route('/add_to_cart/<int:item_id>')
def add_to_cart(item_id):
    cart = _get_cart()
    cart[str(item_id)] = cart.get(str(item_id), 0) + 1
    _save_cart(cart)
    flash('Added to cart', 'success')
    return redirect(url_for('index'))

@app.route('/cart')
def cart():
    cart = _get_cart()
    items = []
    total = 0
    for item_id, qty in cart.items():
        mi = MenuItem.query.get(int(item_id))
        if mi:
            items.append({'item':mi, 'qty':qty, 'subtotal': mi.price*qty})
            total += mi.price*qty
    return render_template('cart.html', items=items, total=total)

@app.route('/remove_from_cart/<int:item_id>')
def remove_from_cart(item_id):
    cart = _get_cart()
    if str(item_id) in cart:
        del cart[str(item_id)]
        _save_cart(cart)
        flash('Removed from cart', 'info')
    return redirect(url_for('cart'))

@app.route('/checkout', methods=['GET','POST'])
@login_required
def checkout():
    cart = _get_cart()
    if not cart:
        flash('Cart is empty', 'danger')
        return redirect(url_for('index'))
    items = []
    total = 0
    for item_id, qty in cart.items():
        mi = MenuItem.query.get(int(item_id))
        if mi:
            items.append({'item':mi, 'qty':qty})
            total += mi.price*qty
    if request.method=='POST':
        # Simulate payment success and create order
        order = Order(user_id=current_user.id, status='Paid', total=total)
        db.session.add(order)
        db.session.commit()
        for entry in items:
            oi = OrderItem(order_id=order.id, menu_item_id=entry['item'].id, quantity=entry['qty'])
            db.session.add(oi)
        db.session.commit()
        session.pop('cart', None)
        flash('Order placed successfully (simulated payment).', 'success')
        return redirect(url_for('order_status', order_id=order.id))
    return render_template('checkout.html', items=items, total=total)

@app.route('/order_status/<int:order_id>')
@login_required
def order_status(order_id):
    order = Order.query.get_or_404(order_id)
    items = []
    for oi in OrderItem.query.filter_by(order_id=order.id).all():
        mi = MenuItem.query.get(oi.menu_item_id)
        items.append({'item':mi, 'qty':oi.quantity})
    return render_template('order_status.html', order=order, items=items)

# Admin routes
@app.route('/admin')
@login_required
def admin_dashboard():
    if current_user.role!='admin':
        flash('Unauthorized', 'danger')
        return redirect(url_for('index'))
    items = MenuItem.query.all()
    orders = Order.query.order_by(Order.created_at.desc()).all()
    return render_template('admin_dashboard.html', items=items, orders=orders)

@app.route('/admin/add_item', methods=['GET','POST'])
@login_required
def admin_add_item():
    if current_user.role!='admin':
        flash('Unauthorized', 'danger')
        return redirect(url_for('index'))
    if request.method=='POST':
        name = request.form['name']
        price = float(request.form['price'])
        desc = request.form['description']
        cat = request.form['category']
        mi = MenuItem(name=name, price=price, description=desc, category=cat)
        db.session.add(mi)
        db.session.commit()
        flash('Item added', 'success')
        return redirect(url_for('admin_dashboard'))
    return render_template('admin_add_item.html')

@app.route('/admin/update_order/<int:order_id>/<string:status>')
@login_required
def admin_update_order(order_id, status):
    if current_user.role!='admin':
        flash('Unauthorized', 'danger')
        return redirect(url_for('index'))
    order = Order.query.get_or_404(order_id)
    order.status = status
    db.session.commit()
    flash('Order status updated', 'info')
    return redirect(url_for('admin_dashboard'))

# API endpoints (JSON)
@app.route('/api/menu')
def api_menu():
    items = MenuItem.query.all()
    data = [{'id':i.id,'name':i.name,'price':i.price,'description':i.description} for i in items]
    return jsonify(data)

if __name__=='__main__':
    app.run(port=5001, debug=True)
