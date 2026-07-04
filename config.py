import os

BASE_DIR = os.path.dirname(os.path.abspath(__file__))

# Model paths
MODELS_DIR = os.path.join(BASE_DIR, 'Models', 'Models')
CNN_MODEL_PATH = os.path.join(MODELS_DIR, 'final_50_epoch_model.keras')
RF_MODEL_PATH = os.path.join(MODELS_DIR, 'random_forest_model.pkl')
SVM_MODEL_PATH = os.path.join(MODELS_DIR, 'svm_model.pkl')

# Upload settings
UPLOAD_FOLDER = os.path.join(BASE_DIR, 'static', 'uploads')
ALLOWED_EXTENSIONS = {'png', 'jpg', 'jpeg', 'bmp', 'tiff'}
MAX_CONTENT_LENGTH = 50 * 1024 * 1024  # 50MB

# Image preprocessing
CNN_IMAGE_SIZE = (224, 224)

# Class labels (3-class classification)
# IMPORTANT: Order must match alphabetical folder order used by Keras ImageDataGenerator
CLASS_NAMES = ['Alopecia Areata', 'Androgenetic Alopecia', 'Normal/Healthy Hair']
CLASS_ABBREVIATIONS = ['AA', 'AGA', 'NORM']

# Model display names
MODEL_NAMES = {
    'cnn': 'CNN Model (MobileNetV2)',
    'random_forest': 'Random Forest',
    'svm': 'SVM (RBF Kernel)'
}

# Model known accuracies (from training)
MODEL_ACCURACIES = {
    'cnn': 88.89,
    'random_forest': 99.30,
    'svm': 96.10
}

# Feature names for RF/SVM models
METADATA_FEATURES = ['age', 'gender', 'stress_level', 'smoking', 'family_history', 'diet_quality', 'sleep_hours']

# Flask config
SECRET_KEY = os.environ.get('SECRET_KEY', 'hairloss-ai-secret')
DEBUG = True
