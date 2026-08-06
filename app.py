import sys
import os
import logging
import socket
import errno
from datetime import datetime, timedelta, timezone
from flask import Flask, render_template, request, jsonify, Response, redirect, url_for
from werkzeug.security import generate_password_hash, check_password_hash
from twilio.rest import Client
from twilio.base.exceptions import TwilioRestException
from dotenv import load_dotenv
from pymongo import MongoClient
from gridfs import GridFS
from bson.objectid import ObjectId
import pymongo
import random
import string
import unicodedata
import re
import numpy as np
from PIL import Image, ImageEnhance, ImageFilter
from pdf2image import convert_from_bytes
import pytesseract
import tensorflow as tf
import cv2
import io
import shutil

# Set Tesseract path
TESSERACT_PATH = r'C:\Program Files\Tesseract-OCR\tesseract.exe' if os.name == 'nt' else shutil.which('tesseract')
if TESSERACT_PATH and os.path.exists(TESSERACT_PATH):
    pytesseract.pytesseract.tesseract_cmd = TESSERACT_PATH
else:
    logging.error("Tesseract executable not found.")
    print("Error: Tesseract executable not found.")
    sys.exit(1)

# Check Python version
SUPPORTED_PYTHON_VERSIONS = [(3, 9), (3, 10), (3, 11), (3, 12), (3, 13)]
current_version = sys.version_info[:2]
if current_version not in SUPPORTED_PYTHON_VERSIONS:
    print(f"Error: Python {current_version[0]}.{current_version[1]} is not supported.")
    sys.exit(1)

# Suppress TensorFlow warnings
os.environ['TF_ENABLE_ONEDNN_OPTS'] = '0'

# Set up logging
log_dir = 'logs'
os.makedirs(log_dir, exist_ok=True)
logging.basicConfig(
    filename=os.path.join(log_dir, 'server_logs.log'),
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s'
)

# Initialize Flask app
app = Flask(__name__, template_folder='templates', static_folder='static')
logging.info("Flask app initialized.")

# Verify templates and static directories
template_dir = os.path.join(os.path.dirname(__file__), 'templates')
static_dir = os.path.join(os.path.dirname(__file__), 'static')
for path, files in [
    (template_dir, ['index.html', 'admin.html', 'dashboard.html']),
    (static_dir, ['styles.css', 'scripts.js', 'graduation-cap.svg'])
]:
    if not os.path.exists(path):
        logging.error(f"Directory not found: {path}")
        print(f"Error: Directory not found: {path}")
        sys.exit(1)
    for file in files:
        if not os.path.exists(os.path.join(path, file)):
            logging.error(f"File not found: {os.path.join(path, file)}")
            print(f"Error: File not found: {os.path.join(path, file)}")
            sys.exit(1)
logging.info("Templates and static directories verified.")

# Load environment variables
env_path = os.path.join(os.path.dirname(__file__), '.env')
if not os.path.exists(env_path):
    logging.error(f".env file not found at {env_path}")
    print(f"Error: .env file not found at {env_path}")
    sys.exit(1)
load_dotenv(env_path)
logging.info("Environment variables loaded.")

# MongoDB setup
try:
    mongo_client = MongoClient('mongodb://localhost:27017/')
    db = mongo_client['admitai_db']
    students_collection = db['students']
    admins_collection = db['admins']
    fs = GridFS(db)
    logging.info("MongoDB connection established.")
except pymongo.errors.ConnectionError as e:
    logging.error(f"Failed to connect to MongoDB: {str(e)}")
    print(f"Error: Failed to connect to MongoDB: {str(e)}")
    sys.exit(1)

# Twilio credentials
account_sid = os.getenv('TWILIO_ACCOUNT_SID')
auth_token = os.getenv('TWILIO_AUTH_TOKEN')
twilio_phone_number = os.getenv('TWILIO_PHONE_NUMBER')
if twilio_phone_number:
    twilio_phone_number = twilio_phone_number.split('#')[0].strip()
if not all([account_sid, auth_token, twilio_phone_number]):
    logging.error("Twilio credentials missing.")
    print("Error: Twilio credentials missing.")
    sys.exit(1)

# MyBuddy URL
MYBUDDY_URL = os.getenv('MYBUDDY_URL', 'http://127.0.0.1:5000').strip()
logging.info(f"MyBuddy URL set to: {MYBUDDY_URL}")

# Initialize Twilio client
try:
    twilio_client = Client(account_sid, auth_token)
    account = twilio_client.api.accounts(account_sid).fetch()
    logging.info(f"Twilio client initialized. Account SID: {account.sid}, Status: {account.status}")
except Exception as e:
    twilio_client = None
    logging.warning(f"Twilio client initialization skipped: {str(e)}")
    print(f"Warning: Twilio client unavailable: {str(e)}")

# OTP storage
otp_storage = {}
logging.info("OTP storage initialized.")

# Document types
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
    'SSC_10th_Grade_Certificate': ['SECONDARY SCHOOL CERTIFICATE', 'SSC CERTIFICATE', '10TH GRADE', 'TENTH GRADE'],
    'Intermediate_12th_Grade_Certificate': ['INTERMEDIATE PASS CERTIFICATE', 'INTERMEDIATE CERTIFICATE', 'INTERMEDIATE', '12TH GRADE', 'TWELFTH GRADE'],
    'Rank_Card_Marksheet': ['REGISTRATION NUMBER', 'RANK CARD', 'MARKSHEET', 'MARK SHEET'],
    'Transfer_Certificate': ['TRANSFER CERTIFICATE', 'TC'],
    'Caste_Certificate': ['COMMUNITY AND DATE OF BIRTH CERTIFICATE', 'CASTE CERTIFICATE', 'COMMUNITY CERTIFICATE'],
    'Income_Certificate': ['APPLICATION NUMBER', 'INCOME CERTIFICATE'],
    'EAMCET_Hall_Ticket': ['HALL TICKET', 'EAMCET', 'ADMIT CARD'],
    'Aadhar_Card': ['YOUR AADHAAR NO', 'AADHAR', 'AADAAR', 'UIDAI']
}

# Image dimensions
IMG_HEIGHT, IMG_WIDTH = 64, 64

# Define CNN model
def create_cnn_model():
    model = tf.keras.Sequential([
        tf.keras.layers.Input(shape=(IMG_HEIGHT, IMG_WIDTH, 3)),
        tf.keras.layers.Conv2D(32, (3, 3), activation='relu'),
        tf.keras.layers.MaxPooling2D((2, 2)),
        tf.keras.layers.Conv2D(64, (3, 3), activation='relu'),
        tf.keras.layers.MaxPooling2D((2, 2)),
        tf.keras.layers.Conv2D(128, (3, 3), activation='relu'),
        tf.keras.layers.MaxPooling2D((2, 2)),
        tf.keras.layers.Flatten(),
        tf.keras.layers.Dense(128, activation='relu'),
        tf.keras.layers.Dropout(0.5),
        tf.keras.layers.Dense(len(DOCUMENT_CLASSES), activation='softmax')
    ])
    return model

# Load model
MODEL_PATH = 'bestmodel.h5'
if not os.path.exists(MODEL_PATH):
    logging.error(f"Model file not found: {MODEL_PATH}")
    print(f"Error: Model file not found: {MODEL_PATH}")
    sys.exit(1)
try:
    model = create_cnn_model()
    model.load_weights(MODEL_PATH)
    model.compile(
        optimizer=tf.keras.optimizers.Adam(learning_rate=1e-3),
        loss='sparse_categorical_crossentropy',
        metrics=['accuracy']
    )
    logging.info(f"Loaded model weights from {MODEL_PATH}")
except Exception as e:
    logging.error(f"Failed to load model weights from {MODEL_PATH}: {str(e)}")
    print(f"Error: Failed to load model weights from {MODEL_PATH}: {str(e)}")
    sys.exit(1)

# Allowed file types
ALLOWED_FILE_TYPES = [
    'application/pdf', 'image/jpeg', 'image/jpg', 'image/png', 'image/gif',
    'image/webp', 'image/heic', 'image/heif', 'application/octet-stream',
    'image/bmp', 'image/tiff'
]
ALLOWED_EXTENSIONS = ['.pdf', '.jpeg', '.jpg', '.png', '.gif', '.webp', '.heic', '.heif', '.bmp', '.tiff']

# Confidence log
confidence_log = []

# Global variable to store the selected port
SELECTED_PORT = 3000

def validate_file_type(file):
    content_type = file.content_type.lower()
    filename = file.filename.lower()
    extension = os.path.splitext(filename)[1]
    logging.info(f"Validating file: {filename}, Content-Type: {content_type}, Extension: {extension}")
    if content_type in ALLOWED_FILE_TYPES or extension in ALLOWED_EXTENSIONS:
        logging.info(f"File {filename} accepted")
        return True
    logging.warning(f"File {filename} rejected")
    return False

def correct_rotation(img):
    try:
        img_array = np.array(img)
        if len(img_array.shape) == 3:
            img_array = cv2.cvtColor(img_array, cv2.COLOR_RGB2GRAY)
        edges = cv2.Canny(img_array, 100, 200)
        lines = cv2.HoughLinesP(edges, 1, np.pi / 180, threshold=100, minLineLength=100, maxLineGap=10)
        angle = 0
        if lines is not None:
            for x1, y1, x2, y2 in lines[0]:
                angle = np.arctan2(y2 - y1, x2 - x1) * 180 / np.pi
                break
        if abs(angle) > 5:
            img = img.rotate(-angle, resample=Image.BICUBIC, expand=True)
            logging.info(f"Rotated image by {angle:.2f} degrees")
        return img
    except Exception as e:
        logging.error(f"Error correcting rotation: {str(e)}")
        return img

def check_image_sharpness(img):
    try:
        img_array = np.array(img.convert('L'))
        laplacian_var = cv2.Laplacian(img_array, cv2.CV_64F).var()
        if laplacian_var < 100:
            logging.warning(f"Image sharpness too low: Laplacian variance = {laplacian_var}")
            return False
        return True
    except Exception as e:
        logging.error(f"Error checking sharpness: {str(e)}")
        return True

def preprocess_image(file_stream, content_type):
    try:
        if content_type == 'application/pdf':
            images = convert_from_bytes(file_stream.read(), first_page=1, last_page=1, dpi=300)
            if not images:
                return None
            img = images[0].convert('RGB')
        else:
            img = Image.open(file_stream).convert('RGB')
        width, height = img.size
        if width < 150 or height < 150:
            logging.warning(f"Image resolution too low: {width}x{height}")
            return None
        if not check_image_sharpness(img):
            return None
        img = correct_rotation(img)
        img = ImageEnhance.Contrast(img).enhance(1.5)
        img = img.filter(ImageFilter.MedianFilter(size=3))
        img = img.resize((IMG_WIDTH, IMG_HEIGHT), Image.LANCZOS)
        img_array = np.array(img).astype(np.float32)
        img_array = (img_array - np.min(img_array)) / (np.max(img_array) - np.min(img_array) + 1e-8)
        img_array = np.expand_dims(img_array, axis=0)
        return img_array
    except Exception as e:
        logging.error(f"Error preprocessing image: {str(e)}")
        return None

def extract_tag_for_validation(file_stream, content_type):
    try:
        if content_type == 'application/pdf':
            images = convert_from_bytes(file_stream.read(), first_page=1, last_page=1, dpi=300)
            if not images:
                return None
            img = images[0].convert('L')
        else:
            img = Image.open(file_stream).convert('L')
        img = ImageEnhance.Contrast(img).enhance(1.5)
        img = img.filter(ImageFilter.MedianFilter(size=3))
        ocr_configs = ['--oem 1 --psm 3', '--oem 1 --psm 6', '--oem 1 --psm 11']
        for config in ocr_configs:
            text = pytesseract.image_to_string(img, lang='eng', config=config)
            if text.strip():
                logging.info(f"OCR extracted text (config={config}): {text[:100]}")
                text_upper = text.upper()
                for doc_type, tags in DOCUMENT_TAGS.items():
                    for tag in tags:
                        if tag in text_upper:
                            logging.info(f"Matched tag '{tag}' for document type '{doc_type}'")
                            return doc_type
        logging.warning("No matching tags found in OCR text")
        return None
    except Exception as e:
        logging.error(f"Error extracting tag: {str(e)}")
        return None

def classify_document(file):
    try:
        content_type = file.content_type
        file_stream = file.stream
        filename = file.filename
        file_stream.seek(0, os.SEEK_END)
        file_size = file_stream.tell()
        if file_size > 5 * 1024 * 1024:
            logging.warning(f"File size too large: {file_size} bytes for {filename}")
            return {
                'success': False,
                'message': 'File size too large (max 5MB)',
                'detected_type': None,
                'confidence': 0.0,
                'method': 'file_too_large'
            }
        file_stream.seek(0)
        img_array = preprocess_image(file_stream, content_type)
        if img_array is None:
            return {
                'success': False,
                'message': 'Image quality too low or too blurry',
                'detected_type': None,
                'confidence': 0.0,
                'method': 'low_quality'
            }
        file_stream.seek(0)
        predictions = model.predict(img_array, verbose=0)
        predicted_class_idx = np.argmax(predictions[0])
        confidence = float(predictions[0][predicted_class_idx])
        prediction_dict = {DOCUMENT_CLASSES[i]: float(prob) for i, prob in enumerate(predictions[0])}
        logging.info(f"Prediction probabilities for {filename}: {prediction_dict}")
        confidence_log.append(confidence)
        if len(confidence_log) % 10 == 0:
            with open(os.path.join(log_dir, 'confidence_log.txt'), 'a') as f:
                f.write(f"Average confidence over last {len(confidence_log)} uploads: {np.mean(confidence_log):.2f}\n")
        detected_type = DOCUMENT_CLASSES[predicted_class_idx]
        file_stream.seek(0)
        ocr_detected_type = extract_tag_for_validation(file_stream, content_type)
        logging.info(f"Classification results for {filename}: CNN={detected_type} (confidence={confidence:.2f}), OCR={ocr_detected_type}")
        if confidence < 0.5:
            if ocr_detected_type:
                logging.info(f"Low CNN confidence ({confidence:.2f}), using OCR result: {ocr_detected_type}")
                return {
                    'success': True,
                    'message': 'Document classified via OCR due to low CNN confidence',
                    'detected_type': ocr_detected_type,
                    'confidence': confidence,
                    'method': 'ocr_fallback',
                    'predictions': prediction_dict
                }
            logging.warning(f"Low CNN confidence ({confidence:.2f}) and OCR fallback failed for {filename}")
            return {
                'success': False,
                'message': 'Classification confidence too low and OCR fallback failed',
                'detected_type': None,
                'confidence': confidence,
                'method': 'low_confidence',
                'predictions': prediction_dict
            }
        if ocr_detected_type and ocr_detected_type != detected_type:
            logging.info(f"CNN and OCR mismatch for {filename}: CNN={detected_type}, OCR={ocr_detected_type}. Trusting OCR.")
            return {
                'success': True,
                'message': 'CNN and OCR mismatch, trusting OCR due to higher accuracy',
                'detected_type': ocr_detected_type,
                'confidence': confidence,
                'method': 'ocr_preferred',
                'predictions': prediction_dict
            }
        logging.info(f"Document classified: {filename}, Type={detected_type}, Confidence={confidence:.2f}")
        return {
            'success': True,
            'message': 'Document classified successfully',
            'detected_type': detected_type,
            'confidence': confidence,
            'method': 'model_prediction'
        }
    except Exception as e:
        logging.error(f"Error classifying document {file.filename}: {str(e)}")
        return {
            'success': False,
            'message': f'Classification failed: {str(e)}',
            'detected_type': None,
            'confidence': 0.0,
            'method': 'classification_failed'
        }

def generate_otp(length=6):
    return ''.join(random.choices(string.digits, k=length))

def validate_phone_number(phone):
    if not phone or not isinstance(phone, str):
        return False, None
    phone = re.sub(r'[^0-9+]', '', phone)
    if not phone.startswith('+'):
        if len(phone) == 10 and phone.isdigit():
            phone = '+91' + phone
        else:
            return False, None
    if phone.startswith('+') and len(phone) >= 12 and phone[1:].isdigit():
        return True, phone
    return False, None

def check_admin_auth(username, password):
    admin = admins_collection.find_one({'username': username})
    if admin and check_password_hash(admin['password_hash'], password):
        return True
    return False

def sanitize_filename(filename):
    filename = unicodedata.normalize('NFKD', filename).encode('ASCII', 'ignore').decode('ASCII')
    filename = re.sub(r'[^a-zA-Z0-9._-]', '_', filename)
    return filename or "unnamed_file"

def merge_documents_to_pdf(student_id, document_ids):
    images = []
    for doc_type, file_id_str in document_ids.items():
        try:
            file = fs.get(ObjectId(file_id_str))
            content_type = file.metadata.get('contentType', 'application/octet-stream') if file.metadata else 'application/octet-stream'
            if not file.metadata or 'contentType' not in file.metadata:
                logging.warning(f"Missing contentType metadata for file_id: {file_id_str} in merge_documents_to_pdf")
            file_data = file.read()
            if content_type == 'application/pdf':
                pdf_images = convert_from_bytes(file_data, dpi=200)
                for img in pdf_images:
                    images.append(img.convert('RGB'))
            elif content_type.startswith('image/'):
                img = Image.open(io.BytesIO(file_data)).convert('RGB')
                images.append(img)
            else:
                logging.warning(f"Unsupported document type for merging: {content_type} for file_id: {file_id_str}")
        except Exception as e:
            logging.error(f"Error processing document {file_id_str} for merging: {str(e)}")
            continue
    if not images:
        logging.warning(f"No valid images found to merge for student {student_id}")
        return None
    pdf_buffer = io.BytesIO()
    if len(images) > 0:
        images[0].save(pdf_buffer, save_all=True, append_images=images[1:], format='PDF')
    pdf_buffer.seek(0)
    try:
        merged_filename = f"merged_documents_{student_id}.pdf"
        merged_file_id = fs.put(
            pdf_buffer,
            filename=merged_filename,
            metadata={
                'student_id': str(student_id),
                'document_type': 'Merged_Application_PDF',
                'contentType': 'application/pdf'
            }
        )
        logging.info(f"Merged PDF stored for student {student_id} with file_id: {merged_file_id}")
        return str(merged_file_id)
    except Exception as e:
        logging.error(f"Failed to store merged PDF for student {student_id}: {str(e)}")
        return None

@app.route('/')
def index():
    try:
        return render_template('index.html', document_types=DOCUMENT_CLASSES)
    except Exception as e:
        logging.error(f"Error rendering index.html: {str(e)}")
        return jsonify({'error': f'Failed to render page: {str(e)}'}), 500

@app.route('/admin-register', methods=['POST'])
def admin_register():
    try:
        data = request.json
        username = data.get('username')
        password = data.get('password')
        confirm_password = data.get('confirm_password')
        faculty_code = data.get('faculty_code')
        mobile_no = data.get('mobile_no')
        if not all([username, password, confirm_password, faculty_code, mobile_no]):
            logging.warning("Missing fields in admin registration.")
            return jsonify({'success': False, 'message': 'All fields are required.'}), 400
        if password != confirm_password:
            logging.warning("Password mismatch in admin registration.")
            return jsonify({'success': False, 'message': 'Passwords do not match.'}), 400
        is_valid, normalized_phone = validate_phone_number(mobile_no)
        if not is_valid:
            logging.warning(f"Invalid mobile number format: {mobile_no}")
            return jsonify({'success': False, 'message': 'Invalid mobile number format.'}), 400
        if admins_collection.find_one({'username': username}):
            logging.warning(f"Admin registration failed: username {username} already exists.")
            return jsonify({'success': False, 'message': 'Username already exists.'}), 400
        password_hash = generate_password_hash(password)
        admins_collection.insert_one({
            'username': username,
            'password_hash': password_hash,
            'faculty_code': faculty_code,
            'mobile_no': normalized_phone,
            'created_at': datetime.utcnow()
        })
        logging.info(f"New admin registered: {username}")
        return jsonify({'success': True, 'message': 'Admin registered successfully!'})
    except Exception as e:
        logging.error(f"Error in admin-register endpoint: {str(e)}")
        return jsonify({'success': False, 'message': f'Server error: {str(e)}'}), 500

@app.route('/admin-login', methods=['POST'])
def admin_login():
    try:
        data = request.json
        username = data.get('username')
        password = data.get('password')
        if check_admin_auth(username, password):
            return jsonify({'success': True, 'message': 'Login successful'})
        logging.warning(f"Failed admin login attempt: username={username}")
        return jsonify({'success': False, 'message': 'Invalid username or password'}), 401
    except Exception as e:
        logging.error(f"Error in admin-login endpoint: {str(e)}")
        return jsonify({'success': False, 'message': f'Server error: {str(e)}'}), 500

@app.route('/admin')
def admin_page():
    try:
        students = students_collection.find()
        student_data = []
        for student in students:
            student_info = {
                'id': str(student['_id']),
                'full_name': student.get('full_name', 'N/A'),
                'email': student.get('email', 'N/A'),
                'phone': student.get('phone', 'N/A'),
                'course': student.get('course', 'N/A'),
                'status': student.get('status', 'Pending'),
                'documents': []
            }
            if 'documents' in student and student['documents']:
                for doc_type, file_id in student['documents'].items():
                    try:
                        file = fs.get(ObjectId(file_id))
                        doc_info = {
                            'doc_type': doc_type,
                            'file_id': str(file_id),
                            'filename': file.filename,
                            'content_type': file.metadata.get('contentType', 'application/octet-stream') if file.metadata else 'application/octet-stream'
                        }
                        if not file.metadata or 'contentType' not in file.metadata:
                            logging.warning(f"Missing contentType metadata for file_id: {file_id}")
                        student_info['documents'].append(doc_info)
                    except Exception as e:
                        logging.error(f"Error retrieving document {file_id} for student {student['_id']}: {str(e)}")
                        student_info['documents'].append({
                            'doc_type': doc_type,
                            'file_id': str(file_id),
                            'error': 'Document missing or deleted'
                        })
            if 'merged_pdf_id' in student:
                student_info['merged_pdf_id'] = str(student['merged_pdf_id'])
            student_data.append(student_info)
        logging.info(f"Admin page loaded with {len(student_data)} students")
        return render_template('admin.html', students=student_data)
    except Exception as e:
        logging.error(f"Error rendering admin page: {str(e)}")
        return jsonify({'error': f'Failed to render admin page: {str(e)}'}), 500

@app.route('/dashboard')
def dashboard():
    return render_template('dashboard.html')

@app.route('/dashboard-data', methods=['GET'])
def dashboard_data():
    try:
        total_students = students_collection.count_documents({})
        pending = students_collection.count_documents({'status': 'Pending'})
        verified = students_collection.count_documents({'status': 'Verified'})
        not_verified = students_collection.count_documents({'status': 'Not Verified'})
        data = {
            'pending': pending,
            'verified': verified,
            'notVerified': not_verified,
            'total': total_students
        }
        return jsonify({'success': True, 'data': data})
    except Exception as e:
        logging.error(f"Error fetching dashboard data: {str(e)}")
        return jsonify({'success': False, 'message': 'Error fetching dashboard data'}), 500

@app.route('/verify-student/<student_id>', methods=['POST'])
def verify_student(student_id):
    try:
        student = students_collection.find_one({'_id': ObjectId(student_id)})
        if not student:
            logging.warning(f"Student not found: {student_id}")
            return jsonify({'success': False, 'message': 'Student not found'}), 404
        phone = student.get('phone')
        is_valid, _ = validate_phone_number(phone)
        if not is_valid:
            logging.warning(f"Invalid phone number for student {student_id}: {phone}")
            return jsonify({'success': False, 'message': 'Invalid phone number format for SMS'}), 400
        document_ids = student.get('documents', {})
        merged_pdf_file_id = merge_documents_to_pdf(student_id, document_ids)
        update_fields = {'status': 'Verified'}
        if merged_pdf_file_id:
            update_fields['merged_pdf_id'] = ObjectId(merged_pdf_file_id)
            download_link = f"http://127.0.0.1:{SELECTED_PORT}/verify/download/{merged_pdf_file_id}"
            sms_message = f'Your documents have been verified successfully by ADMITAI. Download your combined documents here: {download_link}'
        else:
            sms_message = 'Your documents have been verified successfully by ADMITAI. (Note: No combined PDF link available)'
            logging.warning(f"Could not generate merged PDF for student {student_id}. No documents found or merge failed.")
        students_collection.update_one(
            {'_id': ObjectId(student_id)},
            {'$set': update_fields}
        )
        logging.info(f"Student {student_id} status updated to Verified. Merged PDF ID: {merged_pdf_file_id}")
        if twilio_client is None:
            logging.error("Twilio client unavailable; cannot send verification SMS")
            return jsonify({'success': True, 'message': 'Student verified successfully, but SMS service is unavailable.'})
        try:
            message = twilio_client.messages.create(
                body=sms_message,
                from_=twilio_phone_number,
                to=phone
            )
            logging.info(f"Verification SMS sent to {phone}. SID: {message.sid}")
            return jsonify({'success': True, 'message': 'Student verified successfully'})
        except TwilioRestException as e:
            logging.error(f"TwilioRestException sending SMS to {phone}: {str(e)}")
            return jsonify({'success': True, 'message': f'Student verified, but SMS failed: {str(e)}'})
    except Exception as e:
        logging.error(f"Error in verify-student endpoint: {str(e)}")
        return jsonify({'success': False, 'message': f'Server error: {str(e)}'}), 500

@app.route('/verify/download/<file_id>', methods=['GET'])
def redirect_to_merged_pdf(file_id):
    try:
        return redirect(url_for('download_merged_pdf', file_id=file_id))
    except Exception as e:
        logging.error(f"Error redirecting to merged PDF {file_id}: {str(e)}")
        return jsonify({'success': False, 'message': f'Error redirecting to download: {str(e)}'}), 500

@app.route('/reject-student/<student_id>', methods=['POST'])
def reject_student(student_id):
    try:
        student = students_collection.find_one({'_id': ObjectId(student_id)})
        if not student:
            logging.warning(f"Student not found: {student_id}")
            return jsonify({'success': False, 'message': 'Student not found'}), 404
        phone = student.get('phone')
        is_valid, _ = validate_phone_number(phone)
        if not is_valid:
            logging.warning(f"Invalid phone number for student {student_id}: {phone}")
            return jsonify({'success': False, 'message': 'Invalid phone number format for SMS'}), 400
        students_collection.update_one(
            {'_id': ObjectId(student_id)},
            {'$set': {'status': 'Not Verified', 'merged_pdf_id': None}}
        )
        logging.info(f"Student {student_id} status updated to Not Verified")
        if twilio_client is None:
            logging.error("Twilio client unavailable; cannot send rejection SMS")
            return jsonify({'success': True, 'message': 'Student marked as not verified, but SMS service is unavailable.'})
        try:
            message = twilio_client.messages.create(
                body='Your documents were not verified by ADMITAI. Please reupload.',
                from_=twilio_phone_number,
                to=phone
            )
            logging.info(f"Rejection SMS sent to {phone}. SID: {message.sid}")
            return jsonify({'success': True, 'message': 'Student marked as not verified'})
        except TwilioRestException as e:
            logging.error(f"TwilioRestException sending SMS to {phone}: {str(e)}")
            return jsonify({'success': True, 'message': f'Student marked as not verified, but SMS failed: {str(e)}'})
    except Exception as e:
        logging.error(f"Error in reject-student endpoint: {str(e)}")
        return jsonify({'success': False, 'message': f'Server error: {str(e)}'}), 500

@app.route('/send-otp', methods=['POST'])
def send_otp():
    try:
        data = request.json
        phone = data.get('phone')
        hall_ticket = data.get('hallTicket')
        is_valid, normalized_phone = validate_phone_number(phone)
        if not is_valid:
            logging.warning(f"Invalid phone number format: {phone}")
            return jsonify({'success': False, 'message': 'Invalid phone number.'}), 400
        if not hall_ticket or not (8 <= len(hall_ticket) <= 12 and hall_ticket.isalnum()):
            logging.warning(f"Invalid hall ticket: {hall_ticket}")
            return jsonify({'success': False, 'message': 'Invalid EAMCET hall ticket number.'}), 400
        otp = generate_otp()
        expires = datetime.utcnow() + timedelta(minutes=5)
        otp_storage[normalized_phone] = {"otp": otp, "expires": expires}
        logging.info(f"Generated OTP for {normalized_phone}: {otp}")
        if twilio_client is None:
            logging.error("Twilio client unavailable; cannot send OTP")
            del otp_storage[normalized_phone]
            return jsonify({'success': False, 'message': 'OTP service is unavailable.'}), 503
        try:
            message = twilio_client.messages.create(
                body=f'Your ADMITAI OTP is: {otp}. Valid for 5 minutes.',
                from_=twilio_phone_number,
                to=normalized_phone
            )
            logging.info(f"OTP sent to {normalized_phone}. SID: {message.sid}")
            return jsonify({'success': True, 'message': 'OTP sent successfully!'})
        except TwilioRestException as e:
            logging.error(f"TwilioRestException sending OTP to {normalized_phone}: {str(e)}")
            del otp_storage[normalized_phone]
            return jsonify({'success': False, 'message': 'Failed to send OTP.'}), 500
    except Exception as e:
        logging.error(f"Error in send-otp endpoint: {str(e)}")
        return jsonify({'success': False, 'message': f'Server error: {str(e)}'}), 500

@app.route('/verify-otp', methods=['POST'])
def verify_otp():
    try:
        data = request.json
        phone = data.get('phone')
        entered_otp = data.get('otp')
        is_valid, normalized_phone = validate_phone_number(phone)
        if not is_valid:
            logging.warning(f"Invalid phone number format during OTP verification: {phone}")
            return jsonify({'success': False, 'message': 'Invalid phone number format.'}), 400
        otp_data = otp_storage.get(normalized_phone)
        if not otp_data:
            logging.warning(f"No OTP found for {normalized_phone}")
            return jsonify({'success': False, 'message': 'No OTP found.'}), 400
        stored_otp = otp_data["otp"]
        expires = otp_data["expires"]
        if datetime.utcnow() > expires:
            logging.warning(f"OTP expired for {normalized_phone}")
            del otp_storage[normalized_phone]
            return jsonify({'success': False, 'message': 'OTP has expired.'}), 400
        if entered_otp == stored_otp:
            logging.info(f"OTP verified successfully for {normalized_phone}")
            del otp_storage[normalized_phone]
            return jsonify({'success': True, 'message': 'OTP verified successfully!'})
        logging.warning(f"Invalid OTP for {normalized_phone}")
        return jsonify({'success': False, 'message': 'Invalid OTP.'}), 400
    except Exception as e:
        logging.error(f"Error in verify-otp endpoint: {str(e)}")
        return jsonify({'success': False, 'message': f'Server error: {str(e)}'}), 500

@app.route('/submit-application', methods=['POST'])
def submit_application():
    try:
        data = request.form.to_dict()
        files = request.files
        is_valid, normalized_phone = validate_phone_number(data.get('phone'))
        if not is_valid:
            logging.warning(f"Invalid phone number format during submission: {data.get('phone')}")
            return jsonify({'success': False, 'message': 'Invalid phone number format.'}), 400
        student_data = {
            'full_name': data.get('fullName'),
            'email': data.get('email'),
            'phone': normalized_phone,
            'course': data.get('course'),
            'hall_ticket': data.get('hallTicket'),
            'status': 'Pending',
            'created_at': datetime.utcnow()
        }
        required_fields = ['full_name', 'email', 'phone', 'course', 'hall_ticket']
        for field in required_fields:
            if not student_data[field]:
                logging.warning(f"Missing required field: {field}")
                return jsonify({'success': False, 'message': f'Missing required field: {field}'}), 400
        student_id = students_collection.insert_one(student_data).inserted_id
        logging.info(f"Student data saved for student_id: {student_id}")
        document_ids = {}
        for doc_type in DOCUMENT_CLASSES:
            doc_key = doc_type
            if doc_key in files:
                file = files[doc_key]
                logging.info(f"Processing file for {doc_type}: {file.filename}")
                if not validate_file_type(file):
                    logging.warning(f"Unsupported file type for {doc_type}: {file.filename}")
                    students_collection.delete_one({'_id': student_id})
                    return jsonify({'success': False, 'message': f'Unsupported file type for {doc_type}.'}), 400
                try:
                    sanitized_filename = sanitize_filename(file.filename)
                    file_id = fs.put(
                        file.stream,
                        filename=sanitized_filename,
                        metadata={
                            'student_id': str(student_id),
                            'document_type': doc_type,
                            'contentType': file.content_type
                        }
                    )
                    document_ids[doc_type] = str(file_id)
                    logging.info(f"Document {doc_type} stored for student_id: {student_id}, file_id: {file_id}")
                except Exception as e:
                    logging.error(f"Failed to store document {doc_type} for student_id {student_id}: {str(e)}")
                    students_collection.delete_one({'_id': student_id})
                    return jsonify({'success': False, 'message': f'Failed to store document {doc_type}: {str(e)}'}), 500
        students_collection.update_one(
            {'_id': student_id},
            {'$set': {'documents': document_ids}}
        )
        logging.info(f"Updated student {student_id} with documents: {list(document_ids.keys())}")
        return jsonify({
            'success': True,
            'message': 'Application submitted successfully',
            'student_id': str(student_id)
        })
    except Exception as e:
        logging.error(f"Error in submit-application endpoint: {str(e)}")
        if 'student_id' in locals():
            students_collection.delete_one({'_id': student_id})
        return jsonify({'success': False, 'message': f'Server error: {str(e)}'}), 500

@app.route('/upload', methods=['POST'])
def upload():
    try:
        if 'file' not in request.files or 'doc_type' not in request.form:
            logging.warning("Missing file or doc_type in upload request")
            return jsonify({'success': False, 'message': 'File and document type are required'}), 400
        file = request.files['file']
        doc_type = request.form['doc_type']
        if doc_type not in DOCUMENT_CLASSES:
            logging.warning(f"Invalid document type: {doc_type}")
            return jsonify({'success': False, 'message': f'Invalid document type.'}), 400
        if not validate_file_type(file):
            logging.warning(f"Unsupported file type for {doc_type}: {file.filename}")
            return jsonify({'success': False, 'message': f'Unsupported file type for {doc_type}.'}), 400
        classification_result = classify_document(file)
        detected_type = classification_result['detected_type']
        confidence = classification_result['confidence']
        method = classification_result['method']
        if not classification_result['success']:
            logging.warning(f"Classification failed for {file.filename}: {classification_result['message']}")
            return jsonify(classification_result), 400
        if detected_type != doc_type:
            logging.warning(f"Document type mismatch for {file.filename}: Expected {doc_type}, Detected {detected_type}")
            return jsonify({
                'success': False,
                'message': f'Uploaded document does not match expected type. Expected: {doc_type}, Detected: {detected_type}',
                'detected_type': detected_type,
                'confidence': confidence,
                'method': method
            }), 400
        logging.info(f"Upload validated for {file.filename}: doc_type={doc_type}, Detected={detected_type}")
        return jsonify({
            'success': True,
            'message': 'Document validated successfully',
            'detected_type': detected_type,
            'confidence': confidence,
            'method': method
        })
    except Exception as e:
        logging.error(f"Error in upload endpoint: {str(e)}")
        return jsonify({'success': False, 'message': f'Server error: {str(e)}'}), 500

@app.route('/student/<student_id>', methods=['GET'])
def get_student(student_id):
    try:
        student = students_collection.find_one({'_id': ObjectId(student_id)})
        if not student:
            logging.warning(f"Student not found: {student_id}")
            return jsonify({'success': False, 'message': 'Student not found'}), 404
        student['_id'] = str(student['_id'])
        if 'documents' in student:
            for doc_type, doc_id in student['documents'].items():
                student['documents'][doc_type] = str(doc_id)
        if 'merged_pdf_id' in student and student['merged_pdf_id'] is not None:
            student['merged_pdf_id'] = str(student['merged_pdf_id'])
        return jsonify({'success': True, 'data': student})
    except Exception as e:
        logging.error(f"Error retrieving student {student_id}: {str(e)}")
        return jsonify({'success': False, 'message': f'Server error: {str(e)}'}), 500

@app.route('/download-document/<file_id>', methods=['GET'])
def download_document(file_id):
    try:
        file = fs.get(ObjectId(file_id))
        content_type = file.metadata.get('contentType', 'application/octet-stream') if file.metadata else 'application/octet-stream'
        if not file.metadata or 'contentType' not in file.metadata:
            logging.warning(f"Missing contentType metadata for file_id: {file_id}")
        return Response(
            file.read(),
            mimetype=content_type,
            headers={'Content-Disposition': f'inline; filename="{file.filename}"'}
        )
    except Exception as e:
        logging.error(f"Error retrieving document {file_id}: {str(e)}")
        return jsonify({'success': False, 'message': f'Error retrieving document: {str(e)}'}), 500

@app.route('/download-merged-pdf/<file_id>', methods=['GET'])
def download_merged_pdf(file_id):
    try:
        file = fs.get(ObjectId(file_id))
        if file.metadata and file.metadata.get('document_type') == 'Merged_Application_PDF':
            content_type = file.metadata.get('contentType', 'application/pdf') if file.metadata else 'application/pdf'
            if not file.metadata or 'contentType' not in file.metadata:
                logging.warning(f"Missing contentType metadata for merged PDF file_id: {file_id}")
            return Response(
                file.read(),
                mimetype=content_type,
                headers={'Content-Disposition': f'attachment; filename="{file.filename}"'}
            )
        else:
            logging.warning(f"Attempt to download non-merged PDF via merged PDF endpoint: {file_id}")
            return jsonify({'success': False, 'message': 'File not found or is not a merged PDF.'}), 404
    except Exception as e:
        logging.error(f"Error retrieving merged PDF {file_id}: {str(e)}")
        return jsonify({'success': False, 'message': f'Error retrieving merged PDF: {str(e)}'}), 500

@app.route('/mybuddy')
def mybuddy():
    try:
        logging.info(f"Redirecting to MyBuddy URL: {MYBUDDY_URL}")
        return redirect(MYBUDDY_URL)
    except Exception as e:
        logging.error(f"Error redirecting to MyBuddy: {str(e)}")
        return jsonify({'success': False, 'message': f'Error redirecting to MyBuddy: {str(e)}'}), 500

if __name__ == '__main__':
    host = '127.0.0.1'
    try:
        server_url = f"http://{host}:{SELECTED_PORT}"
        logging.info(f"Starting Flask server at {server_url}...")
        print(f"Flask server is running at {server_url}")
        app.run(host=host, port=SELECTED_PORT, debug=True, use_reloader=False)
    except Exception as e:
        logging.error(f"Failed to start Flask server: {str(e)}")
        print(f"Error: Failed to start Flask server: {str(e)}")
        sys.exit(1)