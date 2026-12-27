"""
GradCAM — Gradient-weighted Class Activation Mapping for the CNN model.
Generates visual heatmaps showing which regions of the image influenced the prediction.
"""

import numpy as np
import base64
import io

import config


def generate_gradcam(preprocessed_image, original_image_base64=None):
    """
    Generate GradCAM heatmap for the CNN model prediction.
    Args:
        preprocessed_image: numpy array (1, 224, 224, 3)
        original_image_base64: optional base64 string of original image for overlay
    Returns:
        dict with 'heatmap_base64', 'overlay_base64'
    """
    import keras
    import tensorflow as tf
    from services.model_service import _load_cnn

    model = _load_cnn()

    # Find the last convolutional layer
    last_conv_layer = None
    for layer in reversed(model.layers):
        if isinstance(layer, keras.layers.Conv2D):
            last_conv_layer = layer
            break

    if last_conv_layer is None:
        # Fallback: try to find any conv layer
        for layer in reversed(model.layers):
            if 'conv' in layer.name.lower():
                last_conv_layer = layer
                break

    if last_conv_layer is None:
        return {'error': 'No convolutional layer found in model'}

    # Create gradient model
    grad_model = keras.Model(
        inputs=model.input,
        outputs=[last_conv_layer.output, model.output]
    )

    # Compute gradients
    with tf.GradientTape() as tape:
        conv_outputs, predictions = grad_model(preprocessed_image)
        predicted_class = tf.argmax(predictions[0])
        class_output = predictions[:, predicted_class]

    grads = tape.gradient(class_output, conv_outputs)

    # Pool gradients across spatial dimensions
    pooled_grads = tf.reduce_mean(grads, axis=(0, 1, 2))

    # Weight the feature maps
    conv_outputs = conv_outputs[0]
    heatmap = conv_outputs @ pooled_grads[..., tf.newaxis]
    heatmap = tf.squeeze(heatmap)
    heatmap = tf.maximum(heatmap, 0) / (tf.math.reduce_max(heatmap) + 1e-8)
    heatmap = heatmap.numpy()

    # Convert heatmap to image
    from PIL import Image
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    import matplotlib.cm as cm

    # Resize heatmap to match original image size
    heatmap_resized = np.uint8(255 * heatmap)
    heatmap_img = Image.fromarray(heatmap_resized).resize((224, 224), Image.LANCZOS)
    heatmap_array = np.array(heatmap_img)

    # Apply colormap
    colormap = cm.jet
    colored_heatmap = colormap(heatmap_array / 255.0)
    colored_heatmap = np.uint8(colored_heatmap[:, :, :3] * 255)

    # Convert heatmap to base64
    heatmap_pil = Image.fromarray(colored_heatmap)
    buf = io.BytesIO()
    heatmap_pil.save(buf, format='PNG')
    heatmap_base64 = base64.b64encode(buf.getvalue()).decode('utf-8')

    # Create overlay if original image provided
    overlay_base64 = None
    if original_image_base64:
        try:
            original_data = base64.b64decode(original_image_base64)
            original_img = Image.open(io.BytesIO(original_data)).convert('RGB').resize((224, 224))
            original_array = np.array(original_img)

            # Blend heatmap with original image
            overlay = (0.6 * original_array + 0.4 * colored_heatmap).astype(np.uint8)
            overlay_pil = Image.fromarray(overlay)
            buf = io.BytesIO()
            overlay_pil.save(buf, format='PNG')
            overlay_base64 = base64.b64encode(buf.getvalue()).decode('utf-8')
        except Exception:
            overlay_base64 = None

    attention_score = float(np.sum(heatmap > 0.35) / heatmap.size) * 100.0
    attention_score = round(max(10.0, min(90.0, attention_score)), 1)

    return {
        'heatmap_base64': heatmap_base64,
        'overlay_base64': overlay_base64,
        'attention_score': attention_score
    }
