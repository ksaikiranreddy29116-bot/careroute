import pandas as pd
from sklearn.model_selection import train_test_split
from sklearn.preprocessing import StandardScaler
from xgboost import XGBClassifier
import joblib

# ================= LOAD DATA =================
data = pd.read_csv("heart.csv")

# ================= CREATE CARE ROUTE FEATURES =================

data["bmi"] = 25
data["steps"] = 7000
data["sleep"] = 7
data["stress"] = 4

# SELECT ONLY FEATURES USED IN APP
X = data[[
    "age",
    "bmi",
    "steps",
    "sleep",
    "stress",
    "thalach"
]]

y = data["target"]

# ================= SCALE =================
scaler = StandardScaler()
X_scaled = scaler.fit_transform(X)

# ================= TRAIN =================
X_train,X_test,y_train,y_test = train_test_split(
    X_scaled,y,test_size=0.2,random_state=42
)

model = XGBClassifier()
model.fit(X_train,y_train)

# ================= SAVE =================
joblib.dump(model,"health_model.pkl")
joblib.dump(scaler,"scaler.pkl")

print("✅ CareRoute AI Model Trained")