from flask import Flask, render_template, request, redirect, session
from flask_sqlalchemy import SQLAlchemy
import random
from flask import make_response
from reportlab.pdfgen import canvas
from io import BytesIO
import csv

app = Flask(__name__)
app.secret_key = "quiz123"

# Database config
app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///database.db'
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False

db = SQLAlchemy(app)

# ---------------- MODELS ----------------

class User(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100))
    email = db.Column(db.String(100), unique=True)
    password = db.Column(db.String(100))


class Question(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    question = db.Column(db.String(200))
    option1 = db.Column(db.String(100))
    option2 = db.Column(db.String(100))
    option3 = db.Column(db.String(100))
    option4 = db.Column(db.String(100))
    answer = db.Column(db.String(100))


# ---------------- HOME ----------------

@app.route('/')
def home():
    return redirect('/login')


# ---------------- REGISTER ----------------

@app.route('/register', methods=['GET', 'POST'])
def register():
    if request.method == 'POST':
        user = User(
            name=request.form['name'],
            email=request.form['email'],
            password=request.form['password']
        )
        db.session.add(user)
        db.session.commit()
        return redirect('/login')

    return render_template('register.html')


# ---------------- LOGIN ----------------

@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':

        user = User.query.filter_by(
            email=request.form['email'],
            password=request.form['password']
        ).first()

        if user:
            session['user'] = user.name
            return redirect('/dashboard')
        else:
            return "Invalid login ❌"

    return render_template('login.html')


# ---------------- DASHBOARD ----------------

@app.route('/dashboard')
def dashboard():
    if 'user' in session:
        return render_template('dashboard.html', user=session['user'])
    return redirect('/login')


# ---------------- QUIZ ----------------

@app.route('/quiz')
def quiz():
    if 'user' not in session:
        return redirect('/login')

    questions = Question.query.all()
    random.shuffle(questions)
    return render_template('quiz.html', questions=questions)


# ---------------- SUBMIT QUIZ ----------------

@app.route('/submit', methods=['POST'])
def submit():
    score = 0
    questions = Question.query.all()

    for q in questions:
        selected = request.form.get(str(q.id))
        if selected == q.answer:
            score += 1

    return render_template('result.html', score=score, total=len(questions))


# ---------------- LOGOUT USER ----------------

@app.route('/logout')
def logout():
    session.pop('user', None)
    return redirect('/login')


#----------add user by csv file-------------#
@app.route('/upload-users')
def upload_users():
    with open('users.csv', newline='') as file:
        reader = csv.DictReader(file)

        for row in reader:
            user = User(
                name=row['name'],
                email=row['email'],
                password=row['password']
            )
            db.session.add(user)

    db.session.commit()
    return "Users uploaded ✔"

# ---------------- ADMIN LOGIN ----------------

@app.route('/admin', methods=['GET', 'POST'])
def admin():
    if request.method == 'POST':

        print(request.form)  # 👈 DEBUG (check input)

        username = request.form.get('username')
        password = request.form.get('password')

        print("USERNAME:", username)
        print("PASSWORD:", password)

        if username == 'admin' and password == 'admin123':
            session['admin'] = True
            return redirect('/admin-dashboard')

        return "Invalid admin login ❌"

    return render_template('admin_login.html')


# ---------------- ADMIN DASHBOARD ----------------

@app.route('/admin-dashboard')
def admin_dashboard():
    if 'admin' not in session:
        return redirect('/admin')

    questions = Question.query.all()
    return render_template('admin_dashboard.html', questions=questions)


# ---------------- ADD QUESTION ----------------

@app.route('/add-question', methods=['POST'])
def add_question():
    if 'admin' not in session:
        return redirect('/admin')

    q = Question(
        question=request.form['question'],
        option1=request.form['option1'],
        option2=request.form['option2'],
        option3=request.form['option3'],
        option4=request.form['option4'],
        answer=request.form['answer']
    )

    db.session.add(q)
    db.session.commit()

    return redirect('/admin-dashboard')


# ---------------- DELETE QUESTION ----------------

@app.route('/delete-question/<int:id>')
def delete_question(id):
    if 'admin' not in session:
        return redirect('/admin')

    q = Question.query.get(id)
    db.session.delete(q)
    db.session.commit()

    return redirect('/admin-dashboard')

# ---------------- ADMIN view questions ----------------
@app.route('/view-questions')
def view_questions():
    if 'admin' not in session:
        return redirect('/admin')

    questions = Question.query.all()
    return render_template('view_questions.html', questions=questions)

from flask import make_response
from reportlab.pdfgen import canvas
from io import BytesIO

@app.route('/download-result/<int:score>/<int:total>')
def download_result(score, total):

    buffer = BytesIO()
    pdf = canvas.Canvas(buffer)

    pdf.setFont("Helvetica-Bold", 16)
    pdf.drawString(200, 800, "Quiz Result")

    pdf.setFont("Helvetica", 12)
    pdf.drawString(100, 750, f"Score: {score} / {total}")

    percent = (score / total) * 100
    pdf.drawString(100, 730, f"Percentage: {percent:.2f}%")

    if percent >= 50:
        pdf.drawString(100, 700, "Status: PASS")
    else:
        pdf.drawString(100, 700, "Status: FAIL")

    pdf.save()

    buffer.seek(0)

    response = make_response(buffer.read())
    response.headers['Content-Type'] = 'application/pdf'
    response.headers['Content-Disposition'] = 'attachment; filename=result.pdf'

    return response

# ---------------- ADMIN view-user ----------------
@app.route('/view-users')
def view_users():
    if 'admin' not in session:
        return redirect('/admin')

    users = User.query.all()
    return render_template('view_users.html', users=users)

# ---------------- ADMIN LOGOUT ----------------

@app.route('/admin-logout')
def admin_logout():
    session.pop('admin', None)
    return redirect('/admin')


# ---------------- CREATE DB + RUN ----------------

if __name__ == '__main__':
    with app.app_context():
        db.create_all()

    app.run(host='0.0.0.0', port=5000, debug=True)