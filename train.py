import os
import pytesseract
from PIL import Image, ImageEnhance
import re
from pdf2image import convert_from_path
import logging

# Set Tesseract path explicitly for Windows
pytesseract.pytesseract.tesseract_cmd = r'C:\Program Files\Tesseract-OCR\tesseract.exe'

# Configure logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')

# Define document classes and their corresponding tags
DOCUMENT_TAGS = {
    'SSC_10th_Grade_Certificate': 'SECONDARY SCHOOL CERTIFICATE',
    'Intermediate_12th_Grade_Certificate': 'INTERMEDIATE PASS CERTIFICATE',
    'Rank_Card_Marksheet': 'REGISTRATION NUMBER',
    'Transfer_Certificate': 'TRANSFER CERTIFICATE',
    'Caste_Certificate': 'COMMUNITY AND DATE OF BIRTH CERTIFICATE',
    'Income_Certificate': 'INCOME CERTIFICATE',
    'EAMCET_Hall_Ticket': 'EAMCET HALL TICKET NUMBER',
    'Aadhar_Card': 'UNIQUE IDENTITY AUTHORITY OF INDIA'
}

def preprocess_image(img):
    """
    Preprocess image to improve OCR accuracy.
    """
    try:
        img = img.convert('L')  # Convert to grayscale
        enhancer = ImageEnhance.Contrast(img)
        img = enhancer.enhance(2)  # Enhance contrast
        img = img.resize((img.width * 2, img.height * 2), Image.Resampling.LANCZOS)  # Resize
        return img
    except Exception as e:
        logging.error(f"Error preprocessing image: {e}")
        return img

def extract_tag_from_file(file_path):
    """
    Extract document tag from an image or PDF using OCR.
    Returns the detected document type or None if no tag is found.
    """
    try:
        if file_path.lower().endswith('.pdf'):
            images = convert_from_path(file_path, first_page=1, last_page=1)
            img = images[0].convert('RGB')
        else:
            img = Image.open(file_path).convert('RGB')

        img = preprocess_image(img)
        text = pytesseract.image_to_string(img, lang='eng', config='--oem 1 --psm 6')

        for doc_type, tag in DOCUMENT_TAGS.items():
            if re.search(r'\b' + re.escape(tag) + r'\b', text, re.IGNORECASE):
                return doc_type
        return None
    except Exception as e:
        logging.error(f"Error processing {file_path}: {e}")
        return None

def validate_dataset(dataset_dir):
    """
    Validate the entire dataset as a single set, checking tag extraction.
    """
    total_files = 0
    correct_tags = 0
    results = []

    for doc_type in DOCUMENT_TAGS.keys():
        for subfolder in ['clear', 'unclear']:
            folder = os.path.join(dataset_dir, doc_type, subfolder)
            if not os.path.exists(folder):
                logging.warning(f"Folder {folder} does not exist")
                continue

            for filename in os.listdir(folder):
                if filename.lower().endswith(('.png', '.jpg', '.jpeg', '.pdf')):
                    total_files += 1
                    file_path = os.path.join(folder, filename)
                    detected_tag = extract_tag_from_file(file_path)
                    
                    result = {
                        'file': filename,
                        'folder': f"{doc_type}/{subfolder}",
                        'expected': doc_type,
                        'detected': detected_tag
                    }
                    results.append(result)

                    if detected_tag:
                        logging.info(f"File: {filename}, Folder: {doc_type}/{subfolder}, Expected: {doc_type}, Detected: {detected_tag}")
                        if detected_tag == doc_type:
                            correct_tags += 1
                        else:
                            logging.warning(f"Mismatch for {filename}: Expected {doc_type}, Got {detected_tag}")
                    else:
                        logging.warning(f"No tag detected in {filename} (Folder: {doc_type}/{subfolder})")

    # Calculate and log overall accuracy
    accuracy = (correct_tags / total_files * 100) if total_files > 0 else 0
    logging.info(f"Validation complete. Total files: {total_files}, Correct tags: {correct_tags}, Accuracy: {accuracy:.2f}%")

    # Save results to a file for review
    with open('validation_results.txt', 'w') as f:
        for result in results:
            f.write(f"File: {result['file']}, Folder: {result['folder']}, Expected: {result['expected']}, Detected: {result['detected']}\n")
        f.write(f"\nTotal files: {total_files}, Correct tags: {correct_tags}, Accuracy: {accuracy:.2f}%")
    logging.info("Results saved to validation_results.txt")

if __name__ == '__main__':
    DATASET_DIR = r'C:\Users\chandu\OneDrive\Desktop\validate\data'
    if not os.path.exists(DATASET_DIR):
        logging.error(f"Dataset directory {DATASET_DIR} does not exist")
    else:
        validate_dataset(DATASET_DIR)