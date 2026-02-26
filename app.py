from flask import Flask, render_template, request, jsonify
import sqlite3
import requests
from datetime import datetime
import joblib
import numpy as np

app = Flask(__name__)

# =====================================================
# LOAD AI MODEL
# =====================================================
model = joblib.load("health_model.pkl")
scaler = joblib.load("scaler.pkl")


# =====================================================
# DATABASE INITIALIZATION
# =====================================================
def init_db():

    conn = sqlite3.connect("database.db")
    cursor = conn.cursor()

    cursor.execute("""
    CREATE TABLE IF NOT EXISTS daily_activity(
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        steps INTEGER,
        sleep REAL,
        water REAL,
        stress INTEGER,
        heart_rate INTEGER,
        calories INTEGER,
        smoking TEXT,
        date TEXT
    )
    """)

    cursor.execute("""
    CREATE TABLE IF NOT EXISTS medical_profile(
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        age INTEGER,
        gender TEXT,
        height REAL,
        weight REAL,
        blood_group TEXT,
        diabetes TEXT,
        hypertension TEXT,
        heart_disease TEXT
    )
    """)

    conn.commit()
    conn.close()

init_db()


# =====================================================
# DATABASE HELPERS
# =====================================================
def get_latest_activity():

    conn = sqlite3.connect("database.db")
    cursor = conn.cursor()

    cursor.execute("""
    SELECT steps,sleep,water,stress,
           heart_rate,calories,smoking
    FROM daily_activity
    ORDER BY id DESC LIMIT 1
    """)

    row = cursor.fetchone()
    conn.close()

    if not row:
        return None

    return {
        "steps": row[0],
        "sleep": row[1],
        "water": row[2],
        "stress": row[3],
        "heart_rate": row[4],
        "calories": row[5],
        "smoking": row[6]
    }


def get_profile():

    conn = sqlite3.connect("database.db")
    cursor = conn.cursor()

    cursor.execute("""
    SELECT * FROM medical_profile
    ORDER BY id DESC LIMIT 1
    """)

    row = cursor.fetchone()
    conn.close()

    if not row:
        return None

    return {
        "age": row[1],
        "gender": row[2],
        "height": row[3],
        "weight": row[4],
        "blood_group": row[5],
        "diabetes": row[6],
        "hypertension": row[7],
        "heart_disease": row[8]
    }


# =====================================================
# BASIC HEALTH SCORE
# =====================================================
def calculate_health(activity):

    score = 50
    score += min(activity["steps"]/1000,10)
    score += activity["sleep"]*2
    score += activity["water"]*2
    score -= activity["stress"]*2

    if activity["smoking"] == "Yes":
        score -= 10

    score = max(0,min(100,round(score)))
    risk = 100-score

    return score, risk


# =====================================================
# AI HEALTH RISK ENGINE
# =====================================================
def predict_health_risk(activity, profile):

    if not activity or not profile:
        return 0

    bmi = profile["weight"] / (
        (profile["height"]/100)**2
    )

    features = np.array([[
        profile["age"],
        bmi,
        activity["steps"],
        activity["sleep"],
        activity["stress"],
        activity["heart_rate"]
    ]])

    scaled = scaler.transform(features)

    probability = model.predict_proba(
        scaled
    )[0][1]

    return round(probability*100,2)


# =====================================================
# ROUTES
# =====================================================

@app.route("/")
def login():
    return render_template("login.html")


# ---------------- DASHBOARD ----------------
@app.route("/dashboard")
def dashboard():

    activity = get_latest_activity()
    profile = get_profile()

    health_score = 0
    heart_risk = 0
    ai_risk = 0

    if activity:
        health_score, heart_risk = \
            calculate_health(activity)

    ai_risk = predict_health_risk(
        activity,
        profile
    )

    return render_template(
        "dashboard.html",
        health_score=health_score,
        heart_risk=heart_risk,
        ai_risk=ai_risk
    )


# ---------------- ACTIVITY ----------------
@app.route("/activity")
def activity():
    return render_template("activity.html")


@app.route("/save_activity", methods=["POST"])
def save_activity():

    data=request.json

    conn=sqlite3.connect("database.db")
    cursor=conn.cursor()

    cursor.execute("""
    INSERT INTO daily_activity
    (steps,sleep,water,stress,
     heart_rate,calories,smoking,date)
    VALUES(?,?,?,?,?,?,?,?)
    """,(
        data["steps"],
        data["sleep"],
        data["water"],
        data["stress"],
        data["heart_rate"],
        data["calories"],
        data["smoking"],
        datetime.now().strftime("%Y-%m-%d")
    ))

    conn.commit()
    conn.close()

    return jsonify({"status":"saved"})


# ---------------- DIGITAL TWIN ----------------
@app.route("/digital")
def digital():

    profile=get_profile()
    activity=get_latest_activity()

    bmi=None
    health_score=0

    if profile:
        h=profile["height"]/100
        bmi=round(profile["weight"]/(h*h),2)

    if activity:
        health_score,_=calculate_health(activity)

    return render_template(
        "digital_twin.html",
        profile=profile,
        bmi=bmi,
        health_score=health_score
    )


@app.route("/save_profile",methods=["POST"])
def save_profile():

    data=request.json

    conn=sqlite3.connect("database.db")
    cursor=conn.cursor()

    cursor.execute("DELETE FROM medical_profile")

    cursor.execute("""
    INSERT INTO medical_profile
    (age,gender,height,weight,
     blood_group,diabetes,
     hypertension,heart_disease)
    VALUES(?,?,?,?,?,?,?,?)
    """,(
        data["age"],
        data["gender"],
        data["height"],
        data["weight"],
        data["blood_group"],
        data["diabetes"],
        data["hypertension"],
        data["heart_disease"]
    ))

    conn.commit()
    conn.close()

    return jsonify({"status":"saved"})


# ---------------- AI API ----------------
@app.route("/predict_risk")
def predict_risk():

    activity=get_latest_activity()
    profile=get_profile()

    risk=predict_health_risk(
        activity,
        profile
    )

    return jsonify({"risk":risk})


# ---------------- INSIGHTS ----------------
@app.route("/insights")
def insights():

    activity=get_latest_activity()
    alerts=[]

    if activity:
        if activity["sleep"]<7:
            alerts.append("Sleep Deficiency")

        if activity["stress"]>6:
            alerts.append("High Stress")

        if activity["water"]<2:
            alerts.append("Low Hydration")

    return render_template(
        "insights.html",
        alerts=alerts
    )


# ---------------- HOSPITAL ----------------
@app.route("/hospital")
def hospital():
    return render_template("hospital.html")


@app.route("/get_hospitals",methods=["POST"])
def get_hospitals():

    data=request.json
    lat=data["lat"]
    lon=data["lon"]

    url="https://overpass-api.de/api/interpreter"

    query=f"""
    [out:json];
    node["amenity"="hospital"]
    (around:5000,{lat},{lon});
    out;
    """

    response=requests.post(url,data=query)
    results=response.json()

    hospitals=[]

    for place in results["elements"][:8]:
        hospitals.append({
            "name":
            place["tags"].get("name","Hospital"),
            "lat":place["lat"],
            "lon":place["lon"]
        })

    return jsonify({"hospitals":hospitals})


# =====================================================
# RUN
# =====================================================
if __name__=="__main__":
    app.run(debug=True)