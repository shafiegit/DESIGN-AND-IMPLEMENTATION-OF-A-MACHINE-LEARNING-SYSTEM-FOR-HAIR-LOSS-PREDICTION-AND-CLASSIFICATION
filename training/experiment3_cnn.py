import os
import matplotlib.pyplot as plt

from tensorflow.keras.models import load_model
from tensorflow.keras.preprocessing.image import ImageDataGenerator
from tensorflow.keras.optimizers import Adam

os.makedirs("saved_models/cnn", exist_ok=True)
os.makedirs("results/cnn", exist_ok=True)

train_dir = "dataset/images/train"
val_dir = "dataset/images/validation"

IMG_SIZE = (224, 224)
BATCH_SIZE = 32

train_datagen = ImageDataGenerator(
rescale=1./255,
rotation_range=20,
zoom_range=0.2,
horizontal_flip=True
)

val_datagen = ImageDataGenerator(
rescale=1./255
)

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

model = load_model(
"saved_models/cnn/final_50_epoch_model.keras"
)

print("Experiment 2 model loaded successfully!")

model.compile(
optimizer=Adam(learning_rate=1e-5),
loss='categorical_crossentropy',
metrics=['accuracy']
)

history = model.fit(
train_generator,
validation_data=validation_generator,
epochs=100,
initial_epoch=50
)

model.save(
"saved_models/cnn/final_100_epoch_model.keras"
)

plt.figure(figsize=(8,5))
plt.plot(history.history['accuracy'])
plt.plot(history.history['val_accuracy'])
plt.title("Experiment 3 Accuracy")
plt.legend(["Train","Validation"])
plt.savefig("results/cnn/experiment3_accuracy.png")
plt.close()

plt.figure(figsize=(8,5))
plt.plot(history.history['loss'])
plt.plot(history.history['val_loss'])
plt.title("Experiment 3 Loss")
plt.legend(["Train","Validation"])
plt.savefig("results/cnn/experiment3_loss.png")
plt.close()

print("Experiment 3 Completed Successfully!")
