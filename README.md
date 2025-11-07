Food Ordering & Delivery System (Minimal)
========================================

This is a minimal full-stack Flask application implementing:
- User registration/login (customer, admin)
- Menu listing with add-to-cart feature (session-based)
- Checkout with simulated Razorpay payment
- Admin dashboard to manage menu items and orders
- Order status updates (Received -> Cooking -> Out for Delivery -> Delivered)
- SQLite database via SQLAlchemy
- Jinja2 templates for frontend

Run locally
-----------
1. Create virtualenv and install requirements:
   python -m venv venv
   source venv/bin/activate   # on Windows: venv\Scripts\activate
   pip install -r requirements.txt

2. (Optional) Create a .env file with:
   FLASK_APP=app.py
   FLASK_ENV=development
   SECRET_KEY=replace_with_secret

3. Initialize DB and run:
   python app.py
   # The server will run at http://127.0.0.1:5001

Notes
-----
- Payment is simulated in /checkout route; replace with Razorpay integration for real payments.
- For production, secure secrets and use HTTPS.
