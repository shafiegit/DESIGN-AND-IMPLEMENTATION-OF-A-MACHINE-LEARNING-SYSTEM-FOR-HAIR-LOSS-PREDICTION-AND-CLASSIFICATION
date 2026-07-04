"""
Image preprocessing pipeline for the CNN model (MobileNetV2) and medical quality analyzer.
"""

import numpy as np
from PIL import Image
import io
import config
from tensorflow.keras.applications.mobilenet_v2 import preprocess_input

def preprocess_image_for_cnn(image_file):
    """
    Preprocess an uploaded image file for the CNN model.
    Args:
        image_file: FileStorage object from Flask upload or file path string
    Returns:
        numpy array of shape (1, 224, 224, 3), normalized using MobileNetV2 preprocess_input
    """
    if isinstance(image_file, str):
        img = Image.open(image_file)
    else:
        img = Image.open(io.BytesIO(image_file.read()))

    # Convert to RGB if necessary
    if img.mode != 'RGB':
        img = img.convert('RGB')

    # Resize to model input size
    img = img.resize(config.CNN_IMAGE_SIZE, Image.LANCZOS)

    # Convert to numpy array
    img_array = np.array(img, dtype=np.float32)

    # Add batch dimension
    img_array = np.expand_dims(img_array, axis=0)
    
    # Apply proper MobileNetV2 preprocessing (scales pixels to [-1, 1])
    img_array = preprocess_input(img_array)

    return img_array


def image_to_base64(image_file):
    """Convert uploaded image to base64 for display in the browser."""
    import base64

    if isinstance(image_file, str):
        with open(image_file, 'rb') as f:
            image_data = f.read()
    else:
        image_file.seek(0)
        image_data = image_file.read()
        image_file.seek(0)

    return base64.b64encode(image_data).decode('utf-8')


def validate_image(image_file):
    """Validate that the uploaded file is a valid image."""
    try:
        if isinstance(image_file, str):
            img = Image.open(image_file)
        else:
            img = Image.open(io.BytesIO(image_file.read()))
            image_file.seek(0)

        img.verify()
        return True, None
    except Exception as e:
        return False, str(e)


def analyze_image_quality(image_file):
    """
    Perform a clinical image quality assessment on the uploaded scalp image.
    Evaluates:
      - Resolution: checks dimension scale
      - Blur: variance of Laplacian (OpenCV)
      - Brightness: mean grayscale pixel intensity
      - Contrast: standard deviation of pixel intensities
      - Noise: high-frequency variance residue
      - Scalp Visibility: skin/scalp HSV pixel masking ratio
    Returns:
      dict: {
         'score': float (0-100),
         'status': str ('Excellent' | 'Good' | 'Fair' | 'Poor'),
         'details': { 'blur': float, 'brightness': float, 'contrast': float, 'scalp_pct': float }
      }
    """
    try:
        import cv2
    except ImportError:
        cv2 = None

    # Load image into numpy arrays
    if isinstance(image_file, str):
        img = Image.open(image_file)
    else:
        image_file.seek(0)
        img = Image.open(io.BytesIO(image_file.read()))
        image_file.seek(0)

    width, height = img.size
    img_rgb = img.convert('RGB')
    arr_rgb = np.array(img_rgb)
    
    # Grayscale conversion
    arr_gray = np.array(img.convert('L'))

    # 1. Resolution Score (min width/height 300px is ideal)
    res_val = min(width, height)
    res_score = min(100.0, (res_val / 400.0) * 100.0)

    # 2. Blur Score (Laplacian variance)
    blur_score = 50.0  # fallback
    blur_val = 0.0
    if cv2 is not None:
        try:
            blur_val = float(cv2.Laplacian(arr_gray, cv2.CV_64F).var())
            blur_score = min(100.0, (blur_val / 90.0) * 100.0)
        except Exception:
            pass
    else:
        # Fallback NumPy gradient variance
        try:
            gy, gx = np.gradient(arr_gray)
            blur_val = float(np.var(gx) + np.var(gy))
            blur_score = min(100.0, (blur_val / 15.0) * 100.0)
        except Exception:
            pass

    # 3. Brightness Score (Ideal is 90 to 190)
    brightness_val = float(np.mean(arr_gray))
    if 90 <= brightness_val <= 190:
        brightness_score = 100.0
    else:
        dist = min(abs(brightness_val - 90), abs(brightness_val - 190))
        brightness_score = max(0.0, 100.0 - (dist * 1.5))

    # 4. Contrast Score (Standard Deviation, ideal > 35)
    contrast_val = float(np.std(arr_gray))
    contrast_score = min(100.0, (contrast_val / 35.0) * 100.0)

    # 5. Noise Score (Difference between image and median blur)
    noise_score = 80.0
    if cv2 is not None:
        try:
            blurred = cv2.medianBlur(arr_gray, 3)
            diff = cv2.absdiff(arr_gray, blurred)
            noise_val = float(np.mean(diff))
            # Lower noise is better
            noise_score = max(0.0, min(100.0, 100.0 - (noise_val * 8.0)))
        except Exception:
            pass

    # 6. Scalp/Skin Visibility Score
    # Map pixels to HSV skin-tone range
    scalp_pct = 50.0
    if cv2 is not None:
        try:
            arr_hsv = cv2.cvtColor(arr_rgb, cv2.COLOR_RGB2HSV)
            # Standard skin Hue: 0-30, Saturation: 20-170, Value: 40-255
            lower_skin = np.array([0, 15, 30], dtype=np.uint8)
            upper_skin = np.array([28, 175, 255], dtype=np.uint8)
            mask = cv2.inRange(arr_hsv, lower_skin, upper_skin)
            skin_pixels = np.sum(mask > 0)
            total_pixels = mask.size
            scalp_pct = (skin_pixels / total_pixels) * 100.0
        except Exception:
            pass
    else:
        # Simple RGB skin heuristics
        # R > 95, G > 40, B > 20 and R > G and R > B
        r, g, b = arr_rgb[:,:,0], arr_rgb[:,:,1], arr_rgb[:,:,2]
        skin_mask = (r > 95) & (g > 40) & (b > 20) & (r > g) & (r > b) & (np.abs(r - g) > 15)
        scalp_pct = (np.sum(skin_mask) / skin_mask.size) * 100.0

    # Scalp visibility score (ideal scalp ratio in clinical photo is between 25% and 85%)
    if 20.0 <= scalp_pct <= 90.0:
        scalp_score = 100.0
    else:
        scalp_score = max(0.0, 100.0 - (min(abs(scalp_pct - 20.0), abs(scalp_pct - 90.0)) * 2.0))

    # Calculate overall weighted quality score
    # Weights: Blur (30%), Brightness (20%), Contrast (20%), Resolution (10%), Noise (10%), Scalp (10%)
    overall_score = (
        0.30 * blur_score +
        0.20 * brightness_score +
        0.20 * contrast_score +
        0.10 * res_score +
        0.10 * noise_score +
        0.10 * scalp_score
    )
    overall_score = float(max(0.0, min(100.0, overall_score)))

    # Determine status
    if overall_score >= 82.0:
        status = 'Excellent'
    elif overall_score >= 68.0:
        status = 'Good'
    elif overall_score >= 45.0:
        status = 'Fair'
    else:
        status = 'Poor'

    return {
        'score': round(overall_score, 1),
        'status': status,
        'details': {
            'blur_val': round(blur_val, 1),
            'brightness_val': round(brightness_val, 1),
            'contrast_val': round(contrast_val, 1),
            'scalp_pct': round(scalp_pct, 1)
        }
    }
