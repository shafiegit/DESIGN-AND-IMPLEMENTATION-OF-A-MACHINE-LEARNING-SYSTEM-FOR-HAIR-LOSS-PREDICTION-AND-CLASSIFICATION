import os
import numpy as np
import matplotlib.pyplot as plt
import seaborn as sns

from tensorflow.keras.models import load_model
from tensorflow.keras.preprocessing.image import ImageDataGenerator

from sklearn.metrics import (
    confusion_matrix,
    classification_report,
    accuracy_score
)

# ==========================
# Create folder
# ==========================

os.makedirs("results/cnn", exist_ok=True)

# ==========================
# Test Dataset
# ==========================

test_dir = "dataset/images/test"

IMG_SIZE = (224, 224)
BATCH_SIZE = 32

test_datagen = ImageDataGenerator(
    rescale=1./255
)

test_generator = test_datagen.flow_from_directory(
    test_dir,
    target_size=IMG_SIZE,
    batch_size=BATCH_SIZE,
    class_mode='categorical',
    shuffle=False
)

# ==========================
# Load Best Model
# ==========================

model = load_model(
    "saved_models/cnn/final_100_epoch_model.keras"
)

print("Model Loaded Successfully!")

# ==========================
# Predictions
# ==========================

predictions = model.predict(test_generator)

y_pred = np.argmax(predictions, axis=1)
y_true = test_generator.classes

# ==========================
# Accuracy
# ==========================

acc = accuracy_score(y_true, y_pred)

print("\n=========================")
print(f"Test Accuracy: {acc:.4f}")
print("=========================\n")

# ==========================
# Classification Report
# ==========================

class_names = list(
    test_generator.class_indices.keys()
)

report = classification_report(
    y_true,
    y_pred,
    target_names=class_names
)

print(report)

with open(
    "results/cnn/classification_report.txt",
    "w"
) as f:
    f.write(report)

# ==========================
# Confusion Matrix
# ==========================

cm = confusion_matrix(
    y_true,
    y_pred
)

plt.figure(figsize=(8,6))

sns.heatmap(
    cm,
    annot=True,
    fmt='d',
    cmap='Blues',
    xticklabels=class_names,
    yticklabels=class_names
)

plt.title("Confusion Matrix")
plt.xlabel("Predicted")
plt.ylabel("Actual")

plt.savefig(
    "results/cnn/confusion_matrix.png"
)

plt.close()

print("Confusion Matrix Saved!")
print("Classification Report Saved!")