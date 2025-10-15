from flask import Flask, render_template, request, redirect, session
from pymongo import MongoClient
from flask_bcrypt import Bcrypt

app = Flask(__name__)
app.secret_key = "supersecretkey"
bcrypt = Bcrypt(app)

# MongoDB connection
client = MongoClient("mongodb+srv://diet_user:apsara05@cluster0.tres8vn.mongodb.net/")
db = client['diet_fitness_db']
users_col = db['users']
records_col = db['records']
@app.route('/testdb')
def testdb():
    try:
        db.command("ping")
        return "✅ Database connection successful!"
    except Exception as e:
        return f"❌ Error: {e}"

@app.route('/')
def home():
    if "user" in session:
        return redirect('/dashboard')
    return render_template('login.html')

# ------------------ SIGNUP ------------------
@app.route('/signup', methods=['GET', 'POST'])
def signup():
    if request.method == 'POST':
        name = request.form['name']
        email = request.form['email']
        password = request.form['password']

        existing_user = users_col.find_one({"email": email})
        if existing_user:
            return "Email already registered! Try logging in."

        hashed_pw = bcrypt.generate_password_hash(password).decode('utf-8')
        users_col.insert_one({"name": name, "email": email, "password": hashed_pw})
        return redirect('/')
    return render_template('signup.html')

# ------------------ LOGIN ------------------
@app.route('/login', methods=['POST'])
def login():
    email = request.form['email']
    password = request.form['password']
    user = users_col.find_one({"email": email})
    if user and bcrypt.check_password_hash(user['password'], password):
        session['user'] = user['email']
        return redirect('/dashboard')
    else:
        return "Invalid credentials! Please try again."

# ------------------ DASHBOARD ------------------
@app.route('/dashboard')
def dashboard():
    if "user" not in session:
        return redirect('/')
    return render_template('index.html')

# ------------------ RECOMMENDATION ------------------
@app.route('/recommend', methods=['POST'])
def recommend():
    if "user" not in session:
        return redirect('/')
    email = session['user']

    age = int(request.form['age'])
    gender = request.form['gender']
    height = float(request.form['height'])
    weight = float(request.form['weight'])
    goal = request.form['goal']

    bmi = round(weight / ((height / 100) ** 2), 2)

    if gender == 'Male':
        calories = 66 + (13.7 * weight) + (5 * height) - (6.8 * age)
    else:
        calories = 655 + (9.6 * weight) + (1.8 * height) - (4.7 * age)

    if goal == "lose":
        calories -= 500
    elif goal == "gain":
        calories += 500

    if bmi < 18.5:
        diet = "High protein diet with more calories (nuts, eggs, milk, chicken, rice)"
        fitness = "Light weight training and yoga"
    elif 18.5 <= bmi < 25:
        diet = "Balanced diet (fruits, veggies, lean meat, whole grains)"
        fitness = "Cardio 3x/week + strength training 3x/week"
    else:
        diet = "Low carb diet, avoid sugar and fried food"
        fitness = "Daily walking + HIIT or swimming"

    # Store record
    records_col.insert_one({
        "email": email, "age": age, "gender": gender,
        "height": height, "weight": weight, "goal": goal,
        "bmi": bmi, "calories": calories
    })

    return render_template('result.html',
                           bmi=bmi, calories=round(calories, 2),
                           diet=diet, fitness=fitness)

# ------------------ HISTORY ------------------
@app.route('/history')
def history():
    if "user" not in session:
        return redirect('/')
    email = session['user']
    history_data = list(records_col.find({"email": email}))
    return render_template('history.html', history=history_data)

# ------------------ LOGOUT ------------------
@app.route('/logout')
def logout():
    session.pop('user', None)
    return redirect('/')

if __name__ == '__main__':
    app.run(host='0.0.0.0', port=5000)

