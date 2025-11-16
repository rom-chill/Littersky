from flask import Flask, request, jsonify, render_template, redirect, session, url_for
from flask_sqlalchemy import SQLAlchemy
from flask_bcrypt import Bcrypt
from flask_cors import CORS
from google.cloud import bigquery
import jwt, datetime

app = Flask(__name__)
CORS(app)

# Konfigurasi dasar
app.config['SECRET_KEY'] = 'supersecret'
app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///users.db'

db = SQLAlchemy(app)
bcrypt = Bcrypt(app)

# ============================
#  BIGQUERY CLIENT
# ============================

# GANTI ini dengan nama file JSON kamu
BIGQUERY_KEY_PATH = "marinedebris-478400-4a76922a2fe0.json"

client = bigquery.Client.from_service_account_json(BIGQUERY_KEY_PATH)


# ============================
#  MODELS
# ============================

class User(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    email = db.Column(db.String(120), unique=True, nullable=False)
    password = db.Column(db.String(200), nullable=False)
    role = db.Column(db.String(20), default="researcher")
    verified = db.Column(db.Boolean, default=False)


class Report(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(120), nullable=False)
    email = db.Column(db.String(120), nullable=False)
    message = db.Column(db.Text, nullable=False)
    lat = db.Column(db.String(50), nullable=True)
    lon = db.Column(db.String(50), nullable=True)
    status = db.Column(db.String(20), default="open")


class News(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    title = db.Column(db.String(200), nullable=False)
    content = db.Column(db.Text, nullable=False)
    date = db.Column(db.DateTime, default=datetime.datetime.utcnow)
    author = db.Column(db.String(120), nullable=True)
    source_url = db.Column(db.String(300), nullable=True)


with app.app_context():
    db.create_all()


# ============================
#  AUTH
# ============================

@app.route('/signup', methods=['POST'])
def signup():
    data = request.json
    hashed_pw = bcrypt.generate_password_hash(data['password']).decode('utf-8')
    new_user = User(email=data['email'], password=hashed_pw)
    db.session.add(new_user)
    db.session.commit()
    return jsonify({"message": "User created!"})


@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        data = request.form
        user = User.query.filter_by(email=data['email']).first()
        if user and bcrypt.check_password_hash(user.password, data['password']):
            session['user_id'] = user.id
            session['role'] = user.role
            session['verified'] = user.verified
            return redirect('/dashboard-admin')
        else:
            return render_template('login.html', error="Email atau password salah")
    return render_template('login.html')


@app.route('/dashboard-admin')
def dashboard_admin():
    if 'user_id' not in session:
        return redirect('/login')
    if session.get('role') != 'admin':
        return "Akses ditolak: hanya admin yang bisa mengakses halaman ini", 403
    return render_template('dashboard-admin.html')


@app.route('/logout')
def logout():
    session.clear()
    return redirect('/login')


# ============================
#  BIGQUERY API ENDPOINT
# ============================

@app.route('/bigquery-data')
def get_bigquery_data():
    client = bigquery.Client.from_service_account_json("marinedebris-478400-4a76922a2fe0.json")
    query = """
        SELECT *
        FROM `project.dataset.table`
        LIMIT 100
    """
    results = client.query(query).result()
    data = [dict(row) for row in results]
    return jsonify(data)

# ============================
#  RUN APP
# ============================

if __name__ == '__main__':
    app.run(debug=True, port=5000)
