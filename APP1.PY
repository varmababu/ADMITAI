import os
import numpy as np
from flask import Flask, request, jsonify
from PIL import Image
import io
from pdf2image import convert_from_bytes
import pytesseract
import re
import logging
import tensorflow as tf

app = Flask(__name__)

# Set Tesseract path explicitly for Windows
pytesseract.pytesseract.tesseract_cmd = r'C:\Program Files\Tesseract-OCR\tesseract.exe'

# Configure logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s',
                    handlers=[
                        logging.FileHandler('app.log'),
                        logging.StreamHandler()
                    ])

# Define constants
ALLOWED_EXTENSIONS = {'png', 'jpg', 'jpeg', 'pdf'}
IMG_HEIGHT, IMG_WIDTH = 64, 64
CONFIDENCE_THRESHOLD = 0.9
MIN_IMAGE_RESOLUTION = (200, 200)

# Define document classes and tags
DOCUMENT_CLASSES = [
    'SSC_10th_Grade_Certificate',
    'Intermediate_12th_Grade_Certificate',
    'Rank_Card_Marksheet',
    'Transfer_Certificate',
    'Caste_Certificate',
    'Income_Certificate',
    'EAMCET_Hall_Ticket',
    'Aadhar_Card'
]

DOCUMENT_TAGS = {
    'SSC_10th_Grade_Certificate': 'SECONDARY SCHOOL CERTIFICATE',
    'Intermediate_12th_Grade_Certificate': 'INTERMEDIATE PASS CERTIFICATE',
    'Rank_Card_Marksheet': 'REGISTRATION NUMBER',
    'Transfer_Certificate': 'TRANSFER CERTIFICATE',
    'Caste_Certificate': 'COMMUNITY AND DATE OF BIRTH CERTIFICATE',
    'Income_Certificate': 'APPLICATION NUMBER',
    'EAMCET_Hall_Ticket': 'EAMCET HALL TICKET NUMBER',
    'Aadhar_Card': 'UNIQUE IDENTITY AUTHORITY OF INDIA'
}

# Human-readable names for better error messages
DOCUMENT_NAMES = {
    'SSC_10th_Grade_Certificate': 'SSC 10th Grade Certificate',
    'Intermediate_12th_Grade_Certificate': 'Intermediate 12th Grade Certificate',
    'Rank_Card_Marksheet': 'Rank Card/Marksheet',
    'Transfer_Certificate': 'Transfer Certificate',
    'Caste_Certificate': 'Caste Certificate',
    'Income_Certificate': 'Income Certificate',
    'EAMCET_Hall_Ticket': 'EAMCET Hall Ticket',
    'Aadhar_Card': 'Aadhar Card'
}

# Load the trained model
model = None
try:
    if os.path.exists('bestmodel.h5'):
        model = tf.keras.models.load_model('bestmodel.h5')
        logging.info("Model loaded successfully")
    else:
        logging.warning("bestmodel.h5 not found; will rely on tag-based validation")
except Exception as e:
    logging.error(f"Error loading model: {str(e)}")
    model = None

def allowed_file(filename):
    return '.' in filename and filename.rsplit('.', 1)[1].lower() in ALLOWED_EXTENSIONS

def check_image_quality(img):
    """
    Check if the image meets minimum resolution requirements for OCR.
    """
    width, height = img.size
    if width < MIN_IMAGE_RESOLUTION[0] or height < MIN_IMAGE_RESOLUTION[1]:
        logging.warning(f"Image resolution too low: {width}x{height}, minimum required: {MIN_IMAGE_RESOLUTION[0]}x{MIN_IMAGE_RESOLUTION[1]}")
        return False
    return True

def preprocess_image_for_inference(img):
    """
    Preprocess image for CNN inference.
    """
    try:
        img = img.resize((IMG_WIDTH, IMG_HEIGHT), Image.LANCZOS)
        img_array = np.array(img) / 255.0
        return np.expand_dims(img_array, axis=0)
    except Exception as e:
        logging.error(f"Error preprocessing image for inference: {e}")
        return None

def extract_tag_from_image(img):
    """
    Extract tag from an image using OCR.
    """
    try:
        img = img.convert('L')
        text = pytesseract.image_to_string(img, lang='eng', config='--oem 1 --psm 3 -c tessedit_do_invert=0')
        for doc_type, tag in DOCUMENT_TAGS.items():
            if re.search(r'\b' + re.escape(tag) + r'\b', text, re.IGNORECASE):
                return doc_type
        return None
    except Exception as e:
        logging.error(f"Error in OCR: {e}")
        return None

def process_file(file):
    """
    Process uploaded file (image or PDF) and return a PIL image.
    """
    try:
        if file.filename.rsplit('.', 1)[1].lower() == 'pdf':
            images = convert_from_bytes(file.read(), first_page=1, last_page=1, dpi=150)
            return images[0].convert('RGB') if images else None
        else:
            return Image.open(io.BytesIO(file.read())).convert('RGB')
    except Exception as e:
        logging.error(f"Error processing file: {e}")
        return None

@app.route('/upload', methods=['POST'])
def upload_document():
    logging.info("Received upload request")
    
    if 'file' not in request.files or 'document_type' not in request.form:
        logging.error("Missing file or document type")
        return jsonify({'error': 'File or document type missing'}), 400

    file = request.files['file']
    expected_type = request.form['document_type']

    if file.filename == '':
        logging.error("No file selected")
        return jsonify({'error': 'No file selected'}), 400

    if not allowed_file(file.filename):
        logging.error(f"Invalid file format: {file.filename}")
        return jsonify({'error': 'Invalid file format. Supported: png, jpg, jpeg, pdf'}), 400

    if expected_type not in DOCUMENT_CLASSES:
        logging.error(f"Invalid document type: {expected_type}")
        return jsonify({'error': f'Invalid document type. Supported: {", ".join(DOCUMENT_CLASSES)}'}), 400

    img = process_file(file)
    if img is None:
        logging.error("Failed to process file")
        return jsonify({'error': 'Failed to process the uploaded file'}), 400

    if not check_image_quality(img):
        return jsonify({
            'status': 'error',
            'message': f'Image quality too low for accurate validation. Minimum resolution required: {MIN_IMAGE_RESOLUTION[0]}x{MIN_IMAGE_RESOLUTION[1]} pixels'
        }), 400

    detected_tag = None
    confidence = 0.0
    method = "unknown"

    if model:
        img_array = preprocess_image_for_inference(img)
        if img_array is not None:
            try:
                prediction = model.predict(img_array, verbose=0)
                predicted_class_idx = np.argmax(prediction, axis=1)[0]
                detected_tag = DOCUMENT_CLASSES[predicted_class_idx]
                confidence = float(prediction[0][predicted_class_idx])
                method = "CNN"
                logging.info(f"CNN Prediction: {detected_tag} (Confidence: {confidence:.2f})")
            except Exception as e:
                logging.error(f"Error in CNN prediction: {e}")

    if not model or (detected_tag and confidence < CONFIDENCE_THRESHOLD):
        logging.info("Falling back to tag-based validation")
        detected_tag = extract_tag_from_image(img)
        confidence = 1.0 if detected_tag else 0.0
        method = "Tag-Based"
        logging.info(f"Tag-Based Prediction: {detected_tag}")

    if detected_tag is None:
        logging.warning(f"No document type detected in {file.filename}")
        error_message = f'No valid document type detected. Please ensure the image is clear and contains a {DOCUMENT_NAMES[expected_type]}.'
        return jsonify({
            'status': 'error',
            'message': error_message,
            'detected_tag': None,
            'method': method
        }), 400

    if detected_tag == expected_type:
        logging.info(f"Document verified: {file.filename} as {detected_tag} (Confidence: {confidence:.2f}, Method: {method})")
        success_message = f'{DOCUMENT_NAMES[detected_tag]} successfully validated and accepted.'
        return jsonify({
            'status': 'success',
            'message': success_message,
            'detected_tag': detected_tag,
            'confidence': confidence,
            'method': method
        }), 200
    else:
        logging.warning(f"Tag mismatch: {file.filename}, Expected {expected_type}, Got {detected_tag} (Confidence: {confidence:.2f}, Method: {method})")
        error_message = f'This section accepts only {DOCUMENT_NAMES[expected_type]}s. Uploaded document is a {DOCUMENT_NAMES[detected_tag]}.'
        return jsonify({
            'status': 'error',
            'message': error_message,
            'detected_tag': detected_tag,
            'confidence': confidence,
            'method': method
        }), 400

@app.route('/', methods=['GET'])
def health_check():
    return jsonify({'status': 'Server is running'}), 200

if __name__ == '__main__':
    app.run(debug=True, host='0.0.0.0', port=5000)