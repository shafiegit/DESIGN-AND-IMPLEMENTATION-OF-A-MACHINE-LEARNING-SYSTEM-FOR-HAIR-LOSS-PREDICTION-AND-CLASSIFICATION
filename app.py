"""
Hairloss AI v2.0
Main Flask Application
"""

import os
import json
import uuid
from datetime import datetime
from flask import (
    Flask, render_template, request, jsonify, redirect, url_for, session
)

import config
from services.model_service import predict_all, prepare_metadata_features, get_model_accuracies
from services.preprocessing import preprocess_image_for_cnn, image_to_base64, validate_image, analyze_image_quality
from services.gradcam import generate_gradcam
from services.recommendations import generate_recommendations

app = Flask(__name__)
app.config['SECRET_KEY'] = config.SECRET_KEY
app.config['MAX_CONTENT_LENGTH'] = config.MAX_CONTENT_LENGTH

# Ensure upload directory exists
os.makedirs(config.UPLOAD_FOLDER, exist_ok=True)

# In-memory storage for analyses (simulating a database)
analyses_store = []
chat_histories = {}

# ──────────────────────────────────────────────
# Page Routes
# ──────────────────────────────────────────────

@app.route('/')
def dashboard():
    return render_template('dashboard.html', active_page='dashboard')


@app.route('/hair-analysis')
def hair_analysis():
    return render_template('hair_analysis.html', active_page='hair_analysis')


@app.route('/report/<analysis_id>')
def report(analysis_id):
    # Find the record in analyses_store
    record = next((a for a in analyses_store if a['id'] == analysis_id), None)
    if not record:
        # Check if last_analysis context in session matches
        last = session.get('last_analysis')
        if last and last.get('id') == analysis_id:
            record = last
        else:
            return "Clinical analysis record not found. Please run a new analysis.", 404
            
    # Make sure recommendations are in the record
    if 'recommendations' not in record or not record['recommendations']:
        try:
            record['recommendations'] = generate_recommendations(record['condition'], record['metadata'])
        except Exception:
            record['recommendations'] = {}
            
    return render_template('report.html', record=record)


@app.route('/visual-analytics')
def visual_analytics():
    return render_template('visual_analytics.html', active_page='visual_analytics')


@app.route('/ai-assistant')
def ai_assistant():
    return render_template('ai_assistant.html', active_page='ai_assistant')


@app.route('/care-recommendations')
def care_recommendations():
    return render_template('care_recommendations.html', active_page='care_recommendations')


@app.route('/model-insights')
def model_insights():
    return render_template('model_insights.html', active_page='model_insights')


@app.route('/patient-records')
def patient_records():
    return render_template('patient_records.html', active_page='patient_records')


@app.route('/system-settings')
def system_settings():
    return render_template('system_settings.html', active_page='system_settings')


# ──────────────────────────────────────────────
# API Routes
# ──────────────────────────────────────────────

@app.route('/api/predict', methods=['POST'])
def predict():
    """Run all 3 models on uploaded image + metadata, return independent pipeline results."""

    # Check if image was uploaded
    if 'image' not in request.files:
        return jsonify({'error': 'No image file provided'}), 400

    image_file = request.files['image']
    if image_file.filename == '':
        return jsonify({'error': 'No file selected'}), 400

    # Validate image
    valid, error = validate_image(image_file)
    if not valid:
        return jsonify({'error': f'Invalid image: {error}'}), 400

    # Validate image quality before running predictions
    image_file.seek(0)
    quality_report = analyze_image_quality(image_file)
    image_file.seek(0)

    # Validate that the image contains scalp features matching the analyzed classes
    scalp_pct = quality_report['details'].get('scalp_pct', 0.0)
    if scalp_pct < 8.0:
        return jsonify({
            'error': 'Invalid Image: The uploaded image does not appear to contain scalp skin features. '
                     'Please upload a clinical scalp scan belonging to one of the classification categories '
                     '(Alopecia Areata, Androgenetic Alopecia, or Normal/Healthy Hair).'
        }), 400

    if quality_report['status'] == 'Poor':
        return jsonify({'error': 'Please upload a clear scalp image with good lighting.'}), 400

    # Get the image as base64 for display
    image_b64 = image_to_base64(image_file)

    # Preprocess image for CNN
    image_file.seek(0)
    preprocessed_image = preprocess_image_for_cnn(image_file)

    # Get metadata features from form data
    metadata = {
        'age': request.form.get('age', '30'),
        'gender': request.form.get('gender', 'male'),
        'stress_level': request.form.get('stress_level', '5'),
        'smoking': request.form.get('smoking', 'non-smoker'),
        'family_history': request.form.get('family_history', 'none'),
        'diet': request.form.get('diet', 'balanced'),
        'sleep': request.form.get('sleep', '7'),
    }
    metadata_features = prepare_metadata_features(metadata)

    # Run all 3 models
    result = predict_all(preprocessed_image, metadata_features, image_quality_score=quality_report['score'])

    # Generate GradCAM for the CNN model
    try:
        gradcam_result = generate_gradcam(preprocessed_image, image_b64)
        result['gradcam'] = gradcam_result
        result['attention_score'] = gradcam_result.get('attention_score', 50.0)
    except Exception as e:
        result['gradcam'] = {'error': str(e)}
        result['attention_score'] = 0.0

    # Generate care recommendations based on primary prediction
    try:
        recs = generate_recommendations(result['primary']['prediction'], metadata)
        result['recommendations'] = recs
    except Exception as e:
        result['recommendations'] = {'error': str(e)}

    # Store analysis record
    analysis_id = f"HAX-{len(analyses_store) + 8901:04d}"
    patient_name = request.form.get('patient_name', 'Unknown Patient')
    
    # Risk factor mapping
    risk_data = result.get('recommendations', {}).get('risk_score', {})
    
    record = {
        'id': analysis_id,
        'patient_name': patient_name,
        'date': datetime.now().strftime('%b %d, %Y'),
        'timestamp': datetime.now().isoformat(),
        'type': request.form.get('scan_type', 'Macroscopic'),
        'condition': result['primary']['prediction'],
        'abbreviation': result['primary'].get('abbreviation', ''),
        'confidence': round(result['primary']['confidence'], 1),
        'risk_level': risk_data.get('progression_level', 'Medium'),
        'status': 'Complete',
        'selected_model': result['selected_model'],
        'metadata': metadata,
        'image_base64': image_b64,
        # Extended Clinical Metrics
        'consensus_score': result.get('consensus_score', 100.0),
        'agreement_level': result.get('agreement_level', 'Operational'),
        'reliability_score': result.get('reliability_score', 80.0),
        'reliability_level': result.get('reliability_level', 'High Reliability'),
        'image_quality_score': quality_report['score'],
        'image_quality_status': quality_report['status'],
        'image_quality_details': quality_report['details'],
        'risk_factors_score': risk_data.get('score', 50.0),
        'risk_factors_level': risk_data.get('level', 'Medium'),
        'progression_score': risk_data.get('progression_score', 50.0),
        'progression_level': risk_data.get('progression_level', 'Medium'),
        'attention_score': result.get('attention_score', 50.0),
        'recommendations': result.get('recommendations', {}),
        'gradcam': result.get('gradcam', {})
    }
    
    analyses_store.insert(0, record)
    result['analysis_id'] = analysis_id
    result['image_base64'] = image_b64
    result['image_quality_status'] = quality_report['status']
    result['reliability_score'] = record['reliability_score']
    result['reliability_level'] = record['reliability_level']
    result['consensus_score'] = record['consensus_score']
    result['agreement_level'] = record['agreement_level']

    # Store for AI assistant context
    session['last_analysis'] = {
        'id': analysis_id,
        'prediction': result['primary']['prediction'],
        'confidence': result['primary']['confidence'],
        'all_models': {k: {'prediction': v.get('prediction', ''), 'confidence': v.get('confidence', 0)} for k, v in result['all_models'].items() if 'error' not in v},
        'metadata': metadata,
        'risk_level': record['risk_level'],
        # Dynamic metrics
        'consensus_score': record['consensus_score'],
        'agreement_level': record['agreement_level'],
        'reliability_score': record['reliability_score'],
        'reliability_level': record['reliability_level'],
        'image_quality_score': record['image_quality_score'],
        'image_quality_status': record['image_quality_status'],
        'risk_factors_score': record['risk_factors_score'],
        'progression_score': record['progression_score'],
        'attention_score': record['attention_score']
    }

    return jsonify(result)


@app.route('/api/dashboard-stats')
def dashboard_stats():
    """Return dashboard statistics."""
    total = len(analyses_store)
    if total == 0:
        return jsonify({
            'total_analyses': 0,
            'most_common': 'N/A',
            'avg_confidence': 0,
            'confidence_change': 0,
            'monthly_change': 0
        })

    # Calculate stats
    conditions = [a['condition'] for a in analyses_store]
    most_common = max(set(conditions), key=conditions.count) if conditions else 'N/A'
    avg_confidence = sum(a['confidence'] for a in analyses_store) / total

    return jsonify({
        'total_analyses': total,
        'most_common': most_common,
        'avg_confidence': round(avg_confidence, 1),
        'confidence_change': 0.2,
        'monthly_change': 14
    })


@app.route('/api/model-accuracies')
def model_accuracies():
    """Return model accuracy metrics."""
    return jsonify(get_model_accuracies())


@app.route('/api/all-analyses')
def all_analyses():
    """Return all patient records."""
    return jsonify(analyses_store)


@app.route('/api/recent-analyses')
def recent_analyses():
    """Return recent 10 records for dashboard."""
    return jsonify(analyses_store[:10])


# Helper functions for the QA engine
STOP_WORDS = {
    'is', 'are', 'was', 'were', 'be', 'been', 'being', 'have', 'has', 'had', 'do', 'does', 'did', 
    'a', 'an', 'the', 'and', 'but', 'or', 'if', 'because', 'as', 'until', 'while', 'of', 'at', 'by', 
    'for', 'with', 'about', 'against', 'between', 'into', 'through', 'during', 'before', 'after', 
    'above', 'below', 'to', 'from', 'up', 'down', 'in', 'out', 'on', 'off', 'over', 'under', 'again', 
    'further', 'then', 'once', 'here', 'there', 'when', 'where', 'why', 'how', 'all', 'any', 'both', 
    'each', 'few', 'more', 'most', 'other', 'some', 'such', 'no', 'nor', 'not', 'only', 'own', 'same', 
    'so', 'than', 'too', 'very', 'can', 'will', 'just', 'should', 'would', 'could', 'may', 'might', 
    'must', 'shall', 'should', 'i', 'me', 'my', 'myself', 'we', 'our', 'ours', 'ourselves', 'you', 
    'your', 'yours', 'yourself', 'yourselves', 'he', 'him', 'his', 'himself', 'she', 'her', 'hers', 
    'herself', 'it', 'its', 'itself', 'they', 'them', 'their', 'theirs', 'themselves', 'what', 'which', 
    'who', 'whom', 'this', 'that', 'these', 'those', 'am'
}

def stem_word(word):
    word = word.lower().strip()
    if len(word) <= 3:
        return word
    
    replacements = {
        'thinning': 'thin',
        'thins': 'thin',
        'shedding': 'shed',
        'sheds': 'shed',
        'smoking': 'smoke',
        'smokes': 'smoke',
        'washing': 'wash',
        'washes': 'wash',
        'eating': 'eat',
        'eats': 'eat',
        'foods': 'food',
        'causes': 'cause',
        'causing': 'cause',
        'treatments': 'treatment',
        'treating': 'treat',
        'treats': 'treat',
        'preventing': 'prevent',
        'prevention': 'prevent',
        'prevents': 'prevent',
        'genetics': 'gene',
        'genetic': 'gene',
        'hormones': 'hormone',
        'vitamins': 'vitamin',
        'follicles': 'follicle',
        'transplants': 'transplant',
        'transplanting': 'transplant',
        'remedies': 'remedy',
        'injections': 'injection',
        'inquiry': 'inquire',
        'inquiries': 'inquire',
        'alopecia': 'alopecia',
        'areata': 'areata',
        'androgenetic': 'androgenetic',
        'baldness': 'bald',
        'balding': 'bald',
        'growth': 'grow',
        'growing': 'grow',
        'grows': 'grow',
        'nutrition': 'nutrit',
        'nutritional': 'nutrit',
        'dietary': 'diet',
        'diets': 'diet',
        'sleeping': 'sleep',
        'sleeps': 'sleep',
        'stressful': 'stress',
        'stressed': 'stress',
        'stresses': 'stress',
        'anxieties': 'anxiety',
        'anxious': 'anxiety',
        'inherited': 'inherit',
        'inheriting': 'inherit',
        'inheritance': 'inherit',
        'healthier': 'healthy',
        'healthy': 'health',
        'hygiene': 'hygiene',
        'hygienic': 'hygiene',
        'diagnose': 'diagnos',
        'diagnosed': 'diagnos',
        'diagnosing': 'diagnos',
        'diagnosis': 'diagnos',
        'diagnostics': 'diagnos'
    }
    
    if word in replacements:
        return replacements[word]
        
    if word.endswith('sses'):
        return word[:-2]
    if word.endswith('ies'):
        return word[:-3] + 'y'
    if word.endswith('ss'):
        return word
    if word.endswith('s') and not word.endswith('ss') and not word.endswith('us') and not word.endswith('is'):
        word = word[:-1]
    if word.endswith('ing'):
        word = word[:-3]
        if word.endswith('at') or word.endswith('bl') or word.endswith('iz'):
            word += 'e'
    elif word.endswith('ed'):
        word = word[:-2]
        if word.endswith('at') or word.endswith('bl') or word.endswith('iz'):
            word += 'e'
    elif word.endswith('ational'):
        word = word[:-7] + 'ate'
    elif word.endswith('tional'):
        word = word[:-6] + 'tion'
    elif word.endswith('ation'):
        word = word[:-5] + 'ate'
    elif word.endswith('al') and len(word) > 4:
        word = word[:-2]
    elif word.endswith('ly') and len(word) > 4:
        word = word[:-2]
    elif word.endswith('ive') and len(word) > 5:
        word = word[:-3] + 'e'
        
    return word

def custom_tokenizer(text):
    import re
    words = re.findall(r'\b\w+\b', text.lower())
    tokens = []
    for w in words:
        if w not in STOP_WORDS:
            stemmed = stem_word(w)
            if stemmed:
                tokens.append(stemmed)
    return tokens

def correct_typos(text):
    import difflib
    canonical_keywords = [
        'stress', 'smoking', 'nicotine', 'tobacco', 'diet', 'nutrition', 'protein', 'iron', 'vitamin', 
        'biotin', 'zinc', 'sleep', 'insomnia', 'genetics', 'genetic', 'family', 'hereditary', 'hormone', 
        'hormones', 'dht', 'minoxidil', 'rogaine', 'finasteride', 'propecia', 'prp', 'transplant', 
        'surgery', 'fue', 'fut', 'rosemary', 'massage', 'shampoo', 'wash', 'washing', 'anagen', 
        'catagen', 'telogen', 'density', 'alopecia', 'areata', 'androgenetic', 'pattern', 'baldness', 
        'bald', 'thinning', 'shedding', 'treatment', 'treatments', 'causes', 'cause'
    ]
    
    words = text.lower().split()
    corrected_words = []
    for w in words:
        clean_w = ''.join(c for c in w if c.isalnum())
        if not clean_w:
            corrected_words.append(w)
            continue
        
        if len(clean_w) >= 4 and clean_w not in STOP_WORDS:
            matches = difflib.get_close_matches(clean_w, canonical_keywords, n=1, cutoff=0.75)
            if matches:
                corrected_words.append(w.replace(clean_w, matches[0]))
                continue
        corrected_words.append(w)
    return ' '.join(corrected_words)


class HairLossQAEngine:
    def __init__(self):
        # Static Q&A database mapping clinical fields to easy-to-understand explanations
        self.qa_data = [
            {
                "id": "greetings",
                "questions": [
                    "hello", "hi", "hey", "greetings", "good morning", "good afternoon", "good evening",
                    "who are you", "what is your name", "what do you do", "introduce yourself", "how can you help me",
                    "help me", "intro", "welcome"
                ],
                "answer": (
                    "Hello! I am your friendly Hair Loss AI Assistant, specialized in hair loss, scalp health, and explaining your diagnostics.\n\n"
                    "I can help answer questions about:\n"
                    "- **Hair Loss Conditions** (like Alopecia Areata or Androgenetic Alopecia)\n"
                    "- **Causes** (like genetics, stress, smoking, diet, sleep, or hormones)\n"
                    "- **Hair Care & Scalp Hygiene** (like the hair growth cycle and routine care)\n"
                    "- **Treatments** (like Minoxidil, Finasteride, PRP, transplants, or natural remedies)\n"
                    "- **Prevention** (healthy lifestyle changes)\n"
                    "- **Your Prediction Results** (interpreting classification, confidence, and risk levels)\n\n"
                    "If you have run a Hair Analysis in this session, I will automatically use your results to explain your case in simple terms! How can I support you today?"
                )
            },
            {
                "id": "hairloss_definition",
                "questions": [
                    "what is hairloss", "what is hair loss", "what does hair loss mean", "explain hair loss",
                    "meaning of hair loss", "definition of hair loss", "tell me about hair loss", "hair loss", "hairloss"
                ],
                "answer": (
                    "Hair loss is a condition in which a person loses hair from the scalp or other parts of the body. "
                    "It can happen gradually or suddenly and may be temporary or permanent.\n\n"
                    "Common causes of hair loss include:\n"
                    "- Genetics (family history)\n"
                    "- Stress\n"
                    "- Hormonal changes\n"
                    "- Poor diet or vitamin deficiencies\n"
                    "- Certain illnesses or medications\n"
                    "- Smoking and unhealthy lifestyle habits\n\n"
                    "Some common types of hair loss are:\n"
                    "- **Androgenetic Alopecia (AGA)**: Pattern hair loss caused mainly by genetics and hormones.\n"
                    "- **Alopecia Areata (AA)**: An autoimmune condition that causes patchy hair loss.\n"
                    "- **Normal condition**: Healthy scalp with no significant hair loss.\n\n"
                    "Many forms of hair loss can be managed or treated, depending on the cause. "
                    "If hair loss is severe or worsening, consulting a dermatologist is recommended."
                )
            },
            {
                "id": "stress",
                "questions": [
                    "does stress cause hair loss", "can stress make your hair fall out", "is hair loss caused by stress",
                    "tell me about stress and hair loss", "stress-related hair loss", "how does anxiety affect hair",
                    "emotional stress thinning", "stress hair fall", "can depression cause hair loss", "work stress hair",
                    "does stress affect hair growth", "stress causes hair loss"
                ],
                "answer": (
                    "Yes. Stress can contribute to hair loss.\n\n"
                    "When stress levels are high, the hair growth cycle becomes disrupted, causing more hair to enter the shedding phase.\n\n"
                    "### Common Sources of Stress\n\n"
                    "- Emotional stress\n"
                    "- Anxiety\n"
                    "- Depression\n"
                    "- Lack of sleep\n"
                    "- Physical illness\n\n"
                    "### Signs\n\n"
                    "- Excessive hair shedding\n"
                    "- Hair becoming thinner\n"
                    "- More hair falling out while washing or combing\n\n"
                    "### How to Reduce Stress\n\n"
                    "✅ Exercise regularly\n\n"
                    "✅ Sleep 7–9 hours\n\n"
                    "✅ Practice meditation or prayer\n\n"
                    "✅ Spend time relaxing\n\n"
                    "✅ Eat healthy foods\n\n"
                    "Managing stress often helps hair recover over time."
                )
            },
            {
                "id": "smoking",
                "questions": [
                    "does smoking cause hair loss", "is smoking bad for hair", "smoking and hair thinning",
                    "does nicotine affect hair growth", "cigarette hair loss", "tobacco and scalp health",
                    "does vaping cause hair loss", "vape hair thinning", "smoking tobacco"
                ],
                "answer": (
                    "Yes. Smoking reduces blood circulation and oxygen supply to hair follicles, "
                    "which may contribute to hair thinning and hair loss over time."
                )
            },
            {
                "id": "diet",
                "questions": [
                    "what foods help hair growth", "best diet for hair health", "does poor diet cause hair loss",
                    "vitamin deficiency and hair loss", "iron deficiency hair shedding", "protein and hair growth",
                    "zinc biotin for hair", "vitamins for hair loss", "iron deficiency", "protein deficiency",
                    "eating habits hair thinning", "what should i eat for hair growth", "diet and hair health", "hair nutrition"
                ],
                "answer": (
                    "Hair needs nutrients to grow strong and healthy. Eating a balanced diet can improve hair health and reduce hair thinning.\n\n"
                    "## Protein-Rich Foods\n\n"
                    "Hair is mainly made of protein, so protein is essential.\n\n"
                    "Examples:\n"
                    "- Eggs\n"
                    "- Fish\n"
                    "- Chicken\n"
                    "- Beans\n"
                    "- Lentils\n"
                    "- Yogurt\n\n"
                    "## Iron-Rich Foods\n\n"
                    "Iron helps carry oxygen to hair follicles.\n\n"
                    "Examples:\n"
                    "- Spinach\n"
                    "- Red meat\n"
                    "- Liver\n"
                    "- Beans\n"
                    "- Broccoli\n\n"
                    "## Vitamin C Foods\n\n"
                    "Vitamin C helps the body absorb iron.\n\n"
                    "Examples:\n"
                    "- Oranges\n"
                    "- Lemons\n"
                    "- Strawberries\n"
                    "- Tomatoes\n\n"
                    "## Omega-3 Fatty Acids\n\n"
                    "These nourish the scalp and support hair growth.\n\n"
                    "Examples:\n"
                    "- Salmon\n"
                    "- Tuna\n"
                    "- Sardines\n"
                    "- Walnuts\n\n"
                    "## Zinc-Rich Foods\n\n"
                    "Zinc helps repair hair tissue.\n\n"
                    "Examples:\n"
                    "- Nuts\n"
                    "- Seeds\n"
                    "- Meat\n"
                    "- Seafood\n\n"
                    "## Vitamin D Sources\n\n"
                    "Low vitamin D levels may contribute to hair loss.\n\n"
                    "Sources:\n"
                    "- Sunlight\n"
                    "- Eggs\n"
                    "- Fish\n"
                    "- Milk\n\n"
                    "### Foods to Limit\n\n"
                    "❌ Excess sugar\n\n"
                    "❌ Processed foods\n\n"
                    "❌ Smoking\n\n"
                    "❌ Excess alcohol"
                )
            },
            {
                "id": "sleep",
                "questions": [
                    "does lack of sleep cause hair loss", "sleep and hair growth", "insomnia hair thinning",
                    "how many hours of sleep for hair", "poor sleep shedding", "no sleep hair fall", "sleeping habits",
                    "insomnia and hair loss", "can lack of sleep make hair fall"
                ],
                "answer": (
                    "Getting enough sleep is vital for healthy hair. When you are asleep, your body goes into repair mode, releasing growth "
                    "hormones and enzymes that promote cell division and hair follicle growth.\n\n"
                    "A chronic lack of sleep increases your stress levels and raises cortisol (the stress hormone), which can shock hair follicles "
                    "into a resting state. Sleeping less than 7 hours a night also slows down blood flow to the scalp, leading to weaker hair growth. "
                    "Aim for 7 to 8 hours of quality sleep every night."
                )
            },
            {
                "id": "genetics",
                "questions": [
                    "is hair loss genetic", "family history of baldness", "inheriting hair loss", "genetic hair thinning",
                    "male pattern baldness parents", "am i going bald because of my dad", "hereditary hair loss", "genetic causes",
                    "is pattern baldness hereditary"
                ],
                "answer": (
                    "Genetics is the most common cause of hair loss, responsible for pattern baldness. If your mother, father, or other close "
                    "relatives have experienced hair thinning, you carry a higher risk of inheriting it too.\n\n"
                    "This genetic trait makes your hair follicles extra sensitive to a hormone called DHT. When exposed to DHT, sensitive follicles "
                    "slowly shrink over the years, making each new hair thinner and shorter until the follicle stops growing hair altogether. "
                    "While you cannot change your genes, treatments like Minoxidil and Finasteride can block these effects and help protect your hair."
                )
            },
            {
                "id": "hormones",
                "questions": [
                    "how do hormones affect hair loss", "does dht cause hair loss", "aging and hair thinning",
                    "thyroid hair shedding", "menopause hair loss", "hormonal hair loss causes", "dht blocker",
                    "does age cause hair loss", "hair loss when getting older", "hormone imbalance hair"
                ],
                "answer": (
                    "Hormones and age are key drivers of hair loss. As we get older, our hair naturally becomes finer, grows more slowly, "
                    "and sheds more easily. This is a normal part of the aging process.\n\n"
                    "Hormonal shifts also play a major role. An imbalance in thyroid hormones, changes after pregnancy, or menopause can trigger "
                    "sudden hair shedding. In male and female pattern baldness, a hormone byproduct called DHT is the specific culprit that causes "
                    "hair follicles to shrink."
                )
            },
            {
                "id": "minoxidil",
                "questions": [
                    "what is minoxidil", "does minoxidil grow hair", "how to use rogaine", "minoxidil side effects",
                    "topical minoxidil results", "does rogaine work", "how long to use minoxidil", "use of minoxidil"
                ],
                "answer": (
                    "Minoxidil (often known by the brand name Rogaine) is an over-the-counter treatment that you apply directly to your scalp "
                    "as a liquid or foam. It is FDA-approved for both men and women.\n\n"
                    "It works by widening blood vessels, which improves blood circulation in the scalp. This allows more oxygen, blood, and nutrients "
                    "to reach shrinking hair follicles, helping them grow thicker and stronger. It takes about 3 to 6 months of daily use to see results. "
                    "It is a continuous treatment—if you stop using it, any hair you saved or grew will eventually fall out."
                )
            },
            {
                "id": "finasteride",
                "questions": [
                    "what is finasteride", "does finasteride block dht", "how to take propecia", "finasteride for hair loss",
                    "is finasteride safe", "finasteride results", "finasteride side effects", "use of finasteride"
                ],
                "answer": (
                    "Finasteride (commonly known as Propecia) is a prescription pill taken once daily. It is FDA-approved for men experiencing "
                    "male pattern baldness.\n\n"
                    "It works by blocking the enzyme that converts testosterone into DHT (the hormone responsible for shrinking hair follicles). "
                    "By lowering DHT levels in the scalp, Finasteride slows down hair loss and helps hair grow back. It is highly effective but must "
                    "be taken consistently to maintain results. It is not approved for women who are pregnant or planning to become pregnant."
                )
            },
            {
                "id": "prp",
                "questions": [
                    "what is prp therapy", "platelet rich plasma hair growth", "prp scalp injections",
                    "does prp work for hair loss", "prp treatment sessions", "platelet-rich plasma", "prp injections"
                ],
                "answer": (
                    "PRP (Platelet-Rich Plasma) therapy is a medical treatment used to stimulate hair growth. A doctor draws a small amount "
                    "of your own blood, spins it in a centrifuge machine to separate and concentrate the platelets, and then injects this platelet-rich "
                    "plasma back into the thinning areas of your scalp.\n\n"
                    "Platelets contain natural growth factors that help repair damaged hair follicles, increase blood circulation, and stimulate "
                    "inactive follicles to start growing hair again. It usually requires 3 to 4 initial monthly sessions, followed by maintenance "
                    "sessions once or twice a year."
                )
            },
            {
                "id": "transplant",
                "questions": [
                    "what is a hair transplant", "fue fut surgery", "hair transplant cost safety",
                    "does transplanted hair grow", "hair graft surgery recovery", "surgical hair restoration", "hair transplant"
                ],
                "answer": (
                    "A hair transplant is a permanent surgical procedure. A specialized surgeon extracts healthy, DHT-resistant hair follicles "
                    "from the back or sides of your head (the donor area) and carefully implants them into the thinning or bald areas (the recipient area).\n\n"
                    "There are two main methods:\n"
                    "- **FUE (Follicular Unit Extraction)**: Follicles are taken out individually, leaving tiny, almost invisible scars.\n"
                    "- **FUT (Follicular Unit Transplantation)**: A strip of scalp is removed and divided into grafts, leaving a linear scar.\n\n"
                    "Transplanted hair grows naturally and stays permanently, though the procedure is costly and requires proper recovery care."
                )
            },
            {
                "id": "natural",
                "questions": [
                    "natural remedies for hair loss", "does rosemary oil grow hair", "scalp massage for thinning",
                    "essential oils for hair", "home remedies for baldness", "natural way to stop hair fall", "natural treatment",
                    "rosemary oil results", "natural growth remedies"
                ],
                "answer": (
                    "If you prefer a natural approach or want to support medical treatments, try these options:\n\n"
                    "- **Rosemary Oil**: Studies suggest that applying rosemary oil to the scalp can improve blood circulation and stimulate hair growth "
                    "similar to low-strength Minoxidil.\n"
                    "- **Scalp Massage**: Massaging your scalp gently for 4-5 minutes daily stretches hair follicle cells, encouraging thicker hair growth.\n"
                    "- **Essential Oils**: Peppermint oil and pumpkin seed oil have also shown promising results in supporting hair thickness.\n"
                    "- **Lifestyle Changes**: Avoid tight hairstyles that cause traction, reduce high-heat blow drying, and eat a clean diet."
                )
            },
            {
                "id": "prevention",
                "questions": [
                    "can hair loss be prevented", "how can i improve my hair health", "how to stop hair fall",
                    "ways to protect hair thinning", "preventing baldness habits", "how to grow hair stronger",
                    "prevention of hair loss", "how to keep hair healthy", "prevent hair fall", "improve hair health",
                    "healthy hair tips", "tips for healthy hair"
                ],
                "answer": (
                    "Improving your hair health and preventing hair loss involves taking care of both your scalp and your overall health. Healthy hair starts with healthy habits.\n\n"
                    "## 🥗 Eat Nutritious Foods\n\n"
                    "Hair needs the right nutrients to grow strong and healthy:\n"
                    "- **Protein**: Eggs, chicken, fish, beans, lentils, and yogurt. Since hair is mainly made of protein, it is essential.\n"
                    "- **Iron**: Spinach, red meat, liver, beans, and broccoli. Iron helps red blood cells carry oxygen to your hair follicles.\n"
                    "- **Vitamins**: Fruits, vegetables, nuts, and sources of Vitamin A, C, D, and E.\n"
                    "- **Omega-3 Fatty Acids**: Salmon, tuna, sardines, and walnuts to nourish the scalp.\n"
                    "- **Zinc**: Zinc helps repair hair tissue. Found in nuts, seeds, meat, and seafood.\n\n"
                    "## 😴 Sleep Well\n\n"
                    "Aim for **7–9 hours of sleep every night.** Good sleep helps the body repair and supports healthy hair growth cycles.\n\n"
                    "## 💧 Stay Hydrated\n\n"
                    "Drink enough water daily. Dehydration can dry out the scalp and affect hair health.\n\n"
                    "## 🚭 Avoid Smoking\n\n"
                    "Smoking reduces oxygen and blood flow reaching hair follicles, which can weaken hair growth.\n\n"
                    "## 🧘 Manage Stress\n\n"
                    "Stress can contribute to hair shedding. To keep your stress levels in check, try:\n"
                    "- Walking and regular exercise\n"
                    "- Meditation or deep breathing\n"
                    "- Spending time relaxing with family and friends\n"
                    "- Engaging in relaxing hobbies\n\n"
                    "## 🧴 Take Care of Your Hair\n\n"
                    "- Use mild shampoo.\n"
                    "- Avoid excessive heat styling.\n"
                    "- Avoid harsh chemicals.\n"
                    "- Avoid very tight hairstyles.\n"
                    "- Keep your scalp clean.\n\n"
                    "## 🩺 Treat Underlying Problems\n\n"
                    "Hair loss may result from:\n"
                    "- Iron deficiency\n"
                    "- Thyroid disorders\n"
                    "- Hormonal imbalances\n"
                    "- Medical conditions\n\n"
                    "Treating the underlying cause can improve hair growth.\n\n"
                    "## 🏃 Exercise Regularly\n\n"
                    "Exercise improves overall blood circulation, delivering oxygen and nutrients to hair follicles.\n\n"
                    "---\n\n"
                    "## 🛡️ Can Hair Loss Be Prevented?\n\n"
                    "Not all hair loss can be prevented, especially genetic hair loss. However, many causes can be reduced or managed.\n\n"
                    "---\n\n"
                    "## 📅 When Should You See a Dermatologist?\n\n"
                    "Consult a doctor if:\n"
                    "- Hair loss is sudden.\n"
                    "- Bald patches appear.\n"
                    "- Hair shedding becomes excessive.\n"
                    "- Hair loss worsens over time.\n"
                    "- Home treatments are not helping."
                )
            },
            {
                "id": "hygiene",
                "questions": [
                    "how often to wash hair", "best shampoo scalp hygiene", "greasy scalp and hair loss",
                    "cleaning hair follicles", "healthy scalp washing routine", "scalp hygiene", "wash routine",
                    "dirty scalp hair loss", "shampoo frequency"
                ],
                "answer": (
                    "Good scalp hygiene is critical because a clean scalp supports healthy hair growth. Here is a simple, healthy routine:\n\n"
                    "- **Wash Regularly**: Wash your hair 2 to 3 times a week (or more if you have an oily scalp) with a gentle shampoo to remove dirt, sweat, and excess oil (sebum).\n"
                    "- **Be Gentle**: Avoid rubbing your scalp too hard. Use lukewarm water instead of hot water, which can dry out your skin.\n"
                    "- **Avoid Clogging**: Do not apply heavy conditioners or styling gels directly onto your scalp, as this can block hair follicles.\n"
                    "- **Air Dry**: Let your hair air dry when possible, or use a low heat setting to prevent drying out your scalp."
                )
            },
            {
                "id": "cycle",
                "questions": [
                    "what is the hair growth cycle", "anagen catagen telogen phases", "how fast does hair grow",
                    "stages of hair follicle life", "hair growth phase", "resting phase", "telogen stage"
                ],
                "answer": (
                    "Every hair on your head grows in a natural cycle that consists of three main phases:\n\n"
                    "1. **Anagen (Growth Phase)**: This is the active growing phase where hair cells divide rapidly. It lasts between 2 to 7 years. "
                    "About 85-90% of your hair is in this phase at any given time.\n"
                    "2. **Catagen (Transition Phase)**: The hair stops growing and detaches from its blood supply. This phase lasts for 2 to 3 weeks.\n"
                    "3. **Telogen (Resting & Shedding Phase)**: The hair rests for about 3 months before naturally falling out so a new hair can "
                    "start growing in its place. Shedding 50-100 telogen hairs daily is completely normal."
                )
            },
            {
                "id": "density",
                "questions": [
                    "what is hair density", "increase hair density", "density vs thickness", "protect hair follicle density",
                    "how to get dense hair", "hair density meaning"
                ],
                "answer": (
                    "Hair density refers to how many hair strands grow per square inch of your scalp. It is different from hair thickness (which "
                    "is the diameter of a single strand). Hair density is determined by the number of active follicles on your scalp.\n\n"
                    "You can protect and improve your hair density by keeping your scalp clean, avoiding heavy styling products that clog follicles, "
                    "and addressing any early signs of thinning with treatments like Minoxidil, which help stimulate blood flow to inactive follicles."
                )
            },
            {
                "id": "areata",
                "questions": [
                    "what is alopecia areata", "patchy hair loss", "smooth round bald spots",
                    "immune system attacks hair follicles", "alopecia areata causes", "patchy bald spots"
                ],
                "answer": (
                    "Alopecia Areata (AA) is an autoimmune condition where the body's immune system attacks hair follicles.\n\n"
                    "### Symptoms\n\n"
                    "- Round or patchy bald spots\n"
                    "- Sudden hair loss\n"
                    "- Hair loss on scalp, beard, eyebrows, or eyelashes\n\n"
                    "### Causes\n\n"
                    "The exact cause is unknown, but it may involve:\n"
                    "- Genetics\n"
                    "- Immune system problems\n"
                    "- Stress\n\n"
                    "### Is It Permanent?\n\n"
                    "Not always. Many people experience hair regrowth, but the condition can return.\n\n"
                    "### Treatment Options\n\n"
                    "- Corticosteroid injections\n"
                    "- Minoxidil\n"
                    "- PRP therapy\n"
                    "- Immunotherapy\n\n"
                    "A dermatologist can recommend the most suitable treatment."
                )
            },
            {
                "id": "androgenetic",
                "questions": [
                    "what is androgenetic alopecia", "what is aga", "genetic hair loss pattern baldness",
                    "male pattern baldness reasons", "female pattern thinning", "pattern baldness causes"
                ],
                "answer": (
                    "Androgenetic Alopecia (AGA) is the most common form of hair loss. It is often called Male Pattern Baldness or Female Pattern Hair Loss.\n\n"
                    "### Causes\n\n"
                    "Mainly caused by:\n"
                    "- Genetics\n"
                    "- Hormones (DHT)\n\n"
                    "### Symptoms in Men\n\n"
                    "- Receding hairline\n"
                    "- Hair thinning at the crown\n"
                    "- Gradual baldness\n\n"
                    "### Symptoms in Women\n\n"
                    "- Hair thinning on the top of the scalp\n"
                    "- Wider hair part\n"
                    "- Reduced hair density\n\n"
                    "### Treatment Options\n\n"
                    "- **Minoxidil**: Helps stimulate hair growth.\n"
                    "- **Finasteride**: Blocks DHT and slows hair loss (mainly for men).\n"
                    "- **PRP Therapy**: Uses growth factors from the patient's blood to stimulate hair follicles.\n"
                    "- **Hair Transplant**: Moves healthy follicles to areas with hair loss.\n"
                    "- **Healthy Lifestyle**: Good diet and stress management can help maintain healthy hair."
                )
            },
            {
                "id": "normal",
                "questions": [
                    "normal hair condition", "healthy hair scalp", "how do i know if my hair is healthy", "signs of normal hair",
                    "healthy hair structure", "healthy scalp habits"
                ],
                "answer": (
                    "A **Normal/Healthy Hair** condition means your scalp and hair follicles show no signs of active disease or pattern hair loss. "
                    "Your hair density is in the normal range, and your follicles are producing strong, healthy hair strands.\n\n"
                    "Keep in mind that shedding 50 to 100 hairs a day is completely normal and part of the natural hair growth cycle. "
                    "To maintain healthy hair, wash your scalp regularly, manage stress, get enough sleep, and eat a balanced diet."
                )
            },
            {
                "id": "thinning_shedding_diff",
                "questions": [
                    "difference between thinning and shedding", "hair fall vs hair thinning", "am i shedding or thinning",
                    "shedding vs thinning hair", "hair shedding versus thinning", "hair thinning and shedding"
                ],
                "answer": (
                    "It's important to understand the difference between **hair thinning** and **hair shedding**:\n\n"
                    "- **Hair Shedding**: This is when you lose hair from the root, often losing more than the normal 100 hairs a day. It is usually "
                    "triggered by a major stressor, illness, hormone shifts (like pregnancy), or rapid weight loss. It is temporary, and hair "
                    "usually regrows once the trigger is resolved.\n"
                    "- **Hair Thinning**: This is when individual hair strands grow back thinner and finer over time, which is the hallmark of "
                    "pattern baldness. It is gradual and progressive, driven by genetics and hormones.\n\n"
                    "Identifying the type of loss helps in choosing the right path forward, which may include lifestyle changes or topical treatments."
                )
            },
            {
                "id": "general_causes",
                "questions": [
                    "what causes hair loss", "why do we lose hair", "reasons for thinning hair", "causes of baldness",
                    "what makes hair fall out", "why am i losing hair", "why does hair fall", "reasons of hair loss"
                ],
                "answer": (
                    "Hair loss can happen for many reasons. Sometimes it is caused by one factor, and sometimes several factors work together.\n\n"
                    "### 1. Genetics (Family History)\n\n"
                    "The most common cause of hair loss is genetics. If your parents or grandparents experienced hair loss, you may also develop it. This condition is called **Androgenetic Alopecia (AGA)**.\n\n"
                    "### 2. Stress\n\n"
                    "Physical or emotional stress can cause temporary hair shedding. Examples include:\n"
                    "- Exams\n"
                    "- Work pressure\n"
                    "- Anxiety\n"
                    "- Illness\n"
                    "- Surgery\n\n"
                    "### 3. Hormonal Changes\n\n"
                    "Hormones play an important role in hair growth. Hair loss may occur due to:\n"
                    "- Pregnancy\n"
                    "- Menopause\n"
                    "- Thyroid disorders\n"
                    "- Hormonal imbalances\n\n"
                    "### 4. Poor Diet\n\n"
                    "Hair needs nutrients to grow. Lack of:\n"
                    "- Protein\n"
                    "- Iron\n"
                    "- Zinc\n"
                    "- Vitamin D\n"
                    "- Vitamin B12\n\n"
                    "can lead to hair thinning and hair loss.\n\n"
                    "### 5. Smoking\n\n"
                    "Smoking reduces blood flow and oxygen supply to hair follicles, which can weaken hair growth.\n\n"
                    "### 6. Medical Conditions\n\n"
                    "Certain diseases may cause hair loss, including:\n"
                    "- Alopecia Areata\n"
                    "- Thyroid disease\n"
                    "- Diabetes\n"
                    "- Scalp infections\n\n"
                    "### 7. Medications\n\n"
                    "Some medicines for:\n"
                    "- High blood pressure\n"
                    "- Cancer\n"
                    "- Depression\n\n"
                    "may cause hair shedding."
                )
            },
            {
                "id": "general_treatments",
                "questions": [
                    "what treatments are available", "how to cure hair loss", "how to treat thinning", "treatments for baldness",
                    "options for hair regrowth", "can hair loss be treated", "hair restoration remedies", "how to grow hair back", "available treatments"
                ],
                "answer": (
                    "Treatment depends on the type and cause of hair loss.\n\n"
                    "## 1. Minoxidil\n\n"
                    "- Available as liquid or foam.\n"
                    "- Helps stimulate hair growth.\n"
                    "- Suitable for both men and women.\n"
                    "- Requires regular use.\n\n"
                    "## 2. Finasteride\n\n"
                    "- Mainly used for men.\n"
                    "- Helps block DHT hormone.\n"
                    "- Can slow hair loss and promote regrowth.\n\n"
                    "## 3. PRP Therapy\n\n"
                    "Platelet-Rich Plasma therapy uses your own blood to stimulate hair follicles.\n\n"
                    "Benefits:\n"
                    "- Non-surgical\n"
                    "- Improves hair thickness\n\n"
                    "## 4. Hair Transplant\n\n"
                    "Healthy hair follicles are moved from one area to another.\n\n"
                    "Suitable for:\n"
                    "- Pattern baldness\n"
                    "- Advanced hair loss\n\n"
                    "## 5. Corticosteroids\n\n"
                    "Often used for Alopecia Areata.\n\n"
                    "Can be given as:\n"
                    "- Injections\n"
                    "- Creams\n"
                    "- Tablets\n\n"
                    "## 6. Lifestyle Changes\n\n"
                    "- Healthy diet\n"
                    "- Good sleep\n"
                    "- Stress management\n"
                    "- Avoid smoking\n"
                    "- Exercise regularly"
                )
            },
            {
                "id": "dev_task_specification",
                "questions": [
                    "what is the task", "what is your task", "task details", "task description", "upgrade rules", "what are the rules", 
                    "technical requirements", "knowledge areas", "system goal", "implementation requirements", "development task", 
                    "project scope", "what are the categories"
                ],
                "answer": (
                    "**TASK: Upgrade ONLY the AI Assistant module of my existing Hair Loss Prediction and Classification System.**\n\n"
                    "DO NOT modify, remove, rename, or break any existing files, APIs, models, routes, database tables, frontend pages, "
                    "authentication, dashboard, prediction pipeline, or other components.\n\n"
                    "### IMPORTANT RULES:\n"
                    "- Preserve the current architecture and functionality.\n"
                    "- Keep all existing CNN, Random Forest, and SVM models unchanged.\n"
                    "- Do not change UI design, database schema, or API endpoints unless absolutely necessary for the assistant module.\n"
                    "- Do not remove or overwrite existing code.\n"
                    "- Add new files only when needed.\n"
                    "- Ensure backward compatibility.\n\n"
                    "### GOAL:\n"
                    "Transform the AI Assistant into a domain-specific Hair Loss Expert capable of answering a wide range of questions about hair loss.\n\n"
                    "### KNOWLEDGE AREAS:\n"
                    "1. **Hair loss types**:\n"
                    "   - Androgenetic Alopecia\n"
                    "   - Alopecia Areata\n"
                    "   - Telogen Effluvium\n"
                    "   - Traction Alopecia\n"
                    "   - Anagen Effluvium\n"
                    "   - Scarring Alopecia\n"
                    "2. **Causes**:\n"
                    "   - Genetics\n"
                    "   - Hormonal imbalance\n"
                    "   - Stress\n"
                    "   - Diet and nutrition\n"
                    "   - Vitamin deficiencies\n"
                    "   - Medical conditions\n"
                    "   - Medications\n"
                    "   - Pregnancy\n"
                    "   - Aging\n"
                    "3. **Symptoms**\n"
                    "4. **Diagnosis methods**\n"
                    "5. **Treatments**:\n"
                    "   - Minoxidil\n"
                    "   - Finasteride\n"
                    "   - PRP therapy\n"
                    "   - Hair transplant\n"
                    "   - Laser therapy\n"
                    "   - Lifestyle modifications\n"
                    "6. **Prevention**\n"
                    "7. **Hair growth cycle**\n"
                    "8. **Nutrition and vitamins**\n"
                    "9. **Scalp care**\n"
                    "10. **Frequently asked questions**\n\n"
                    "### IMPLEMENTATION REQUIREMENTS:\n"
                    "1. Create a dedicated AI Assistant service.\n"
                    "2. Add a knowledge base using JSON files.\n"
                    "3. Include at least 1000 FAQ entries and categories.\n"
                    "4. Implement semantic search for finding relevant answers.\n"
                    "5. Use Gemini API/OpenAI API if available.\n"
                    "6. If API fails, use local FAQ retrieval.\n"
                    "7. Maintain conversation memory.\n"
                    "8. Provide concise, evidence-based responses.\n"
                    "9. Include a disclaimer that the assistant is not a replacement for a dermatologist.\n\n"
                    "### QUESTION CATEGORIES:\n"
                    "- Causes\n"
                    "- Symptoms\n"
                    "- Diagnosis\n"
                    "- Treatments\n"
                    "- Prevention\n"
                    "- Nutrition\n"
                    "- Lifestyle\n"
                    "- Stress\n"
                    "- Genetics\n"
                    "- Hair care\n"
                    "- Medications\n"
                    "- Hair growth\n\n"
                    "### EXAMPLES OF QUESTIONS:\n"
                    "- \"What causes hair loss?\"\n"
                    "- \"Can stress cause hair loss?\"\n"
                    "- \"Which vitamin deficiency causes hair loss?\"\n"
                    "- \"Is Minoxidil safe?\"\n"
                    "- \"How long does Telogen Effluvium last?\"\n"
                    "- \"What foods help hair growth?\"\n"
                    "- \"Can dandruff cause hair loss?\"\n"
                    "- \"Does shampoo cause hair loss?\"\n"
                    "- \"Can hair grow back naturally?\"\n\n"
                    "### TECHNICAL REQUIREMENTS:\n"
                    "- Use clean modular code.\n"
                    "- Add comments.\n"
                    "- Add error handling.\n"
                    "- Preserve all current prediction and classification features.\n"
                    "- Do not modify CNN, Random Forest, or SVM logic.\n"
                    "- Do not break existing routes or dashboard.\n"
                    "- Ensure all current features continue working exactly as before.\n\n"
                    "### FINAL REQUIREMENT:\n"
                    "Before changing anything, analyze the entire project and understand dependencies. Only extend the AI Assistant functionality without affecting any other module."
                )
            }
        ]

        # Flatten questions and map to answers
        self.flat_questions = []
        self.answer_mapping = []
        for item in self.qa_data:
            for q in item["questions"]:
                self.flat_questions.append(q)
                self.answer_mapping.append((item["id"], item["answer"]))

        # Build the Tfidf Vectorizer with custom tokenizer
        from sklearn.feature_extraction.text import TfidfVectorizer
        self.vectorizer = TfidfVectorizer(tokenizer=custom_tokenizer, ngram_range=(1, 2))
        self.tfidf_matrix = self.vectorizer.fit_transform(self.flat_questions)

        # Keyword mapping for fallback matching
        self.specific_keyword_map = {
            'minoxidil': 'minoxidil', 'rogaine': 'minoxidil',
            'finasteride': 'finasteride', 'propecia': 'finasteride',
            'prp': 'prp', 'plasma': 'prp', 'platelet': 'prp',
            'transplant': 'transplant', 'surgery': 'transplant', 'fue': 'transplant', 'fut': 'transplant', 'graft': 'transplant',
            'rosemary': 'natural', 'massage': 'natural',
            'shampoo': 'hygiene', 'shampoos': 'hygiene', 'wash': 'hygiene', 'washing': 'hygiene',
            'anagen': 'cycle', 'catagen': 'cycle', 'telogen': 'cycle',
            'areata': 'areata',
            'androgenetic': 'androgenetic', 'aga': 'androgenetic',
            'dht': 'hormones', 'thyroid': 'hormones', 'menopause': 'hormones',
            'smoking': 'smoking', 'nicotine': 'smoking', 'tobacco': 'smoking', 'vaping': 'smoking', 'vape': 'smoking',
            'insomnia': 'sleep',
            'biotin': 'diet', 'zinc': 'diet',
            'hairloss': 'hairloss_definition'
        }
        
        self.general_keyword_map = {
            'stress': 'stress', 'anxiety': 'stress', 'anxious': 'stress', 'depression': 'stress',
            'sleep': 'sleep',
            'diet': 'diet', 'food': 'diet', 'eat': 'diet', 'eating': 'diet', 'protein': 'diet', 'iron': 'diet', 'vitamin': 'diet', 'nutrition': 'diet',
            'genetic': 'genetics', 'gene': 'genetics', 'family': 'genetics', 'father': 'genetics', 'mother': 'genetics', 'dad': 'genetics', 'mom': 'genetics', 'parent': 'genetics', 'hereditary': 'genetics', 'inherit': 'genetics',
            'prevent': 'prevention', 'prevention': 'prevention', 'protect': 'prevention', 'stop': 'prevention',
            'density': 'density',
            'normal': 'normal', 'healthy': 'normal',
            'thinning': 'thinning_shedding_diff', 'shedding': 'thinning_shedding_diff', 'shed': 'thinning_shedding_diff', 'fall': 'thinning_shedding_diff', 'falling': 'thinning_shedding_diff', 'loss': 'thinning_shedding_diff',
            'cause': 'general_causes', 'causes': 'general_causes',
            'treatment': 'general_treatments', 'treatments': 'general_treatments'
        }

    def match(self, message, threshold=0.25):
        # 1. Apply spelling correction
        corrected = correct_typos(message)
        
        # 2. Match using TF-IDF cosine similarity
        from sklearn.metrics.pairwise import cosine_similarity
        query_vec = self.vectorizer.transform([corrected])
        similarities = cosine_similarity(query_vec, self.tfidf_matrix).flatten()
        max_idx = similarities.argmax()
        max_sim = similarities[max_idx]

        if max_sim >= threshold:
            return self.answer_mapping[max_idx][0], self.answer_mapping[max_idx][1], max_sim

        # 3. Fallback: Keyword matching
        tokens = custom_tokenizer(corrected)
        
        # Check specific keywords first
        for token in tokens:
            if token in self.specific_keyword_map:
                topic_id = self.specific_keyword_map[token]
                for t_id, answer in self.answer_mapping:
                    if t_id == topic_id:
                        return t_id, answer, 0.20

        # Check general keywords second
        for token in tokens:
            if token in self.general_keyword_map:
                topic_id = self.general_keyword_map[token]
                for t_id, answer in self.answer_mapping:
                    if t_id == topic_id:
                        return t_id, answer, 0.15

        return None, None, max_sim

qa_engine = HairLossQAEngine()


@app.route('/api/chat', methods=['POST'])
def chat():
    """AI Assistant chat endpoint — rule-based responses from model context."""
    data = request.get_json()
    message = data.get('message', '').strip().lower()
    session_id = data.get('session_id', 'default')

    # Get last analysis context
    last_analysis = session.get('last_analysis', None)

    # Generate contextual response
    response = _generate_chat_response(message, last_analysis)

    return jsonify({
        'response': response,
        'timestamp': datetime.now().strftime('%I:%M %p'),
        'context': last_analysis
    })


def detect_intent(msg):
    msg = msg.lower()
    if any(x in msg for x in ['treat', 'treatment', 'cure', 'cured', 'remedy', 'remedies', 'fix', 'heal', 'solve', 'stop']):
        return 'treatment'
    if any(x in msg for x in ['cause', 'causes', 'why', 'reason', 'trigger', 'triggers', 'origin']):
        return 'cause'
    if any(x in msg for x in ['genetic', 'hereditary', 'inherit', 'gene', 'genes', 'family', 'parent', 'parents', 'dad', 'mom', 'father', 'mother']):
        return 'genetic'
    if any(x in msg for x in ['prevent', 'prevention', 'preventing', 'avoid', 'protect']):
        return 'prevention'
    if any(x in msg for x in ['permanent', 'temporary', 'grow back', 'regrow', 'forever', 'reversible', 'come back']):
        return 'temporary_vs_permanent'
    return None

def resolve_context(msg, last_topic):
    if not last_topic:
        return msg
    topic_nouns = {
            'hairloss_definition': 'hair loss',
            'areata': 'alopecia areata',
            'androgenetic': 'androgenetic alopecia',
            'normal': 'normal healthy hair',
            'minoxidil': 'minoxidil',
            'finasteride': 'finasteride',
            'prp': 'prp therapy',
            'transplant': 'hair transplant',
            'natural': 'natural remedies',
            'stress': 'stress related hair loss',
            'smoking': 'smoking and hair loss',
            'diet': 'diet and nutrition',
            'sleep': 'sleep and hair loss',
            'genetics': 'genetic hair loss',
            'hormones': 'hormones and dht',
            'hygiene': 'scalp hygiene'
        }
    noun = topic_nouns.get(last_topic, '')
    if not noun:
        return msg
    msg_lower = msg.lower()
    pronouns = [' it ', ' it?', ' it.', ' this ', ' this?', ' this.', ' that ', ' that?', ' that.', ' its ']
    has_pronoun = any(p in f" {msg_lower} " for p in pronouns) or msg_lower.strip() in ['it', 'this', 'that', 'its']
    if has_pronoun:
        resolved = msg_lower.replace(' it ', f" {noun} ").replace(' it?', f" {noun}? ").replace(' it.', f" {noun}. ")
        resolved = resolved.replace(' this ', f" {noun} ").replace(' this?', f" {noun}? ").replace(' this.', f" {noun}. ")
        resolved = resolved.replace(' that ', f" {noun} ").replace(' that?', f" {noun}? ").replace(' that.', f" {noun}. ")
        resolved = resolved.replace(' its ', f" {noun}'s ")
        return resolved
    if len(msg.split()) <= 3:
        return f"{msg} {noun}"
    return msg

def _generate_chat_response(message, context):
    """Generate friendly, easy-to-understand chat responses on hair loss topics in simple English."""
    import re
    from flask import session
    msg = message.strip().lower()

    # Pre-correct typos in the message
    corrected_msg = correct_typos(msg)
    words = set(re.findall(r'\b\w+\b', corrected_msg))

    # Conversational Behavior: Allow simple and friendly everyday conversations
    greetings_map = {
        'hello': "Hello! I'm your Hair Loss AI Assistant. How can I help you with hair health today?",
        'hi': "Hello! I'm your Hair Loss AI Assistant. How can I help you with hair health today?",
        'hey': "Hello! I'm your Hair Loss AI Assistant. How can I help you with hair health today?",
        'good morning': "Good morning! I'm your Hair Loss AI Assistant. How can I help you with hair health today?",
        'good afternoon': "Good afternoon! I'm your Hair Loss AI Assistant. How can I help you with hair health today?",
        'good evening': "Good evening! I'm your Hair Loss AI Assistant. How can I help you with hair health today?",
        'nice to meet you': "Nice to meet you! I'm your Hair Loss AI Assistant, here to support your hair health journey. How can I help you today?",
        'how are you': "I'm doing well, thank you! I'm here to help answer your questions about hair loss and scalp health.",
        'thank you': "You're welcome! Feel free to ask me any questions about hair loss or hair care.",
        'thanks': "You're welcome! Feel free to ask me any questions about hair loss or hair care.",
        'goodbye': "Goodbye! Take care of your hair, and feel free to reach out if you have more questions.",
        'bye': "Goodbye! Take care of your hair, and feel free to reach out if you have more questions."
    }

    clean_msg = corrected_msg.strip('?.! ').lower()
    if clean_msg in greetings_map:
        return greetings_map[clean_msg]
        
    if any(g in clean_msg for g in ['hello', 'hi', 'hey', 'good morning', 'good afternoon', 'good evening']) and len(clean_msg.split()) <= 3:
        return "Hello! I'm your Hair Loss AI Assistant. How can I help you with hair health today?"
    if 'how are you' in clean_msg:
        return "I'm doing well, thank you! I'm here to help answer your questions about hair loss and scalp health."
    if clean_msg in ['thank you', 'thanks', 'thank you very much', 'many thanks']:
        return "You're welcome! Feel free to ask me any questions about hair loss or hair care."
    if clean_msg in ['goodbye', 'bye', 'see you']:
        return "Goodbye! Take care of your hair, and feel free to reach out if you have more questions."

    # 1. Domain Check
    hair_terms = {
        'hair', 'scalp', 'follicle', 'follicles', 'alopecia', 'areata', 'androgenetic', 'baldness', 'bald', 'thinning', 
        'shedding', 'receding', 'density', 'hygiene', 'shampoo', 'shampoos', 'wash', 'washing', 'washes', 'clean', 'cleaning',
        'greasy', 'oil', 'oils', 'sebum', 'dandruff', 'itch', 'minoxidil', 'finasteride', 'prp', 'transplant', 'transprints', 'transplants',
        'graft', 'grafts', 'remedy', 'remedies', 'treatment', 'treatments', 'prevent', 'prevention', 'preventing', 'diet', 
        'nutrition', 'protein', 'iron', 'vitamin', 'vitamins', 'zinc', 'biotin', 'stress', 'sleep', 'smoke', 'smoking', 
        'nicotine', 'tobacco', 'vaping', 'vape', 'hormone', 'hormones', 'dht', 'genetics', 'gene', 'genes', 'family', 
        'inherited', 'age', 'aging', 'risk', 'prediction', 'predict', 'result', 'classification', 'classified', 'confidence', 
        'model', 'accuracy', 'why', 'explain', 'diagnose', 'diagnosis', 'healthy', 'normal', 'growth', 'cycle', 'anagen', 
        'catagen', 'telogen', 'nutrition', 'food', 'eat', 'eating', 'scan', 'image', 'photo', 'picture', 'upload', 'uploaded'
    }

    has_hair_term = any(term in corrected_msg or term in words for term in hair_terms)

    greetings = {
        'hello', 'hi', 'hey', 'greetings', 'morning', 'afternoon', 'evening', 'who are you', 'your name', 
        'what do you do', 'help', 'introduce', 'welcome', 'thanks', 'thank you'
    }
    is_greeting = any(g in corrected_msg for g in greetings)

    unrelated_terms = [
        'code', 'python', 'javascript', 'c++', 'html', 'css', 'programming', 'write a', 'sum of', 'equation', 
        'politics', 'political', 'biden', 'trump', 'president', 'election', 'football', 'soccer', 'basketball', 
        'baseball', 'tennis', 'olympics', 'sports', 'movie', 'film', 'netflix', 'song', 'singer', 'album', 
        'music', 'religion', 'religious', 'god', 'jesus', 'allah', 'bible', 'quran', 'capital of', 'population of', 
        'weather in', 'tell me a joke'
    ]
    is_unrelated = any(term in corrected_msg for term in unrelated_terms)

    # Context Resolution
    last_topic = session.get('last_topic')
    resolved_msg = resolve_context(corrected_msg, last_topic)

    # Try matching domain topics first (using resolved message to incorporate context)
    match_id, matched_answer, score = qa_engine.match(resolved_msg)

    # Rejection response for out-of-domain inquiries (only if no topic matched and no general hair terms are present)
    if not match_id and ((is_unrelated and not has_hair_term) or (not has_hair_term and not is_greeting)):
        return "I am the Hair Loss AI Assistant. I am designed specifically to answer questions about hair loss, scalp health, hair care, treatments, and the results generated by this system. Please ask me anything related to hair health."

    # 2. Context-specific checks (dynamic context checked first)
    response = ""

    # CLASSIFICATION RESULT
    if any(x in corrected_msg for x in ['why was i classified', 'why was i predicted', 'classified as', 'predicted as', 'my classification', 'my prediction', 'why was this predicted', 'explain my prediction', 'explain my diagnosis', 'why this prediction', 'explain my scan', 'explain my result', 'explain my image']):
        general_explanation = (
            "The AI system analyzes your scalp image and uses machine learning models to identify patterns.\n\n"
            "### Step 1: CNN Feature Extraction\n\n"
            "The CNN model extracts important visual features from your scalp image.\n\n"
            "### Step 2: Feature Analysis\n\n"
            "The system examines:\n"
            "* Hair density\n"
            "* Scalp visibility\n"
            "* Hair distribution patterns\n\n"
            "### Step 3: Classification with SVM\n\n"
            "The SVM model compares these features with patterns learned during training.\n\n"
            "### Possible Results\n\n"
            "* Normal\n"
            "* Androgenetic Alopecia\n"
            "* Alopecia Areata\n\n"
            "### Confidence Score\n\n"
            "A higher confidence means the model is more certain about its prediction.\n\n"
            "Remember:\n\n"
            "AI predictions are not medical diagnoses. They are decision-support tools and should be confirmed by a dermatologist."
        )
        if not context:
            response = general_explanation
        else:
            condition = context.get('prediction', 'Unknown')
            confidence = context.get('confidence', 0)
            
            if 'areata' in condition.lower():
                session['last_topic'] = 'areata'
                result_text = (
                    f"Based on your uploaded scalp scan, the AI classified your condition as **Alopecia Areata** with **{confidence:.1f}% confidence**.\n\n"
                    "Alopecia Areata is a type of hair loss that happens when your body's immune system accidentally attacks your hair roots. "
                    "This causes hair to fall out, usually in smooth, round patches. This prediction is made because the model detected "
                    "distinct patchy hair loss areas in the image.\n\n"
                    "The good news is that the hair roots are still alive and regrowth is very common. A dermatologist can help confirm this "
                    "and discuss suitable treatments."
                )
            elif 'androgenetic' in condition.lower():
                session['last_topic'] = 'androgenetic'
                result_text = (
                    f"Based on your uploaded scalp scan, the AI classified your condition as **Androgenetic Alopecia** with **{confidence:.1f}% confidence**.\n\n"
                    "This is the most common form of hair loss, often called pattern baldness. It is caused by a genetic sensitivity to a hormone "
                    "called DHT. Over time, DHT shrinks your hair follicles, causing them to produce thinner, shorter hairs until they eventually stop growing.\n\n"
                    "The model detected gradual thinning or hairline recession patterns typical of this genetic condition. Managing it early with "
                    "treatments like Minoxidil or Finasteride can help slow or stop this process."
                )
            else:
                session['last_topic'] = 'normal'
                result_text = (
                    f"Based on your uploaded scalp scan, the AI classified your condition as **Normal/Healthy Hair** with **{confidence:.1f}% confidence**.\n\n"
                    "This means the model did not find visual patterns of genetic thinning or patchy hair loss. Your scalp appears to have "
                    "good hair density and healthy follicle spacing. Maintaining a balanced diet, managing stress, and good washing habits "
                    "will help keep your hair healthy!"
                )
            response = result_text + "\n\n---\n\n### How the System Reached This Prediction:\n\n" + general_explanation

    # RISK LEVEL INQUIRY
    elif 'risk' in corrected_msg:
        high_risk_explanation = (
            "High Risk means the system found factors associated with a higher probability of hair loss.\n\n"
            "It does NOT mean that severe hair loss is guaranteed.\n\n"
            "Factors that may increase risk include:\n"
            "* Family history\n"
            "* Stress\n"
            "* Smoking\n"
            "* Poor diet\n"
            "* Lack of sleep\n"
            "* Hormonal changes\n"
            "* Age\n\n"
            "## High Risk Does Not Mean Permanent Hair Loss\n\n"
            "Many cases can be managed with:\n"
            "✅ Healthy diet\n\n"
            "✅ Better sleep\n\n"
            "✅ Stress reduction\n\n"
            "✅ Medical treatments\n\n"
            "✅ Early intervention\n\n"
            "## What Should You Do?\n\n"
            "1. Maintain healthy habits.\n"
            "2. Monitor your hair condition.\n"
            "3. Seek professional advice if hair loss worsens.\n"
            "4. Start treatment early if recommended by a dermatologist."
        )
        if not context:
            response = high_risk_explanation
        else:
            risk_level = context.get('risk_level', 'Medium')
            response = (
                f"Your progression risk is currently classified as **{risk_level} Risk**.\n\n"
                f"**{risk_level} Risk** means the system detected factors associated with a {risk_level.lower()} probability of hair loss. "
                "This result should not be considered a medical diagnosis but may indicate that consulting a dermatologist would be beneficial.\n\n"
                "Focusing on modifiable factors—like reducing stress, getting 7-8 hours of sleep, and eating foods high in protein and iron—can "
                "help protect your scalp health and lower your progression risk.\n\n"
                "---\n\n"
                "### Understanding Risk Levels:\n\n" + high_risk_explanation
            )

    # CONFIDENCE SCORE
    elif any(x in corrected_msg for x in ['confidence', 'confident', 'accuracy', 'accurate', 'score', 'certain', 'sure']):
        if not context:
            response = (
                "I don't have any active diagnostic session to read. Once you perform a Hair Analysis scan, "
                "I can tell you exactly how confident the AI models were in their prediction!"
            )
        else:
            confidence = context.get('confidence', 0)
            risk_level = context.get('risk_level', 'Low')
            response = (
                f"The system reached its final classification with a confidence score of **{confidence:.1f}%**.\n\n"
                f"This prediction is generated by the primary image classification pipeline (CNN Classifier) mapping features from the scalp scan. "
                f"A secondary analysis was completed by the SVM classifier, and the progression risk was independently predicted as **{risk_level}** by the Random Forest model using patient clinical metadata."
            )

    # 3. Contextual Overrides & Intent Resolver
    else:
        intent = detect_intent(corrected_msg)
        contextual_answers = {
            'areata': {
                'treatment': "Treatments for **Alopecia Areata** include topical corticosteroid creams, corticosteroid injections directly into the bald spots, or oral medications. A dermatologist can prescribe the best option to help kickstart your hair regrowth.",
                'cause': "**Alopecia Areata** is caused by an autoimmune response, where your body's immune system mistakenly attacks the hair follicles. The exact trigger isn't fully known, but genetics and stress are thought to play a role.",
                'genetic': "While **Alopecia Areata** is an autoimmune condition, genetics can play a role. About 20% of people with Alopecia Areata have a family member who also has it, indicating a hereditary link.",
                'temporary_vs_permanent': "**Alopecia Areata** is usually temporary. The hair follicles are not permanently damaged, meaning your hair is fully capable of growing back once the immune response subsides."
            },
            'androgenetic': {
                'treatment': "Treatments for **Androgenetic Alopecia** (pattern baldness) include over-the-counter Minoxidil (to increase blood flow), prescription Finasteride (to block DHT), PRP therapy, or a permanent hair transplant. Early treatment is key to preserving hair density.",
                'cause': "**Androgenetic Alopecia** is caused by a genetic sensitivity to the hormone DHT, which causes hair follicles to shrink over time.",
                'genetic': "Yes, **Androgenetic Alopecia** is highly genetic. If you have a family history of pattern baldness (from either parent's side), you are more likely to inherit this condition.",
                'temporary_vs_permanent': "**Androgenetic Alopecia** is progressive and permanent if left untreated. While the follicles shrink gradually, early intervention with treatments like Minoxidil and Finasteride can halt or reverse the thinning."
            },
            'stress': {
                'treatment': "The main treatment for stress-related hair loss (**Telogen Effluvium**) is reducing stress and allowing time. Practicing relaxation techniques, getting 7-8 hours of sleep, and eating a healthy diet will help your hair cycle return to normal.",
                'cause': "High physical or emotional stress can shock a large number of active hair follicles, forcing them to prematurely enter the resting phase, leading to shedding a few months later.",
                'temporary_vs_permanent': "Yes, stress-related hair shedding is temporary. Once the stress levels return to normal, your hair follicles will naturally re-enter the growth phase and regrow."
            },
            'minoxidil': {
                'treatment': "Minoxidil is used by applying it directly to the scalp as a liquid or foam once or twice daily. It takes about 3 to 6 months of consistent use to see results.",
                'temporary_vs_permanent': "No, the results from Minoxidil are not permanent. It is a continuous treatment—if you stop using it, any hair you saved or regrew will eventually shed within a few months."
            },
            'finasteride': {
                'treatment': "Finasteride is a daily prescription pill taken orally. It is highly effective at blocking DHT to treat pattern baldness, but is only approved for men.",
                'temporary_vs_permanent': "No, Finasteride results are not permanent. If you stop taking the daily pill, your scalp DHT levels will rise again, and pattern hair loss will resume."
            }
        }

        if last_topic in contextual_answers and intent in contextual_answers[last_topic]:
            response = contextual_answers[last_topic][intent]
        elif match_id:
            session['last_topic'] = match_id
            response = matched_answer
        else:
            response = (
                "I understand you're asking about hair health. I can provide easy-to-understand explanations on:\n"
                "- 📋 **Hair Loss Conditions** (Alopecia Areata, Androgenetic Alopecia)\n"
                "- 🧬 **Causes of Thinning** (Genetics, stress, smoking, diet, sleep, hormones)\n"
                "- 🧴 **Scalp Care & Hygiene** (Growth cycles, cleaning routines, vitamins)\n"
                "- 💊 **Treatments** (Minoxidil, Finasteride, PRP, transplants, natural remedies)\n"
                "- 📊 **Your Results** (Why you were classified a certain way, risk levels, and model confidence)\n\n"
                "Could you please rephrase or ask a specific question? For example: *'What causes hair loss?'* or *'What is Alopecia Areata?'*"
            )

    # Append mandatory safety message to all valid responses
    disclaimer = (
        "\n\n---\n"
        "*Disclaimer: This AI assistant provides educational information only and does not replace professional medical advice. "
        "Please consult a qualified dermatologist for diagnosis and treatment.*"
    )
    return response + disclaimer



# ──────────────────────────────────────────────
# Template Context Processors
# ──────────────────────────────────────────────

@app.context_processor
def utility_processor():
    """Make utility functions available in all templates."""
    return {
        'now': datetime.now(),
        'class_names': config.CLASS_NAMES,
        'class_abbreviations': config.CLASS_ABBREVIATIONS,
        'model_names': config.MODEL_NAMES,
        'model_accuracies': config.MODEL_ACCURACIES
    }


# ──────────────────────────────────────────────
# Main
# ──────────────────────────────────────────────

if __name__ == '__main__':
    print("\n" + "=" * 60)
    print("  Hairloss AI v2.0")
    print("=" * 60)
    print(f"  Models directory: {config.MODELS_DIR}")
    print(f"  CNN Model: {'[OK]' if os.path.exists(config.CNN_MODEL_PATH) else '[MISSING]'}")
    print(f"  RF Model:  {'[OK]' if os.path.exists(config.RF_MODEL_PATH) else '[MISSING]'}")
    print(f"  SVM Model: {'[OK]' if os.path.exists(config.SVM_MODEL_PATH) else '[MISSING]'}")
    print("=" * 60 + "\n")

    app.run(debug=config.DEBUG, host='0.0.0.0', port=5000)
