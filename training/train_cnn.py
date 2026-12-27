import os
import matplotlib.pyplot as plt

from tensorflow.keras.applications import MobileNetV2
from tensorflow.keras.preprocessing.image import ImageDataGenerator
from tensorflow.keras.models import Model
from tensorflow.keras.layers import GlobalAveragePooling2D, Dense, Dropout
from tensorflow.keras.callbacks import ModelCheckpoint

# ==========================================
# Create folders
# ==========================================

os.makedirs("saved_models/cnn", exist_ok=True)
os.makedirs("results/cnn", exist_ok=True)

# ==========================================
# Paths
# ==========================================

train_dir = "dataset/images/train"
val_dir = "dataset/images/validation"

# ==========================================
# Settings
# ==========================================

IMG_SIZE = (224, 224)
BATCH_SIZE = 32
EPOCHS = 25

# ==========================================
# Data Generators
# ==========================================

train_datagen = ImageDataGenerator(
    rescale=1./255,
    rotation_range=20,
    zoom_range=0.2,
    horizontal_flip=True
)

val_datagen = ImageDataGenerator(
    rescale=1./255
)

# ==========================================
# Load Dataset
# ==========================================

train_generator = train_datagen.flow_from_directory(
    train_dir,
    target_size=IMG_SIZE,
    batch_size=BATCH_SIZE,
    class_mode='categorical'
)

validation_generator = val_datagen.flow_from_directory(
    val_dir,
    target_size=IMG_SIZE,
    batch_size=BATCH_SIZE,
    class_mode='categorical'
)

print("Classes:", train_generator.class_indices)

# ==========================================
# MobileNetV2 Base Model
# ==========================================

base_model = MobileNetV2(
    weights='imagenet',
    include_top=False,
    input_shape=(224, 224, 3)
)

base_model.trainable = False

# ==========================================
# Classification Head
# ==========================================

x = base_model.output
x = GlobalAveragePooling2D()(x)

x = Dropout(0.3)(x)

x = Dense(
    128,
    activation='relu'
)(x)

x = Dropout(0.3)(x)

predictions = Dense(
    3,
    activation='softmax'
)(x)

model = Model(
    inputs=base_model.input,
    outputs=predictions
)

# ==========================================
# Compile Model
# ==========================================

model.compile(
    optimizer='adam',
    loss='categorical_crossentropy',
    metrics=['accuracy']
)

# ==========================================
# Save Best Model
# ==========================================

checkpoint = ModelCheckpoint(
    "saved_models/cnn/best_cnn_model.keras",
    monitor='val_accuracy',
    save_best_only=True,
    verbose=1
)

# ==========================================
# Train Model
# ==========================================

history = model.fit(
    train_generator,
    validation_data=validation_generator,
    epochs=EPOCHS,
    callbacks=[checkpoint]
)

# ==========================================
# Save Final Model
# ==========================================

model.save(
    "saved_models/cnn/final_cnn_model.keras"
)

# ==========================================
# Accuracy Plot
# ==========================================

plt.figure(figsize=(8,5))
plt.plot(history.history['accuracy'])
plt.plot(history.history['val_accuracy'])

plt.title("Training vs Validation Accuracy")
plt.xlabel("Epoch")
plt.ylabel("Accuracy")

plt.legend([
    "Train Accuracy",
    "Validation Accuracy"
])

plt.savefig(
    "results/cnn/accuracy.png"
)

plt.close()

# ==========================================
# Loss Plot
# ==========================================

plt.figure(figsize=(8,5))
plt.plot(history.history['loss'])
plt.plot(history.history['val_loss'])

plt.title("Training vs Validation Loss")
plt.xlabel("Epoch")
plt.ylabel("Loss")

plt.legend([
    "Train Loss",
    "Validation Loss"
])

plt.savefig(
    "results/cnn/loss.png"
)

plt.close()

print("\nTraining Completed Successfully!")
print("Best Model Saved -> saved_models/cnn/best_cnn_model.keras")
print("Final Model Saved -> saved_models/cnn/final_cnn_model.keras")