"""
Care Recommendations Engine — Generates personalized treatment recommendations
based on diagnosis results and patient metadata.
"""


# Treatment database organized by condition
TREATMENT_DATABASE = {
    'Androgenetic Alopecia': {
        'description': 'A hereditary condition causing progressive hair thinning, primarily driven by genetic sensitivity to dihydrotestosterone (DHT).',
        'topical': [
            {
                'name': 'Minoxidil 5% Solution',
                'protocol': 'Apply 1ml to affected scalp areas twice daily',
                'evidence': 'Strong',
                'timeline': '4-6 months for visible results',
                'notes': 'FDA-approved. May cause initial shedding (weeks 2-8).'
            },
            {
                'name': 'Ketoconazole 2% Shampoo',
                'protocol': 'Use 2-3 times per week, leave on scalp for 3-5 minutes',
                'evidence': 'Moderate',
                'timeline': '3-6 months',
                'notes': 'Anti-androgenic and anti-inflammatory properties.'
            }
        ],
        'oral': [
            {
                'name': 'Finasteride 1mg',
                'protocol': 'Once daily (male patients only)',
                'evidence': 'Strong',
                'timeline': '6-12 months for significant results',
                'notes': 'Prescription required. Not recommended for female patients of childbearing age.'
            },
            {
                'name': 'Biotin Supplement (5000mcg)',
                'protocol': 'Once daily with meals',
                'evidence': 'Moderate',
                'timeline': '3-6 months',
                'notes': 'Supports keratin infrastructure.'
            }
        ],
        'procedural': [
            {
                'name': 'PRP (Platelet-Rich Plasma) Therapy',
                'protocol': '3 sessions at 4-week intervals, then maintenance every 4-6 months',
                'evidence': 'Moderate',
                'timeline': '3-6 months post initial series',
                'notes': 'Stimulates hair follicle regeneration.'
            },
            {
                'name': 'Low-Level Laser Therapy (LLLT)',
                'protocol': '3 sessions per week, 15-25 minutes each',
                'evidence': 'Moderate',
                'timeline': '6-12 months',
                'notes': 'FDA-cleared devices available for home use.'
            }
        ],
        'lifestyle': [
            'Increase protein intake to 1.2g/kg body weight daily',
            'Ensure adequate iron, zinc, and vitamin D levels',
            'Manage stress through regular exercise or meditation',
            'Avoid tight hairstyles that cause traction',
            'Use gentle, sulfate-free shampoos'
        ],
        'risk_factors': {
            'modifiable': ['Stress level', 'Diet quality', 'Smoking', 'Sleep patterns', 'Hair care practices'],
            'non_modifiable': ['Genetic predisposition', 'Age', 'Biological sex', 'Hormonal profile']
        },
        'follow_up': '3 months for initial assessment, then every 6 months'
    },
    'Alopecia Areata': {
        'description': 'An autoimmune condition causing patchy hair loss when the immune system attacks hair follicles.',
        'topical': [
            {
                'name': 'Clobetasol Propionate 0.05% Cream',
                'protocol': 'Apply to affected patches twice daily for 2-4 weeks, then taper',
                'evidence': 'Strong',
                'timeline': '4-8 weeks for initial response',
                'notes': 'Potent corticosteroid. Monitor for skin atrophy.'
            },
            {
                'name': 'Anthralin (Dithranol) Cream',
                'protocol': 'Short-contact therapy: apply for 20-60 minutes daily, then wash off',
                'evidence': 'Moderate',
                'timeline': '8-12 weeks',
                'notes': 'Can cause skin irritation and staining.'
            }
        ],
        'oral': [
            {
                'name': 'Oral Corticosteroids (Pulse Therapy)',
                'protocol': 'As prescribed by dermatologist — typically dexamethasone pulse',
                'evidence': 'Moderate',
                'timeline': '4-8 weeks',
                'notes': 'Reserved for extensive cases. Monitor for systemic side effects.'
            },
            {
                'name': 'JAK Inhibitors (Baricitinib)',
                'protocol': 'As prescribed — FDA approved for severe alopecia areata',
                'evidence': 'Strong',
                'timeline': '6-12 months',
                'notes': 'New class of treatment. Requires monitoring.'
            }
        ],
        'procedural': [
            {
                'name': 'Intralesional Corticosteroid Injections',
                'protocol': 'Triamcinolone acetonide injections every 4-6 weeks',
                'evidence': 'Strong',
                'timeline': '4-8 weeks for regrowth',
                'notes': 'Most effective for limited patches. Performed by specialist.'
            }
        ],
        'lifestyle': [
            'Stress reduction is critical — consider counseling or support groups',
            'Anti-inflammatory diet rich in omega-3 fatty acids',
            'Adequate sleep (7-9 hours) for immune regulation',
            'Gentle hair handling to avoid further trauma',
            'Consider wearing protective styles or hair accessories'
        ],
        'risk_factors': {
            'modifiable': ['Stress management', 'Diet (anti-inflammatory)', 'Sleep quality', 'Immune health'],
            'non_modifiable': ['Autoimmune predisposition', 'Family history', 'Other autoimmune conditions']
        },
        'follow_up': '6 weeks for initial assessment, then every 3 months'
    },
    'Normal/Healthy Hair': {
        'description': 'A reactive, usually temporary hair shedding triggered by physiological or emotional stress, causing diffuse hair thinning.',
        'topical': [
            {
                'name': 'Minoxidil 2% Solution',
                'protocol': 'Apply to thinning areas once daily',
                'evidence': 'Moderate',
                'timeline': '3-6 months',
                'notes': 'Optional — condition often resolves on its own once trigger is addressed.'
            }
        ],
        'oral': [
            {
                'name': 'Iron Supplement (if deficient)',
                'protocol': 'Ferrous sulfate 325mg once daily with vitamin C',
                'evidence': 'Strong',
                'timeline': '3-6 months to restore stores',
                'notes': 'Only if serum ferritin < 40 ng/mL. Check levels first.'
            },
            {
                'name': 'Multivitamin with Zinc, Biotin, Vitamin D',
                'protocol': 'Once daily with meals',
                'evidence': 'Moderate',
                'timeline': '3-6 months',
                'notes': 'Address nutritional deficiencies contributing to shedding.'
            }
        ],
        'procedural': [
            {
                'name': 'Scalp Massage Therapy',
                'protocol': '5-10 minutes daily, gentle circular motions',
                'evidence': 'Emerging',
                'timeline': '3-6 months',
                'notes': 'Increases blood flow to follicles. No side effects.'
            }
        ],
        'lifestyle': [
            'Identify and address the triggering event (illness, surgery, stress, diet crash)',
            'Ensure balanced nutrition with adequate protein (≥50g/day)',
            'Prioritize sleep hygiene — aim for 7-9 hours',
            'Gradual stress reduction through exercise, meditation, or therapy',
            'Avoid crash diets or extreme caloric restriction',
            'Be patient — most cases resolve within 6-12 months'
        ],
        'risk_factors': {
            'modifiable': ['Acute stress', 'Nutritional deficiencies', 'Crash dieting', 'Sleep deprivation', 'Medication changes'],
            'non_modifiable': ['Recent illness/surgery', 'Hormonal changes (postpartum)', 'Genetic susceptibility']
        },
        'follow_up': '3 months for initial assessment, then as needed'
    }
}


def generate_recommendations(diagnosis, metadata=None):
    """
    Generate personalized care recommendations based on diagnosis and patient metadata.
    Args:
        diagnosis: str — predicted condition name
        metadata: dict — patient metadata (age, gender, stress_level, etc.)
    Returns:
        dict with treatment recommendations, lifestyle modifications, risk assessment
    """
    # Get base recommendations for the condition
    condition_data = TREATMENT_DATABASE.get(diagnosis)
    if not condition_data:
        return {'error': f'No recommendations available for: {diagnosis}'}

    recommendations = {
        'condition': diagnosis,
        'description': condition_data['description'],
        'topical_treatments': condition_data['topical'],
        'oral_treatments': condition_data['oral'],
        'procedural_treatments': condition_data['procedural'],
        'lifestyle_modifications': condition_data['lifestyle'],
        'risk_factors': condition_data['risk_factors'],
        'follow_up_schedule': condition_data['follow_up'],
        'clinical_recommendation': _get_clinical_recommendation(diagnosis)
    }

    # Personalize based on metadata if available
    if metadata:
        recommendations['personalized_notes'] = _personalize(diagnosis, metadata)
        recommendations['risk_score'] = _calculate_risk_score(diagnosis, metadata)

    return recommendations


def _get_clinical_recommendation(diagnosis):
    recs = {
        'Normal/Healthy Hair': "No significant signs of hair loss detected. Continue maintaining healthy hair practices.",
        'Alopecia Areata': "Patchy hair loss detected. Autoimmune factors suspected. Consult a dermatologist for diagnostic verification and targeted treatment.",
        'Androgenetic Alopecia': "Pattern thinning detected. Hereditary sensitivity to DHT suspected. Consult a dermatologist to discuss hair preservation options."
    }
    return recs.get(diagnosis, "Consult a qualified dermatologist for a comprehensive hair and scalp evaluation.")


def _personalize(diagnosis, metadata):
    """Generate personalized notes based on patient metadata."""
    notes = []
    stress = float(metadata.get('stress_level', 5))
    age = float(metadata.get('age', 30))
    smoking = metadata.get('smoking', 'non-smoker')
    sleep = metadata.get('sleep', 'good')
    diet = metadata.get('diet', 'balanced')

    if stress >= 7:
        notes.append({
            'icon': '⚠️',
            'category': 'Stress Management',
            'text': f'Your stress level ({int(stress)}/10) is significantly elevated. Stress is a major contributor to hair loss progression. Consider stress-reduction programs, CBT, or mindfulness-based interventions.',
            'priority': 'high'
        })

    if smoking.lower() not in ['non-smoker', 'never', 'no']:
        notes.append({
            'icon': '🚭',
            'category': 'Smoking Cessation',
            'text': 'Smoking restricts blood flow to hair follicles and increases oxidative damage. Cessation is strongly recommended for treatment efficacy.',
            'priority': 'high'
        })

    if age > 50:
        notes.append({
            'icon': '📋',
            'category': 'Age Considerations',
            'text': 'Treatment response may be slower in older patients. Consistent adherence to treatment protocols is especially important.',
            'priority': 'moderate'
        })

    if diet.lower() in ['poor', 'low-protein', 'vegan']:
        notes.append({
            'icon': '🥗',
            'category': 'Nutritional Optimization',
            'text': 'Your current diet may not provide sufficient nutrients for hair health. Consider consulting a nutritionist and supplementing with iron, zinc, and biotin.',
            'priority': 'high'
        })

    if sleep.lower() in ['poor', 'bad'] or (isinstance(sleep, (int, float)) and float(sleep) < 5):
        notes.append({
            'icon': '😴',
            'category': 'Sleep Improvement',
            'text': 'Poor sleep quality disrupts hormone regulation and hair growth cycles. Aim for 7-9 hours of quality sleep nightly.',
            'priority': 'moderate'
        })

    return notes


def _calculate_risk_score(diagnosis, metadata):
    """Calculate risk factors score and risk of progression score (0-100) using Random Forest model on metadata."""
    from services.model_service import predict_rf, prepare_metadata_features
    try:
        features = prepare_metadata_features(metadata)
        rf_result = predict_rf(features)
        
        if 'error' not in rf_result:
            p_normal = rf_result['all_probabilities'].get('Normal/Healthy Hair', 100.0) / 100.0
            rf_risk_score = (1.0 - p_normal) * 100.0
            rf_conf = rf_result['confidence']
            
            if rf_risk_score >= 65.0:
                rf_risk_level = 'High'
            elif rf_risk_score >= 40.0:
                rf_risk_level = 'Medium'
            else:
                rf_risk_level = 'Low'
            
            return {
                'score': round(rf_risk_score, 1),
                'level': rf_risk_level,
                'progression_score': round(rf_risk_score, 1),
                'progression_level': rf_risk_level,
                'confidence': rf_conf,
                'max_score': 100
            }
    except Exception as e:
        pass

    # Fallback to simple rule-based logic in case model fails
    score = 50  # baseline risk factors score

    stress = float(metadata.get('stress_level', 5))
    score += (stress - 5) * 5  # ±25 range

    smoking = metadata.get('smoking', 'non-smoker')
    if smoking.lower() in ['heavy', 'regular']:
        score += 15
    elif smoking.lower() in ['light', 'former']:
        score += 8

    family_history = metadata.get('family_history', 'none')
    if family_history.lower() in ['both', 'yes']:
        score += 15
    elif family_history.lower() in ['father', 'mother']:
        score += 10

    diet = metadata.get('diet', 'balanced')
    if diet.lower() in ['poor', 'low-protein']:
        score += 10
    elif diet.lower() in ['balanced', 'high-protein']:
        score -= 5

    sleep = metadata.get('sleep', 'good')
    if sleep.lower() == 'poor':
        score += 10
    elif sleep.lower() == 'good':
        score -= 5

    age = float(metadata.get('age', 30))
    if age > 50:
        score += 5
    elif age < 25:
        score -= 5

    # Clamp risk factors score
    risk_factors_score = max(0, min(100, score))
    
    # Determine risk factors level
    if risk_factors_score >= 65:
        risk_level = 'High'
    elif risk_factors_score >= 40:
        risk_level = 'Medium'
    else:
        risk_level = 'Low'

    return {
        'score': risk_factors_score,
        'level': risk_level,
        'progression_score': risk_factors_score,
        'progression_level': risk_level,
        'max_score': 100
    }

