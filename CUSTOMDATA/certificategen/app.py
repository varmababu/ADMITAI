
from flask import Flask, render_template, request, jsonify, send_file
from PIL import Image, ImageDraw, ImageFont
import io
import base64
import random
import os
from datetime import datetime
import zipfile
import tempfile

app = Flask(__name__)

# Sample data for certificate generation
FIRST_NAMES = [
    'Aarav', 'Vivaan', 'Aditya', 'Vihaan', 'Arjun', 'Sai', 'Reyansh', 'Ayaan', 'Krishna', 'Ishaan',
    'Aadhya', 'Ananya', 'Diya', 'Sara', 'Kavya', 'Ira', 'Tara', 'Saanvi', 'Kiara', 'Myra',
    'Raj', 'Amit', 'Sunil', 'Ravi', 'Deepak', 'Manoj', 'Sandeep', 'Vikash', 'Ashish', 'Rohit',
    'Priya', 'Pooja', 'Neha', 'Sunita', 'Meera', 'Kavita', 'Sita', 'Geeta', 'Rita', 'Nita'
]

LAST_NAMES = [
    'Sharma', 'Verma', 'Gupta', 'Kumar', 'Singh', 'Agarwal', 'Jain', 'Mehta', 'Shah', 'Patel',
    'Reddy', 'Nair', 'Pillai', 'Menon', 'Rao', 'Krishnan', 'Iyer', 'Subramanian', 'Raman', 'Devi'
]

SCHOOL_NAMES = {
    'CBSE': ['Kendriya Vidyalaya No. 1', 'DAV Public School', 'Delhi Public School', 'Ryan International School'],
    'ICSE': ['La Martiniere School', 'Bishop Cotton School', 'St. Xavier\'s School', 'Cathedral School'],
    'SSC': ['Government High School', 'Zilla Parishad School', 'Municipal School', 'State Board School']
}

SUBJECTS = {
    'CBSE': [
        {'name': 'English', 'maxMarks': 100},
        {'name': 'Hindi', 'maxMarks': 100},
        {'name': 'Mathematics', 'maxMarks': 100},
        {'name': 'Science', 'maxMarks': 100},
        {'name': 'Social Science', 'maxMarks': 100}
    ],
    'ICSE': [
        {'name': 'English Language', 'maxMarks': 100},
        {'name': 'English Literature', 'maxMarks': 100},
        {'name': 'Mathematics', 'maxMarks': 100},
        {'name': 'Physics', 'maxMarks': 100},
        {'name': 'Chemistry', 'maxMarks': 100},
        {'name': 'Biology', 'maxMarks': 100}
    ],
    'SSC': [
        {'name': 'First Language', 'maxMarks': 100},
        {'name': 'Second Language', 'maxMarks': 100},
        {'name': 'Mathematics', 'maxMarks': 100},
        {'name': 'General Science', 'maxMarks': 100},
        {'name': 'Social Studies', 'maxMarks': 100}
    ]
}

def generate_random_marks(max_marks):
    percentage = 60 + random.random() * 35  # 60-95%
    return round((percentage / 100) * max_marks)

def calculate_grade(percentage):
    if percentage >= 91: return 'A1'
    elif percentage >= 81: return 'A2'
    elif percentage >= 71: return 'B1'
    elif percentage >= 61: return 'B2'
    elif percentage >= 51: return 'C1'
    elif percentage >= 41: return 'C2'
    elif percentage >= 33: return 'D'
    return 'E'

def generate_roll_number(board):
    year = datetime.now().year
    random_num = random.randint(1, 999999)
    
    if board == 'CBSE':
        return f"{year}{random_num:06d}"
    elif board == 'ICSE':
        return f"IC{year}{random_num:05d}"
    else:  # SSC
        return f"{random_num:010d}"

def generate_registration_number(board):
    random_num = random.randint(1, 9999999)
    
    if board == 'CBSE':
        return f"CBSE{random_num:07d}"
    elif board == 'ICSE':
        return f"ICSE{random_num:07d}"
    else:  # SSC
        return f"PC/21/30475/0253700/{random_num:01d}"

def generate_certificate_data(board, document_type):
    first_name = random.choice(FIRST_NAMES)
    last_name = random.choice(LAST_NAMES)
    student_name = f"{first_name} {last_name}"
    
    school_name = random.choice(SCHOOL_NAMES[board])
    year_of_passing = str(2020 + random.randint(0, 3))
    
    # Generate subjects with marks
    board_subjects = SUBJECTS[board]
    generated_subjects = []
    
    for subject in board_subjects:
        marks_obtained = generate_random_marks(subject['maxMarks'])
        percentage = (marks_obtained / subject['maxMarks']) * 100
        
        generated_subjects.append({
            'name': subject['name'],
            'marksObtained': marks_obtained,
            'maxMarks': subject['maxMarks'],
            'grade': calculate_grade(percentage)
        })
    
    # Calculate totals
    total_max_marks = sum(subject['maxMarks'] for subject in generated_subjects)
    total_marks = sum(subject['marksObtained'] for subject in generated_subjects)
    percentage = round((total_marks / total_max_marks) * 100)
    
    return {
        'studentName': student_name,
        'rollNumber': generate_roll_number(board),
        'registrationNumber': generate_registration_number(board),
        'schoolName': school_name,
        'yearOfPassing': year_of_passing,
        'subjects': generated_subjects,
        'totalMarks': total_marks,
        'percentage': percentage,
        'grade': calculate_grade(percentage),
        'board': board,
        'certificateNumber': f"{board}{random.randint(1, 999999):06d}",
        'issueDate': datetime.now().strftime('%d/%m/%Y'),
        'documentType': document_type
    }

def create_certificate_image(data):
    # Create image
    img = Image.new('RGB', (800, 600), color='white')
    draw = ImageDraw.Draw(img)
    
    # Colors based on board
    colors = {
        'CBSE': {'primary': '#1e40af', 'secondary': '#3b82f6', 'border': '#2563eb'},
        'ICSE': {'primary': '#059669', 'secondary': '#10b981', 'border': '#059669'},
        'SSC': {'primary': '#0891b2', 'secondary': '#06b6d4', 'border': '#0891b2'}
    }
    
    board_colors = colors[data['board']]
    
    # Try to load fonts, fallback to default if not available
    try:
        title_font = ImageFont.truetype("arial.ttf", 24)
        header_font = ImageFont.truetype("arial.ttf", 18)
        text_font = ImageFont.truetype("arial.ttf", 12)
        small_font = ImageFont.truetype("arial.ttf", 10)
    except:
        title_font = ImageFont.load_default()
        header_font = ImageFont.load_default()
        text_font = ImageFont.load_default()
        small_font = ImageFont.load_default()
    
    # Draw borders
    draw.rectangle([10, 10, 790, 590], outline=board_colors['border'], width=8)
    draw.rectangle([20, 20, 780, 580], outline=board_colors['border'], width=2)
    
    # Document headers
    document_headers = {
        'class_10_ssc_cbse_icse': 'Board of Secondary Education',
        'standard_inter_icse': 'Board of Intermediate Education',
        'degree_diploma': 'University Examination Board',
        'pc_marks_memo': 'Provisional Certificate',
        'study_certificate': 'Study Certificate',
        'transfer_certificate': 'Transfer Certificate',
        'entrance_rank_card': 'Entrance Examination Board',
        'entrance_hall_ticket': 'Entrance Hall Ticket',
        'other_certificates': 'Government Certificate'
    }
    
    # Header
    header_text = document_headers.get(data['documentType'], 'Educational Certificate')
    draw.text((400, 60), header_text, fill=board_colors['primary'], font=header_font, anchor="mm")
    draw.text((400, 80), 'STATE BOARD, INDIA', fill=board_colors['primary'], font=text_font, anchor="mm")
    
    # Certificate title
    certificate_titles = {
        'class_10_ssc_cbse_icse': 'SECONDARY SCHOOL CERTIFICATE',
        'standard_inter_icse': 'INTERMEDIATE CERTIFICATE',
        'degree_diploma': 'DEGREE/DIPLOMA CERTIFICATE',
        'pc_marks_memo': 'PROVISIONAL CERTIFICATE',
        'study_certificate': 'STUDY CERTIFICATE',
        'transfer_certificate': 'TRANSFER CERTIFICATE',
        'entrance_rank_card': 'RANK CARD',
        'entrance_hall_ticket': 'HALL TICKET',
        'other_certificates': 'OFFICIAL CERTIFICATE'
    }
    
    title_text = certificate_titles.get(data['documentType'], 'CERTIFICATE')
    draw.text((400, 110), title_text, fill='#d73527', font=title_font, anchor="mm")
    
    # Registration number
    draw.text((400, 130), f"REGULAR {data['registrationNumber']}", fill='black', font=text_font, anchor="mm")
    
    # Student details
    y = 170
    details = [
        f"CERTIFIED THAT        : {data['studentName'].upper()}",
        f"ROLL NO.              : {data['rollNumber']}",
        f"SCHOOL                : {data['schoolName'].upper()}",
        f"YEAR OF PASSING       : {data['yearOfPassing']}",
        f"PERCENTAGE            : {data['percentage']}%",
        f"GRADE                 : {data['grade']}"
    ]
    
    for detail in details:
        draw.text((50, y), detail, fill='black', font=text_font)
        y += 25
    
    # Subjects table header
    y += 20
    draw.rectangle([50, y, 750, y + 25], fill=board_colors['secondary'])
    draw.text((150, y + 12), 'SUBJECT', fill='white', font=text_font, anchor="mm")
    draw.text((350, y + 12), 'MARKS', fill='white', font=text_font, anchor="mm")
    draw.text((450, y + 12), 'GRADE', fill='white', font=text_font, anchor="mm")
    
    # Subjects data
    y += 25
    for subject in data['subjects']:
        y += 18
        draw.text((60, y), subject['name'].upper(), fill='black', font=small_font)
        draw.text((320, y), f"{subject['marksObtained']}/{subject['maxMarks']}", fill='black', font=small_font)
        draw.text((440, y), subject['grade'], fill='black', font=small_font)
    
    # Footer
    draw.text((60, 540), 'Head of Institution/PRINCIPAL', fill='black', font=small_font)
    draw.text((650, 540), 'SECRETARY', fill='black', font=small_font)
    draw.text((60, 560), f"Date of Issue: {data['issueDate']}", fill='black', font=small_font)
    draw.text((740, 560), data['yearOfPassing'], fill='black', font=small_font)
    
    return img

@app.route('/')
def index():
    return send_file('index.html')

@app.route('/script.js')
def script():
    return send_file('script.js')

@app.route('/api/generate_certificate', methods=['POST'])
def generate_certificate():
    data = request.json
    board = data.get('board', 'SSC')
    document_type = data.get('documentType', 'class_10_ssc_cbse_icse')
    
    # Generate certificate data
    cert_data = generate_certificate_data(board, document_type)
    
    # Create image
    img = create_certificate_image(cert_data)
    
    # Convert to base64
    img_buffer = io.BytesIO()
    img.save(img_buffer, format='PNG')
    img_buffer.seek(0)
    img_base64 = base64.b64encode(img_buffer.getvalue()).decode()
    
    return jsonify({
        'image': f"data:image/png;base64,{img_base64}",
        'data': cert_data
    })

@app.route('/api/generate_dataset', methods=['POST'])
def generate_dataset():
    data = request.json
    board = data.get('board', 'SSC')
    document_type = data.get('documentType', 'class_10_ssc_cbse_icse')
    count = data.get('count', 10)
    
    # Create temporary directory for the dataset
    temp_dir = tempfile.mkdtemp()
    zip_path = os.path.join(temp_dir, f"{document_type}_{board}_dataset.zip")
    
    with zipfile.ZipFile(zip_path, 'w') as zip_file:
        for i in range(count):
            # Generate certificate data
            cert_data = generate_certificate_data(board, document_type)
            
            # Create image
            img = create_certificate_image(cert_data)
            
            # Save to zip
            img_buffer = io.BytesIO()
            img.save(img_buffer, format='PNG')
            img_buffer.seek(0)
            
            filename = f"{document_type}_{board}_{i+1:04d}.png"
            zip_file.writestr(filename, img_buffer.getvalue())
    
    return send_file(zip_path, as_attachment=True, download_name=f"{document_type}_{board}_dataset.zip")

if __name__ == '__main__':
    app.run(debug=True, host='0.0.0.0', port=8000)