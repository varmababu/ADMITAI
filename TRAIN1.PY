import os
import numpy as np
from PIL import Image
from pdf2image import convert_from_path
import pytesseract
import re
import logging
from multiprocessing import Pool, cpu_count
import time
import tensorflow as tf
from tensorflow.keras import layers, models
from sklearn.model_selection import train_test_split
from sklearn.preprocessing import LabelEncoder
from tensorflow.keras.preprocessing.image import ImageDataGenerator

# Set Tesseract path explicitly for Windows
pytesseract.pytesseract.tesseract_cmd = r'C:\Program Files\Tesseract-OCR\tesseract.exe'

# Configure logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s',
                    handlers=[
                        logging.FileHandler('training.log'),
                        logging.StreamHandler()
                    ])

# Define document classes and their corresponding tags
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
    'EAMCET_Hall_Ticket': 'HALL TICKET ',
    'Aadhar_Card': 'YOUR AADHAAR NO'
}

# Image dimensions for model input (reduced for memory efficiency)
IMG_HEIGHT, IMG_WIDTH = 64, 64
BATCH_SIZE = 16  # Reduced batch size
EPOCHS = 20

def preprocess_image_for_ocr(file_path):
    """
    Minimal preprocessing for OCR.
    Returns a PIL image.
    """
    try:
        if file_path.lower().endswith('.pdf'):
            images = convert_from_path(file_path, first_page=1, last_page=1, dpi=150, thread_count=1)
            return images[0].convert('RGB')
        return Image.open(file_path).convert('RGB')
    except Exception as e:
        logging.error(f"Error preprocessing {file_path} for OCR: {e}")
        return None

def extract_tag(file_path):
    """
    Extract tag from an image or PDF using OCR.
    Returns (file_path, detected_doc_type).
    """
    try:
        img = preprocess_image_for_ocr(file_path)
        if img is None:
            return file_path, None

        img = img.convert('L')
        text = pytesseract.image_to_string(img, lang='eng', config='--oem 1 --psm 3 -c tessedit_do_invert=0')

        for doc_type, tag in DOCUMENT_TAGS.items():
            if re.search(r'\b' + re.escape(tag) + r'\b', text, re.IGNORECASE):
                return file_path, doc_type
        return file_path, None
    except Exception as e:
        logging.error(f"Error extracting tag from {file_path}: {e}")
        return file_path, None

def preprocess_image_for_training(file_path):
    """
    Preprocess image or PDF for training: resize, normalize.
    Returns (image_array, file_path).
    """
    try:
        if file_path.lower().endswith('.pdf'):
            images = convert_from_path(file_path, first_page=1, last_page=1, dpi=150, thread_count=1)
            img = images[0].convert('RGB')
        else:
            img = Image.open(file_path).convert('RGB')

        img = img.resize((IMG_WIDTH, IMG_HEIGHT), Image.LANCZOS)  # Use Image.LANCZOS for compatibility
        img_array = np.array(img) / 255.0
        return img_array, file_path
    except Exception as e:
        logging.error(f"Error preprocessing {file_path} for training: {e}")
        return None, file_path

def validate_folder(folder_path, expected_doc_type):
    """
    Validate all files in a folder using tag-based OCR.
    Returns (total_files, correct_tags, files_for_training, labels_for_training).
    """
    total_files = 0
    correct_tags = 0
    files_to_process = []
    files_for_training = []
    labels_for_training = []

    for subfolder in ['clear', 'unclear']:
        subfolder_path = os.path.join(folder_path, subfolder)
        if not os.path.exists(subfolder_path):
            continue

        for filename in os.listdir(subfolder_path):
            if filename.lower().endswith(('.png', '.jpg', '.jpeg', '.pdf')):
                file_path = os.path.join(subfolder_path, filename)
                files_to_process.append(file_path)
                total_files += 1

    if total_files == 0:
        logging.info(f"No files to process in folder {expected_doc_type}")
        return 0, 0, [], []

    # Validate tags in parallel (reduced processes to prevent memory issues)
    num_processes = min(cpu_count(), total_files)  # Reduced processes
    logging.info(f"Validating {total_files} files in folder {expected_doc_type} with {num_processes} processes")
    start_time = time.time()
    with Pool(processes=num_processes) as pool:
        results = pool.map(extract_tag, files_to_process)
    end_time = time.time()
    logging.info(f"Tag validation for folder {expected_doc_type} took {end_time - start_time:.2f} seconds")

    # Process validation results
    folder_results = []
    for file_path, detected_tag in results:
        filename = os.path.basename(file_path)
        subfolder = 'clear' if 'clear' in file_path else 'unclear'
        result = {
            'file': filename,
            'subfolder': subfolder,
            'expected': expected_doc_type,
            'detected': detected_tag
        }
        folder_results.append(result)

        if detected_tag:
            if detected_tag == expected_doc_type:
                correct_tags += 1
                files_for_training.append(file_path)
                labels_for_training.append(expected_doc_type)
            else:
                logging.warning(f"Mismatch for {filename}: Expected {expected_doc_type}, Got {detected_tag}")
        else:
            logging.warning(f"No tag detected in {filename} (Subfolder: {subfolder})")

    accuracy = (correct_tags / total_files * 100) if total_files > 0 else 0
    logging.info(f"Tag Validation for folder {expected_doc_type} - Total files: {total_files}, Correct tags: {correct_tags}, Accuracy: {accuracy:.2f}%")

    with open(f'validation_results_{expected_doc_type}.txt', 'w') as f:
        for result in folder_results:
            f.write(f"File: {result['file']}, Subfolder: {result['subfolder']}, Expected: {result['expected']}, Detected: {result['detected']}\n")
        f.write(f"\nTotal files: {total_files}, Correct tags: {correct_tags}, Accuracy: {accuracy:.2f}%")

    return total_files, correct_tags, files_for_training, labels_for_training

def load_data_for_training(files):
    """
    Load and preprocess images for training in parallel.
    Returns (images, files).
    """
    num_processes = min(cpu_count(), len(files))  # Reduced processes
    with Pool(processes=num_processes) as pool:
        results = pool.map(preprocess_image_for_training, files)

    images = []
    valid_files = []
    for img_array, file_path in results:
        if img_array is not None:
            images.append(img_array)
            valid_files.append(file_path)

    return images, valid_files

def build_cnn_model(num_classes):
    """
    Build a CNN model for document classification.
    """
    model = models.Sequential([
        layers.Conv2D(32, (3, 3), activation='relu', input_shape=(IMG_HEIGHT, IMG_WIDTH, 3)),
        layers.MaxPooling2D((2, 2)),
        layers.Conv2D(64, (3, 3), activation='relu'),
        layers.MaxPooling2D((2, 2)),
        layers.Conv2D(128, (3, 3), activation='relu'),
        layers.MaxPooling2D((2, 2)),
        layers.Flatten(),
        layers.Dense(128, activation='relu'),
        layers.Dropout(0.5),
        layers.Dense(num_classes, activation='softmax')
    ])

    model.compile(optimizer='adam',
                  loss='sparse_categorical_crossentropy',
                  metrics=['accuracy'])
    return model

def train_model(dataset_dir):
    """
    Validate dataset using tags, then train a CNN model and save it as bestmodel.h5.
    """
    overall_total_files = 0
    overall_correct_tags = 0
    all_files_for_training = []
    all_labels_for_training = []

    # Validate each folder sequentially
    for doc_type in DOCUMENT_CLASSES:
        folder_path = os.path.join(dataset_dir, doc_type)
        if not os.path.exists(folder_path):
            logging.warning(f"Folder {folder_path} does not exist")
            continue

        logging.info(f"\nStarting tag validation for folder: {doc_type}")
        total_files, correct_tags, files_for_training, labels_for_training = validate_folder(folder_path, doc_type)
        overall_total_files += total_files
        overall_correct_tags += correct_tags
        all_files_for_training.extend(files_for_training)
        all_labels_for_training.extend(labels_for_training)

    # Log overall tag validation summary
    overall_accuracy = (overall_correct_tags / overall_total_files * 100) if overall_total_files > 0 else 0
    logging.info(f"\nTag Validation Complete. Total files: {overall_total_files}, Correct tags: {overall_correct_tags}, Accuracy: {overall_accuracy:.2f}%")
    with open('validation_summary.txt', 'w') as f:
        f.write(f"Tag Validation - Total files: {overall_total_files}, Correct tags: {overall_correct_tags}, Accuracy: {overall_accuracy:.2f}%\n")

    if not all_files_for_training:
        logging.error("No valid files for training after tag validation")
        return

    # Load and preprocess images for training
    logging.info(f"Loading {len(all_files_for_training)} images for training")
    start_time = time.time()
    all_images, valid_files = load_data_for_training(all_files_for_training)
    all_labels = [label for file_path, label in zip(all_files_for_training, all_labels_for_training) if file_path in valid_files]
    end_time = time.time()
    logging.info(f"Data loading for training took {end_time - start_time:.2f} seconds")

    if not all_images:
        logging.error("No images loaded for training")
        return

    # Convert to numpy arrays
    X = np.array(all_images)
    y = np.array(all_labels)

    # Encode labels
    label_encoder = LabelEncoder()
    y_encoded = label_encoder.fit_transform(y)

    # Split into train and test sets
    X_train, X_test, y_train, y_test = train_test_split(X, y_encoded, test_size=0.2, random_state=42)

    # Data augmentation
    datagen = ImageDataGenerator(
        rotation_range=10,
        width_shift_range=0.1,
        height_shift_range=0.1,
        zoom_range=0.1,
        horizontal_flip=False
    )
    datagen.fit(X_train)

    # Build and train the model
    model = build_cnn_model(num_classes=len(DOCUMENT_CLASSES))
    logging.info("Starting model training")
    start_time = time.time()
    history = model.fit(
        datagen.flow(X_train, y_train, batch_size=BATCH_SIZE),
        epochs=EPOCHS,
        validation_data=(X_test, y_test),
        verbose=1
    )
    end_time = time.time()
    logging.info(f"Model training took {end_time - start_time:.2f} seconds")

    # Evaluate the model
    test_loss, test_accuracy = model.evaluate(X_test, y_test, verbose=0)
    logging.info(f"Test Accuracy of CNN Model: {test_accuracy * 100:.2f}%")

    # Save the model
    model.save('bestmodel.h5')
    logging.info("Model saved as bestmodel.h5")

    # Save results to a file
    with open('training_results.txt', 'w') as f:
        f.write(f"Tag Validation Accuracy: {overall_accuracy:.2f}%\n")
        f.write(f"CNN Test Accuracy: {test_accuracy * 100:.2f}%\n")
        f.write(f"Training Time: {end_time - start_time:.2f} seconds\n")
        f.write(f"Number of Training Samples: {len(X_train)}\n")
        f.write(f"Number of Test Samples: {len(X_test)}\n")

if __name__ == '__main__':
    DATASET_DIR = r'C:\Users\chandu\OneDrive\Desktop\validate\data'
    if not os.path.exists(DATASET_DIR):
        logging.error(f"Dataset directory {DATASET_DIR} does not exist")
    else:
        train_model(DATASET_DIR)