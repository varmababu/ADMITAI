
from flask import Flask, request, jsonify, send_from_directory
from flask_cors import CORS
import random
import uuid
from datetime import datetime
import re

app = Flask(__name__)
CORS(app)

# Training categories and intents
TRAINING_CATEGORIES = [
    {
        "name": "document_upload_issues",
        "display_name": "Document Upload Issues",
        "intents": [
            "file_upload_failed", "file_size_too_large", "unsupported_file_format", 
            "upload_timeout", "file_corrupted", "multiple_files_error", 
            "drag_drop_not_working", "upload_progress_stuck", "network_error_upload",
            "browser_compatibility_upload"
        ]
    },
    {
        "name": "ai_verification_problems", 
        "display_name": "AI Verification Problems",
        "intents": [
            "document_rejected", "verification_pending", "ai_confidence_low", 
            "document_unclear", "verification_failed", "resubmission_required",
            "verification_timeout", "ai_model_error", "document_type_mismatch",
            "quality_check_failed"
        ]
    },
    {
        "name": "otp_authentication",
        "display_name": "OTP & Authentication", 
        "intents": [
            "otp_not_received", "otp_expired", "wrong_otp", "resend_otp",
            "phone_number_issue", "otp_delay", "authentication_failed", 
            "login_problems", "account_locked", "password_reset"
        ]
    },
    {
        "name": "technical_issues",
        "display_name": "Technical Issues",
        "intents": [
            "website_not_loading", "slow_performance", "browser_compatibility",
            "javascript_error", "session_timeout", "connection_lost", 
            "server_error", "database_error", "page_not_found", "form_not_submitting"
        ]
    },
    {
        "name": "general_guidance", 
        "display_name": "General Guidance",
        "intents": [
            "how_to_submit", "document_requirements", "application_status",
            "deadline_queries", "eligibility_criteria", "admission_process",
            "fee_payment", "contact_support", "platform_navigation", "help_general"
        ]
    }
]

LANGUAGES = [
    {"code": "en", "name": "English", "native": "English"},
    {"code": "hi", "name": "Hindi", "native": "हिंदी"},
    {"code": "te", "name": "Telugu", "native": "తెలుగు"}
]

# Training data patterns
TRANSFORMER_TRAINING_DATA = {
    "en": {
        "file_upload_failed": {
            "patterns": [
                "my file upload is failing repeatedly",
                "cannot upload document error message appears",
                "upload button not working properly",
                "file won't upload showing error",
                "document upload process failed",
                "getting upload failed notification",
                "unable to complete file upload",
                "upload freezes midway through process"
            ],
            "responses": [
                "I understand you're experiencing file upload issues. Please ensure your file is under 10MB, in PDF/JPG/PNG format, and your internet connection is stable. Try clearing browser cache and attempt upload again.",
                "Upload failure can occur due to file size, format, or connection issues. Verify your document meets requirements and try uploading from a different browser if the problem persists.",
                "File upload errors are often resolved by checking file format compatibility and network stability. Please refresh the page and retry the upload process."
            ]
        },
        "otp_not_received": {
            "patterns": [
                "otp verification code not received on phone",
                "didn't get the verification message",
                "waiting for otp but nothing came",
                "otp delivery failed to my number",
                "verification code missing from inbox",
                "haven't received authentication code",
                "otp timeout without message delivery",
                "no sms received for verification"
            ],
            "responses": [
                "If your OTP hasn't arrived, please check your SMS inbox and spam folder. Ensure your phone number is correct and has network coverage. You can request a new OTP after 2 minutes.",
                "OTP delivery delays can occur due to network issues. Verify your mobile number is entered correctly and try requesting a fresh verification code.",
                "Missing OTP usually indicates network or number issues. Please confirm your phone can receive SMS and request a new verification code."
            ]
        },
        "document_rejected": {
            "patterns": [
                "ai verification system rejected my document",
                "document verification failed by artificial intelligence",
                "my uploaded document was declined",
                "ai model rejected the submission",
                "verification unsuccessful due to ai analysis",
                "document not accepted by verification system",
                "ai confidence score too low for approval",
                "automatic verification process failed"
            ],
            "responses": [
                "Your document was rejected by our AI verification system. Please ensure the document is clear, complete, and properly scanned. All text should be readable and all corners visible before resubmitting.",
                "AI verification failure typically indicates image quality or document format issues. Please upload a high-quality scan with good lighting and no blur or shadows.",
                "Document rejection occurs when our AI cannot properly verify the content. Ensure you've uploaded the correct document type with clear, readable text and retry submission."
            ]
        }
    },
    "hi": {
        "file_upload_failed": {
            "patterns": [
                "मेरी फ़ाइल अपलोड बार-बार असफल हो रही है",
                "दस्तावेज़ अपलोड नहीं कर पा रहे एरर आ रहा है",
                "अपलोड बटन सही तरीके से काम नहीं कर रहा",
                "फ़ाइल अपलोड नहीं हो रही एरर दिखा रहा",
                "दस्तावेज़ अपलोड प्रक्रिया विफल हो गई",
                "अपलोड फेल का नोटिफिकेशन मिल रहा है",
                "फ़ाइल अपलोड पूरा नहीं कर पा रहे",
                "अपलोड बीच में रुक जाता है"
            ],
            "responses": [
                "मैं समझ सकता हूँ कि आपको फ़ाइल अपलोड में समस्या आ रही है। कृपया सुनिश्चित करें कि आपकी फ़ाइल 10MB से कम है, PDF/JPG/PNG फॉर्मेट में है, और इंटरनेट कनेक्शन स्थिर है।",
                "अपलोड की असफलता फ़ाइल साइज़, फॉर्मेट या कनेक्शन की समस्या से हो सकती है। अपने दस्तावेज़ की आवश्यकताओं को सत्यापित करें और दूसरे ब्राउज़र से कोशिश करें।",
                "फ़ाइल अपलोड एरर अक्सर फॉर्मेट संगतता और नेटवर्क स्थिरता की जांच से हल हो जाते हैं। कृपया पेज रिफ्रेश करें और अपलोड प्रक्रिया दोबारा करें।"
            ]
        },
        "otp_not_received": {
            "patterns": [
                "फोन पर ओटीपी वेरिफिकेशन कोड नहीं मिला",
                "वेरिफिकेशन मैसेज नहीं आया है",
                "ओटीपी का इंतज़ार कर रहे लेकिन कुछ नहीं आया",
                "मेरे नंबर पर ओटीपी डिलीवरी फेल हो गई",
                "इनबॉक्स में वेरिफिकेशन कोड गायब है",
                "ऑथेंटिकेशन कोड अभी तक नहीं मिला",
                "मैसेज डिलीवरी के बिना ओटीपी टाइमआउट",
                "वेरिफिकेशन के लिए कोई एसएमएस नहीं मिला"
            ],
            "responses": [
                "यदि आपका OTP नहीं आया है, तो कृपया अपने SMS इनबॉक्स और स्पैम फ़ोल्डर की जांच करें। सुनिश्चित करें कि आपका फ़ोन नंबर सही है और नेटवर्क कवरेज है।",
                "OTP डिलीवरी में देरी नेटवर्क समस्याओं के कारण हो सकती है। सत्यापित करें कि आपका मोबाइल नंबर सही तरीके से दर्ज है और नया वेरिफिकेशन कोड मांगने की कोशिश करें।",
                "OTP का गुम होना आमतौर पर नेटवर्क या नंबर की समस्याओं को दर्शाता है। कृपया पुष्टि करें कि आपका फ़ोन SMS प्राप्त कर सकता है और नया वेरिफिकेशन कोड मांगें।"
            ]
        },
        "document_rejected": {
            "patterns": [
                "एआई वेरिफिकेशन सिस्टम ने मेरा दस्तावेज़ खारिज कर दिया",
                "आर्टिफिशियल इंटेलिजेंस द्वारा दस्तावेज़ वेरिफिकेशन असफल",
                "मेरा अपलोड किया गया दस्तावेज़ अस्वीकार कर दिया गया",
                "एआई मॉडल ने सबमिशन को खारिज कर दिया",
                "एआई विश्लेषण के कारण वेरिफिकेशन असफल",
                "वेरिफिकेशन सिस्टम द्वारा दस्तावेज़ स्वीकार नहीं किया गया",
                "अप्रूवल के लिए एआई कॉन्फिडेंस स्कोर बहुत कम है",
                "स्वचालित वेरिफिकेशन प्रक्रिया विफल हो गई"
            ],
            "responses": [
                "आपका दस्तावेज़ हमारे AI वेरिफिकेशन सिस्टम द्वारा खारिज कर दिया गया है। कृपया सुनिश्चित करें कि दस्तावेज़ स्पष्ट, पूर्ण और सही तरीके से स्कैन किया गया है।",
                "AI वेरिफिकेशन की असफलता आमतौर पर छवि गुणवत्ता या दस्तावेज़ फॉर्मेट की समस्याओं को दर्शाती है। कृपया अच्छी लाइटिंग के साथ उच्च गुणवत्ता का स्कैन अपलोड करें।",
                "दस्तावेज़ की अस्वीकृति तब होती है जब हमारा AI सामग्री को सही तरीके से सत्यापित नहीं कर सकता। सुनिश्चित करें कि आपने स्पष्ट, पठनीय टेक्स्ट के साथ सही दस्तावेज़ प्रकार अपलोड किया है।"
            ]
        }
    },
    "te": {
        "file_upload_failed": {
            "patterns": [
                "నా ఫైల్ అప్‌లోడ్ పదేపదే విఫలమవుతోంది",
                "డాక్యుమెంట్ అప్‌లోడ్ చేయలేకపోతున్నాను ఎర్రర్ వస్తోంది",
                "అప్‌లోడ్ బటన్ సరిగ్గా పని చేయడం లేదు",
                "ఫైల్ అప్‌లోడ్ కావడం లేదు ఎర్రర్ చూపిస్తోంది",
                "డాక్యుమెంట్ అప్‌లోడ్ ప్రక్రియ విఫలమైంది",
                "అప్‌లోడ్ ఫెయిల్ నోటిఫికేషన్ వస్తోంది",
                "ఫైల్ అప్‌లోడ్ పూర్తి చేయలేకపోతున్నాను",
                "అప్‌లోడ్ మధ్యలో ఆగిపోతోంది"
            ],
            "responses": [
                "మీకు ఫైల్ అప్‌లోడ్ సమస్యలు ఎదురవుతున్నాయని నేను అర్థం చేసుకున్నాను। దయచేసి మీ ఫైల్ 10MB కంటే తక్కువ, PDF/JPG/PNG ఫార్మాట్‌లో ఉందని మరియు ఇంటర్నెట్ కనెక్షన్ స్థిరంగా ఉందని నిర్ధారించుకోండి।",
                "అప్‌లోడ్ విఫలత ఫైల్ సైజు, ఫార్మాట్ లేదా కనెక్షన్ సమస్యల వల్ల సంభవించవచ్చు। మీ డాక్యుమెంట్ అవసరాలను ధృవీకరించి, వేరే బ్రౌజర్ నుండి ప్రయత్నించండి।",
                "ఫైల్ అప్‌లోడ్ ఎర్రర్‌లు తరచుగా ఫార్మాట్ అనుకూలత మరియు నెట్‌వర్క్ స్థిరత్వం తనిఖీ చేయడంతో పరిష్కరించబడతాయి। దయచేసి పేజీని రిఫ్రెష్ చేసి అప్‌లోడ్ ప్రక్రియను మళ్లీ ప్రయత్నించండి।"
            ]
        },
        "otp_not_received": {
            "patterns": [
                "ఫోన్‌లో ఓటీపీ వెరిఫికేషన్ కోడ్ రాలేదు",
                "వెరిఫికేషన్ మెసేజ్ రాలేదు",
                "ఓటీపీ కోసం వేచి ఉన్నాను కానీ ఏమీ రాలేదు",
                "నా నంబర్‌కు ఓటీపీ డెలివరీ ఫెయిల్ అయింది",
                "ఇన్‌బాక్స్‌లో వెరిఫికేషన్ కోడ్ లేదు",
                "ఆథెంటికేషన్ కోడ్ ఇంకా రాలేదు",
                "మెసేజ్ డెలివరీ లేకుండా ఓటీపీ టైమ్‌అవుట్",
                "వెరిఫికేషన్ కోసం ఎస్‌ఎంఎస్ రాలేదు"
            ],
            "responses": [
                "మీ OTP రాకపోతే, దయచేసి మీ SMS ఇన్‌బాక్స్ మరియు స్పామ్ ఫోల్డర్‌ని తనిఖీ చేయండి. మీ ఫోన్ నంబర్ సరైనదో మరియు నెట్‌వర్క్ కవరేజ్ ఉందో నిర్ధారించుకోండి।",
                "OTP డెలివరీ ఆలస్యాలు నెట్‌వర్క్ సమస్యల వల్ల సంభవించవచ్చు. మీ మొబైల్ నంబర్ సరిగ్గా నమోదు చేయబడిందో ధృవీకరించి, కొత్త వెరిఫికేషన్ కోడ్‌ను అభ్యర్థించడానికి ప్రయత్నించండి।",
                "OTP తప్పిపోవడం సాధారణంగా నెట్‌వర్క్ లేదా నంబర్ సమస్యలను సూచిస్తుంది. దయచేసి మీ ఫోన్ SMS లను స్వీకరించగలదని నిర్ధారించుకోండి మరియు కొత్త వెరిఫికేషన్ కోడ్‌ను అభ్యర్థించండి।"
            ]
        },
        "document_rejected": {
            "patterns": [
                "ఏఐ వెరిఫికేషన్ సిస్టమ్ నా డాక్యుమెంట్‌ను తిరస్కరించింది",
                "ఆర్టిఫిషియల్ ఇంటెలిజెన్స్ ద్వారా డాక్యుమెంట్ వెరిఫికేషన్ విఫలమైంది",
                "నా అప్‌లోడ్ చేసిన డాక్యుమెంట్ తిరస్కరించబడింది",
                "ఏఐ మోడల్ సబ్మిషన్‌ను తిరస్కరించింది",
                "ఏఐ విశ్లేషణ కారణంగా వెరిఫికేషన్ విఫలమైంది",
                "వెరిఫికేషన్ సిస్టమ్ చేత డాక్యుమెంట్ అంగీకరించబడలేదు",
                "ఆమోదం కోసం ఏఐ కాన్ఫిడెన్స్ స్కోర్ చాలా తక్కువగా ఉంది",
                "ఆటోమేటిక్ వెరిఫికేషన్ ప్రక్రియ విఫలమైంది"
            ],
            "responses": [
                "మీ డాక్యుమెంట్ మా AI వెరిఫికేషన్ సిస్టమ్ చేత తిరస్కరించబడింది. దయచేసి డాక్యుమెంట్ స్పష్టంగా, పూర్తిగా మరియు సరిగ్గా స్కాన్ చేయబడిందని నిర్ధారించుకోండి।",
                "AI వెరిఫికేషన్ వైఫల్యం సాధారణంగా ఇమేజ్ నాణ్యత లేదా డాక్యుమెంట్ ఫార్మాట్ సమస్యలను సూచిస్తుంది. దయచేసి మంచి లైటింగ్‌తో అధిక నాణ్యత గల స్కాన్‌ను అప్‌లోడ్ చేయండి।",
                "మా AI కంటెంట్‌ను సరిగ్గా ధృవీకరించలేకపోయినప్పుడు డాక్యుమెంట్ తిరస్కరణ జరుగుతుంది. మీరు స్పష్టమైన, చదవగలిగే టెక్స్ట్‌తో సరైన డాక్యుమెంట్ రకాన్ని అప్‌లోడ్ చేశారని నిర్ధారించుకోండి."
            ]
        }
    }
}

def preprocess_text(text, language):
    """Enhanced preprocessing function for transformer models"""
    # Convert to lowercase
    cleaned = text.lower()
    
    # Remove extra whitespace
    cleaned = re.sub(r'\s+', ' ', cleaned).strip()
    
    # Normalize punctuation
    cleaned = re.sub(r'[।॥]', '.', cleaned)  # Hindi punctuation
    cleaned = re.sub(r'[్్్్]', '', cleaned)  # Telugu combining marks
    
    # Keep essential punctuation for transformer models
    if language == 'en':
        cleaned = re.sub(r'[^\w\s.,!?-]', '', cleaned)
    else:
        cleaned = re.sub(r'[^\w\s\u0900-\u097F\u0C00-\u0C7F.,!?-]', '', cleaned)
    
    return cleaned

def generate_augmented_variations(text, language):
    """Generate augmented variations for data augmentation"""
    variations = []
    base_text = text.lower()
    
    # Punctuation variations
    variations.extend([
        base_text + "?",
        base_text + ".",
        base_text + "!"
    ])
    
    # Language-specific augmentations
    if language == "en":
        variations.extend([
            "help me with " + base_text,
            "having trouble with " + base_text,
            "issue regarding " + base_text,
            "please assist with " + base_text
        ])
    elif language == "hi":
        variations.extend([
            base_text + " में सहायता चाहिए",
            base_text + " की समस्या हो रही है",
            base_text + " के लिए मदद करें",
            "कृपया " + base_text + " में सहायता करें"
        ])
    elif language == "te":
        variations.extend([
            base_text + " లో సహాయం చేయండి",
            base_text + " సమస్య ఉంది",
            base_text + " కోసం సహాయం కావాలి",
            "దయచేసి " + base_text + " లో సహాయం చేయండి"
        ])
    
    return variations[:4]  # Return 4 variations

@app.route('/')
def index():
    return send_from_directory('.', 'index.html')

@app.route('/<path:path>')
def static_files(path):
    return send_from_directory('.', path)

@app.route('/api/generate-dataset', methods=['POST'])
def generate_dataset():
    try:
        data = request.get_json()
        target_size = data.get('target_size', 4000)
        languages = data.get('languages', ['en', 'hi', 'te'])
        model_target = data.get('model_target', 'xlm-roberta-base')
        
        dataset = []
        
        # Create intent label mapping
        all_intents = []
        for category in TRAINING_CATEGORIES:
            all_intents.extend(category['intents'])
        intent_label_map = {intent: idx for idx, intent in enumerate(set(all_intents))}
        
        # Generate base dataset
        for category in TRAINING_CATEGORIES:
            for intent in category['intents']:
                for lang_info in LANGUAGES:
                    if lang_info['code'] not in languages:
                        continue
                        
                    lang_code = lang_info['code']
                    intent_data = TRANSFORMER_TRAINING_DATA.get(lang_code, {}).get(intent)
                    
                    if not intent_data:
                        continue
                    
                    # Create training examples
                    for p_idx, pattern in enumerate(intent_data['patterns']):
                        for r_idx, response in enumerate(intent_data['responses']):
                            # Apply preprocessing
                            preprocessed_input = preprocess_text(pattern, lang_code)
                            preprocessed_response = preprocess_text(response, lang_code)
                            
                            dataset.append({
                                'id': f"{intent}_{lang_code}_{p_idx}_{r_idx}",
                                'intent': intent,
                                'intent_label': intent_label_map[intent],
                                'category': category['name'],
                                'category_display': category['display_name'],
                                'language': lang_code,
                                'language_name': lang_info['name'],
                                'language_native': lang_info['native'],
                                'user_input': preprocessed_input,
                                'bot_response': preprocessed_response,
                                'raw_user_input': pattern,
                                'raw_bot_response': response,
                                'input_length': len(preprocessed_input),
                                'response_length': len(preprocessed_response),
                                'token_count_estimate': max(1, int(len(preprocessed_input.split()) * 1.3)),
                                'confidence_score': round(random.uniform(0.85, 1.0), 3),
                                'training_ready': True,
                                'created_timestamp': datetime.now().isoformat(),
                                'data_version': "2.0_transformer_optimized",
                                'preprocessing_applied': True,
                                'model_target': model_target
                            })
        
        # Generate augmented variations to reach target size
        base_size = len(dataset)
        while len(dataset) < target_size:
            random_item = random.choice(dataset[:base_size])
            variations = generate_augmented_variations(random_item['raw_user_input'], random_item['language'])
            
            for variation in variations:
                if len(dataset) >= target_size:
                    break
                
                preprocessed_variation = preprocess_text(variation, random_item['language'])
                
                augmented_item = random_item.copy()
                augmented_item.update({
                    'id': f"{random_item['intent']}_{random_item['language']}_aug_{len(dataset)}",
                    'user_input': preprocessed_variation,
                    'raw_user_input': variation,
                    'input_length': len(preprocessed_variation),
                    'token_count_estimate': max(1, int(len(preprocessed_variation.split()) * 1.3)),
                    'confidence_score': round(random.uniform(0.8, 0.95), 3),
                    'created_timestamp': datetime.now().isoformat(),
                    'data_augmentation': True
                })
                
                dataset.append(augmented_item)
        
        # Shuffle and add training order
        random.shuffle(dataset)
        for i, item in enumerate(dataset):
            item['training_order'] = i + 1
            item['stratified_split_ready'] = True
        
        return jsonify({
            'success': True,
            'dataset': dataset,
            'total_examples': len(dataset),
            'languages': languages,
            'model_target': model_target
        })
        
    except Exception as e:
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500

if __name__ == '__main__':
    app.run(debug=True, host='0.0.0.0', port=8080)
