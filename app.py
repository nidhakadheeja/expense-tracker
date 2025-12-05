from flask import Flask, render_template, request, redirect, url_for, session, jsonify
from pymongo import MongoClient
from bson.objectid import ObjectId

app = Flask(__name__)
app.secret_key = "your_secret_key"

# MongoDB
client = MongoClient("mongodb+srv://nidhakadheeja:sJw33SO3DkYGvS39@cluster0.uggcaq8.mongodb.net/?appName=Cluster0")
db = client["expense_tracker"]
users = db["users"]
expenses = db["expenses"]
budget_col = db["budget"]

# ---------------- Landing Page ----------------
@app.route('/')
def landing():
    return render_template('landing.html')


# ---------------- Register ----------------
@app.route('/register', methods=['GET','POST'])
def register():
    if request.method == 'POST':
        email = request.form['email']
        password = request.form['password']
        if users.find_one({'email': email}):
            return "User exists. Try login."
        users.insert_one({'email': email, 'password': password})
        session['user'] = email
        return redirect(url_for('set_budget'))
    return render_template('register.html')


# ---------------- Login ----------------
@app.route('/login', methods=['GET','POST'])
def login():
    if request.method == 'POST':
        email = request.form['email']
        password = request.form['password']
        user = users.find_one({'email': email})
        if user and user['password'] == password:
            session['user'] = email
            return redirect(url_for('set_budget'))
        else:
            return "Invalid credentials"
    return render_template('login.html')


# ---------------- Set Budget ----------------
@app.route('/set_budget', methods=['GET','POST'])
def set_budget():
    if 'user' not in session:
        return redirect(url_for('login'))
    if request.method == 'POST':
        amount = float(request.form['budget'])
        budget_col.update_one({'user': session['user']}, {'$set': {'amount': amount}}, upsert=True)
        return redirect(url_for('dashboard'))
    return render_template('set_budget.html')


# ---------------- Dashboard / Expense ----------------
@app.route('/dashboard', methods=['GET', 'POST'])
def dashboard():
    if 'user' not in session:
        return redirect(url_for('login'))

    user_email = session['user']

    if request.method == 'POST':
        category = request.form.get('category')
        custom_category = request.form.get('custom_category')
        if custom_category:
            category = custom_category
        amount = float(request.form.get('amount',0))
        if amount > 0:
            expenses.insert_one({'user': user_email, 'category': category, 'amount': amount})
        return redirect(url_for('dashboard'))

    # Fetch user expenses
    user_expenses = list(expenses.find({'user': user_email}))

    # Pie chart data
    chart_data = {}
    total_spent = 0
    for exp in user_expenses:
        cat = exp['category']
        chart_data[cat] = chart_data.get(cat,0) + exp['amount']
        total_spent += exp['amount']
    top_category = max(chart_data, key=chart_data.get) if chart_data else None

    # Budget
    budget_doc = budget_col.find_one({'user': user_email})
    budget_amount = budget_doc['amount'] if budget_doc else None
    remaining_budget = budget_amount - total_spent if budget_amount else None
    budget_exceeded = remaining_budget < 0 if remaining_budget is not None else False

    # Unique categories for dropdown suggestions
    categories = list(set([exp['category'] for exp in user_expenses]))

    return render_template('dashboard.html',
                           expenses=user_expenses,
                           chart_data=chart_data,
                           total_spent=total_spent,
                           top_category=top_category,
                           budget=budget_amount,
                           remaining_budget=remaining_budget,
                           budget_exceeded=budget_exceeded,
                           categories=categories)


# ---------------- Delete Expense ----------------
@app.route('/delete/<id>', methods=['POST'])
def delete_expense(id):
    if 'user' not in session:
        return redirect(url_for('login'))
    expenses.delete_one({'_id': ObjectId(id)})
    return redirect(url_for('dashboard'))


# ---------------- Logout ----------------
@app.route('/logout')
def logout():
    session.pop('user', None)
    return redirect(url_for('landing'))


if __name__ == '__main__':
    app.run(debug=True)
