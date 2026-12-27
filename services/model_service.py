"""
Model Service — Loads all 3 models and runs independent pipeline predictions.
CNN (MobileNetV2): Takes 224x224x3 images → 3-class softmax (Scalp Image Classification)
Random Forest: Takes 7 metadata features → 3-class probabilities (Progression Risk Prediction)
SVM (RBF): Takes 7 metadata features → 3-class decision function (Secondary Metadata Classification)
"""

import os
import numpy as np
import pandas as pd
import joblib
import warnings
warnings.filterwarnings('ignore')

import config

# Feature names the models were trained with
_FEATURE_NAMES = config.METADATA_FEATURES  # ['age','gender','stress_level','smoking','family_history','diet_quality','sleep_hours']

RISK_LABELS = ['High', 'Low', 'Medium']
_SCALER = joblib.load(os.path.join(config.MODELS_DIR, 'scaler.pkl'))

# Lazy-loaded model instances
_cnn_model = None
_rf_model = None
_svm_model = None


def _load_cnn():
    global _cnn_model
    if _cnn_model is None:
        import keras
        import tensorflow as tf
        tf.get_logger().setLevel('ERROR')
        os.environ['TF_CPP_MIN_LOG_LEVEL'] = '3'
        _cnn_model = keras.models.load_model(config.CNN_MODEL_PATH, compile=False)
        print("[ModelService] CNN model loaded successfully.")
    return _cnn_model


def _load_rf():
    global _rf_model
    if _rf_model is None:
        _rf_model = joblib.load(config.RF_MODEL_PATH)
        print("[ModelService] Random Forest model loaded successfully.")
    return _rf_model


def _load_svm():
    global _svm_model
    if _svm_model is None:
        _svm_model = joblib.load(config.SVM_MODEL_PATH)
        print("[ModelService] SVM model loaded successfully.")
    return _svm_model


def predict_cnn(preprocessed_image):
    """
    Run CNN prediction on a preprocessed image.
    Args:
        preprocessed_image: numpy array of shape (1, 224, 224, 3), normalized to [0,1]
    Returns:
        dict with 'prediction', 'confidence', 'all_probabilities'
    """
    model = _load_cnn()
    probs = model.predict(preprocessed_image, verbose=0)[0]
    pred_idx = int(np.argmax(probs))
    return {
        'prediction': config.CLASS_NAMES[pred_idx],
        'abbreviation': config.CLASS_ABBREVIATIONS[pred_idx],
        'confidence': float(probs[pred_idx]) * 100,
        'all_probabilities': {
            config.CLASS_NAMES[i]: float(probs[i]) * 100
            for i in range(len(config.CLASS_NAMES))
        },
        'model_name': config.MODEL_NAMES['cnn'],
        'model_key': 'cnn',
        'model_accuracy': config.MODEL_ACCURACIES['cnn']
    }


def predict_rf(metadata_features):
    """
    Run Random Forest prediction on metadata features.
    Args:
        metadata_features: numpy array of shape (1, 7) with features:
            [age, gender, stress_level, smoking, family_history, diet_quality, sleep_hours]
    Returns:
        dict with 'prediction', 'confidence', 'all_probabilities'
    """
    model = _load_rf()
    # Wrap in DataFrame so scikit-learn sees the feature names it was trained with
    df = pd.DataFrame(metadata_features, columns=_FEATURE_NAMES)
    probs = model.predict_proba(df)[0]
    pred_idx = int(np.argmax(probs))
    return {
        'prediction': RISK_LABELS[pred_idx],
        'abbreviation': RISK_LABELS[pred_idx],
        'confidence': float(probs[pred_idx]) * 100,
        'all_probabilities': {
            RISK_LABELS[i]: float(probs[i]) * 100
            for i in range(len(RISK_LABELS))
        },
        'model_name': config.MODEL_NAMES['random_forest'],
        'model_key': 'random_forest',
        'model_accuracy': config.MODEL_ACCURACIES['random_forest']
    }


def predict_svm(metadata_features):
    """
    Run SVM prediction on metadata features.
    The SVM was trained on StandardScaler-transformed data, so we must apply
    the same scaling before prediction.  It also does not expose predict_proba
    (probability=False), so we convert decision_function scores to
    pseudo-probabilities via softmax.
    """
    model = _load_svm()

    # Scale the features to match what the SVM saw during training
    scaled = _SCALER.transform(pd.DataFrame(metadata_features, columns=_FEATURE_NAMES))

    prediction = model.predict(scaled)[0]
    pred_idx = int(prediction)

    # Get decision function values and convert to pseudo-probabilities
    decision_vals = model.decision_function(scaled)[0]

    # Apply softmax to convert decision values to probability-like scores
    exp_vals = np.exp(decision_vals - np.max(decision_vals))
    pseudo_probs = exp_vals / exp_vals.sum()

    return {
        'prediction': RISK_LABELS[pred_idx],
        'abbreviation': RISK_LABELS[pred_idx],
        'confidence': float(pseudo_probs[pred_idx]) * 100,
        'all_probabilities': {
            RISK_LABELS[i]: float(pseudo_probs[i]) * 100
            for i in range(len(RISK_LABELS))
        },
        'model_name': config.MODEL_NAMES['svm'],
        'model_key': 'svm',
        'model_accuracy': config.MODEL_ACCURACIES['svm']
    }


def predict_all(preprocessed_image, metadata_features, image_quality_score=80.0):
    """
    Run CNN, RF, and SVM models independently.
    CNN performs Scalp Image Classification.
    SVM performs Secondary Classification (Metadata).
    Random Forest performs Risk Prediction (Metadata).

    Args:
        preprocessed_image: numpy array (1, 224, 224, 3) for CNN
        metadata_features: numpy array (1, 7) for RF/SVM
        image_quality_score: float (0-100) from image analysis
    Returns:
        dict with independent pipeline results and clinical report metrics
    """
    results = {}

    # --- run individual models -------------------------------------------
    # Run CNN on image
    try:
        results['cnn'] = predict_cnn(preprocessed_image)
    except Exception as e:
        results['cnn'] = {
            'error': str(e),
            'model_name': config.MODEL_NAMES['cnn'],
            'model_key': 'cnn',
            'confidence': 0,
            'prediction': 'Error'
        }

    # Run RF on metadata
    try:
        results['random_forest'] = predict_rf(metadata_features)
    except Exception as e:
        results['random_forest'] = {
            'error': str(e),
            'model_name': config.MODEL_NAMES['random_forest'],
            'model_key': 'random_forest',
            'confidence': 0,
            'prediction': 'Error'
        }

    # Run SVM on metadata
    try:
        results['svm'] = predict_svm(metadata_features)
    except Exception as e:
        results['svm'] = {
            'error': str(e),
            'model_name': config.MODEL_NAMES['svm'],
            'model_key': 'svm',
            'confidence': 0,
            'prediction': 'Error'
        }

    # --- Case 2 Logic ----------------------------------------------------
    # CNN is the primary classifier for image diagnosis
    cnn_res = results['cnn']
    if 'error' not in cnn_res:
        final_pred = cnn_res['prediction']
        final_confidence = cnn_res['confidence']
        abbrev = cnn_res['abbreviation']
        all_probs = cnn_res['all_probabilities']
    else:
        final_pred = 'Error'
        final_confidence = 0.0
        abbrev = 'ERR'
        all_probs = {}

    primary = {
        'prediction': final_pred,
        'abbreviation': abbrev,
        'confidence': final_confidence,
        'all_probabilities': all_probs,
        'model_name': 'CNN Classifier',
        'model_key': 'cnn',
        'model_accuracy': config.MODEL_ACCURACIES['cnn'],
    }

    rf = results['random_forest']
    rf_risk_level = rf['prediction']
    rf_conf = rf['confidence']
    rf_risk_score = rf.get('all_probabilities', {}).get('High', 0.0)

    # Reliability score: 60% classification confidence, 20% image quality, 20% model validation score (88.89)
    model_validation_score = config.MODEL_ACCURACIES['cnn']
    reliability_score = 0.6 * final_confidence + 0.2 * image_quality_score + 0.2 * model_validation_score
    reliability_score = round(max(0.0, min(100.0, reliability_score)), 1)

    if reliability_score >= 80.0:
        reliability_level = 'High Reliability'
    elif reliability_score >= 60.0:
        reliability_level = 'Moderate Reliability'
    else:
        reliability_level = 'Low Reliability'

    return {
        'primary': primary,
        'all_models': results,
        'selected_model': 'cnn',
        'secondary_analysis': 'svm',
        'reliability_score': reliability_score,
        'reliability_level': reliability_level,
        'image_quality_score': image_quality_score,
        'rf_risk_score': rf_risk_score,
        'rf_risk_level': rf_risk_level,
        'rf_confidence': rf_conf,
        # Agreement mappings are preserved with operational values to prevent frontend breaks
        'consensus_score': 100.0,
        'agreement_level': 'Operational',
        'agreement_status': 'Operational'
    }


def prepare_metadata_features(form_data):
    """
    Convert form data to the 7-feature numpy array expected by RF/SVM.

    """
    # --- Gender (binary) ---
    gender_map = {'male': 1, 'female': 0}
    gender = gender_map.get(form_data.get('gender', 'male').lower(), 1)

    # --- Stress level: UI sends 1-10, map to low, medium or high ---
    stress_raw = float(form_data.get('stress_level', 5))
    stress_level = 1 if stress_raw <= 3 else 2 if stress_raw <= 6 else 0

    # --- Smoking: UI sends descriptive string, model expects binary 0/1 ---
    smoking_raw = form_data.get('smoking', 'non-smoker').lower()
    smoking = 0 if smoking_raw in ('non-smoker', 'never', 'no') else 1

    # --- Family history: UI sends descriptive string, model expects binary 0/1 ---
    fh_raw = form_data.get('family_history', 'none').lower()
    family_history = 0 if fh_raw in ('none', 'no') else 1

    diet_map = {'poor': 2, 'average': 0, 'excellent': 1}
    diet_quality = diet_map.get(form_data.get('diet', 'average').lower(), 0)

    # --- Age ---
    age = float(form_data.get('age', 30))

    # --- Sleep hours (continuous) ---
    sleep_raw = form_data.get('sleep', '7')
    sleep_map = {'good': 7, 'fair': 5, 'poor': 3}
    try:
        sleep_hours = float(sleep_raw)
    except ValueError:
        sleep_hours = sleep_map.get(sleep_raw.lower(), 7)

    features = np.array([[age, gender, stress_level, smoking, family_history, diet_quality, sleep_hours]])
    return features


def get_model_accuracies():
    """Return stored model accuracy metrics."""
    return config.MODEL_ACCURACIES


def preload_models():
    """Pre-load all models at startup for faster first prediction."""
    print("[ModelService] Pre-loading all models...")
    _load_cnn()
    _load_rf()
    _load_svm()
    print("[ModelService] All models loaded and ready.")
