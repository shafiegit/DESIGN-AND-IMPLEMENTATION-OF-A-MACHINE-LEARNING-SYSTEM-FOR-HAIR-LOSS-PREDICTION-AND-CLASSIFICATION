import os
import pandas as pd
import joblib

from sklearn.model_selection import train_test_split
from sklearn.preprocessing import LabelEncoder, StandardScaler
from sklearn.svm import SVC
from sklearn.metrics import (
    accuracy_score,
    classification_report,
    confusion_matrix
)

os.makedirs("saved_models/svm", exist_ok=True)
os.makedirs("results/svm", exist_ok=True)

df = pd.read_csv(
    "dataset/structured_data/hair_loss_lifestyle_dataset.csv"
)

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

target_encoder = LabelEncoder()
df["risk_level"] = target_encoder.fit_transform(df["risk_level"])

X = df.drop("risk_level", axis=1)
y = df["risk_level"]

X_train, X_test, y_train, y_test = train_test_split(
    X,
    y,
    test_size=0.2,
    random_state=42,
    stratify=y
)

scaler = StandardScaler()

X_train = scaler.fit_transform(X_train)
X_test = scaler.transform(X_test)

model = SVC(
    kernel="rbf",
    C=1.0,
    gamma="scale"
)

model.fit(X_train, y_train)

y_pred = model.predict(X_test)

accuracy = accuracy_score(y_test, y_pred)

print("\n====================")
print("SVM Accuracy:", accuracy)
print("====================\n")

report = classification_report(
    y_test,
    y_pred,
    target_names=target_encoder.classes_
)

print(report)

with open(
    "results/svm/classification_report.txt",
    "w"
) as f:
    f.write(report)

cm = confusion_matrix(y_test, y_pred)

pd.DataFrame(cm).to_csv(
    "results/svm/confusion_matrix.csv",
    index=False
)

joblib.dump(
    model,
    "saved_models/svm/svm_model.pkl"
)

joblib.dump(
    scaler,
    "saved_models/svm/scaler.pkl"
)

print("SVM Model Saved Successfully!")