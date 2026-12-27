import os
import sys
import tempfile
import zipfile
from pathlib import Path

os.environ['TF_CPP_MIN_LOG_LEVEL'] = '3'

import h5py
import numpy as np
from keras.applications import MobileNetV2
from keras.layers import GlobalAveragePooling2D, Dense, Dropout
from keras.models import Model
from keras.preprocessing.image import load_img, img_to_array

SCRIPT_DIR = Path(__file__).resolve().parent
PROJECT_ROOT = SCRIPT_DIR.parent
MODEL_PATH = PROJECT_ROOT / "saved_models" / "cnn" / "best_cnn_model.keras"

if len(sys.argv) > 1:
    img_path = Path(sys.argv[1])
    if not img_path.is_absolute():
        img_path = (PROJECT_ROOT / img_path).resolve()
else:
    img_path = PROJECT_ROOT / "dataset" / "custom_test" / "test1.jpg"

if not MODEL_PATH.exists():
    raise FileNotFoundError(f"Model not found: {MODEL_PATH}")

if not img_path.exists():
    raise FileNotFoundError(f"Image not found: {img_path}")

def build_model():
    base_model = MobileNetV2(
        weights="imagenet",
        include_top=False,
        input_shape=(224, 224, 3)
    )

    base_model.trainable = False

    x = base_model.output
    x = GlobalAveragePooling2D()(x)
    x = Dropout(0.3)(x)
    x = Dense(128, activation="relu")(x)
    x = Dropout(0.3)(x)
    outputs = Dense(3, activation="softmax")(x)

    return Model(inputs=base_model.input, outputs=outputs)


def load_archived_weights(model_path, model):
    class_slug_map = {
        "Conv2D": "conv2d",
        "DepthwiseConv2D": "depthwise_conv2d",
        "BatchNormalization": "batch_normalization",
        "Dense": "dense",
    }

    def iter_layers_in_order(container):
        for layer in container.layers:
            if isinstance(layer, Model):
                yield from iter_layers_in_order(layer)
            else:
                yield layer

    def layer_group_name(layer, class_counts):
        class_name = layer.__class__.__name__
        slug = class_slug_map.get(class_name)
        if slug is None:
            return None
        index = class_counts.get(slug, 0)
        class_counts[slug] = index + 1
        return slug if index == 0 else f"{slug}_{index}"

    with tempfile.TemporaryDirectory() as temp_dir:
        with zipfile.ZipFile(model_path) as archive:
            archive.extract("model.weights.h5", path=temp_dir)
        weights_path = Path(temp_dir) / "model.weights.h5"
        class_counts = {}

        with h5py.File(weights_path, "r") as weights_file:
            layer_groups = weights_file["layers"]
            for layer in iter_layers_in_order(model):
                if not layer.weights:
                    continue

                group_name = layer_group_name(layer, class_counts)
                if group_name is None:
                    continue

                if group_name not in layer_groups:
                    raise KeyError(f"Missing weights for layer group: {group_name}")

                var_group = layer_groups[group_name]["vars"]
                variable_keys = sorted(var_group.keys(), key=lambda value: int(value))
                weights = [var_group[key][()] for key in variable_keys]
                layer.set_weights(weights)


model = build_model()
load_archived_weights(MODEL_PATH, model)

# Classes
class_names = [
    "alopecia_areata",
    "androgenetic_alopecia",
    "normal"
]

# Load image
img = load_img(img_path, target_size=(224, 224))
img_array = img_to_array(img)
img_array = img_array / 255.0
img_array = np.expand_dims(img_array, axis=0)

# Predict
prediction = model.predict(img_array, verbose=0)

predicted_class = np.argmax(prediction)
confidence = np.max(prediction) * 100

print("\n========================")
print("Image:", img_path.name)
print("Prediction:", class_names[predicted_class])
print(f"Confidence: {confidence:.2f}%")
print("========================")