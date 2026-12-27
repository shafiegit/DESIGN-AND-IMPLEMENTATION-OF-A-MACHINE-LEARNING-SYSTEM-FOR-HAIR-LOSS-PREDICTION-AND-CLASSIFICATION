import os
import pandas as pd
import joblib

from sklearn.model_selection import train_test_split
from sklearn.preprocessing import LabelEncoder
from sklearn.ensemble import RandomForestClassifier
from sklearn.metrics import (
    accuracy_score,
    classification_report,
    confusion_matrix
)

# Create folders

os.makedirs("saved_models/rf", exist_ok=True)
os.makedirs("results/rf", exist_ok=True)

# Load dataset

df = pd.read_csv(
    "dataset/structured_data/hair_loss_lifestyle_dataset.csv"
)

print(df.head())

# Encode categorical columns

encoders = {}

categorical_cols = [
    "gender",
    "stress_level",
    "smoking",
    "family_history",
    "diet_quality"
]

for col in categorical_cols:
    le = LabelEncoder()
    df[col] = le.fit_transform(df[col])
    encoders[col] = le

# Encode target

target_encoder = LabelEncoder()
df["risk_level"] = target_encoder.fit_transform(df["risk_level"])

# Features and target

X = df.drop("risk_level", axis=1)
y = df["risk_level"]

# Split dataset

X_train, X_test, y_train, y_test = train_test_split(
    X,
    y,
    test_size=0.2,
    random_state=42,
    stratify=y
)

# Random Forest

model = RandomForestClassifier(
    n_estimators=200,
    random_state=42
)

model.fit(X_train, y_train)

# Predictions

y_pred = model.predict(X_test)

# Accuracy

accuracy = accuracy_score(y_test, y_pred)

print("\n====================")
print("RF Accuracy:", accuracy)
print("====================\n")

# Report

report = classification_report(
    y_test,
    y_pred,
    target_names=target_encoder.classes_
)

print(report)

# Save report

with open(
    "results/rf/classification_report.txt",
    "w"
) as f:
    f.write(report)

# Save confusion matrix

cm = confusion_matrix(y_test, y_pred)

pd.DataFrame(cm).to_csv(
    "results/rf/confusion_matrix.csv",
    index=False
)

# Save model

joblib.dump(
    model,
    "saved_models/rf/random_forest_model.pkl"
)

print("RF Model Saved Successfully!")