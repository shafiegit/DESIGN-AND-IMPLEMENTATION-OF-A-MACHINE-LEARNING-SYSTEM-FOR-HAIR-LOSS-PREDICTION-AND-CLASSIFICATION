import keras

model = keras.models.load_model(
    "../saved_models/cnn/best_cnn_model.keras",
    compile=False
)

print("SUCCESS!")