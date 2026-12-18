from flask import Flask, render_template, request, jsonify, session, redirect, url_for, send_from_directory, make_response
import os
import json
import csv
import io
from werkzeug.utils import secure_filename
from functools import wraps
from config import Config
import database

try:
    from whitenoise import WhiteNoise
    HAS_WHITENOISE = True
except ImportError:
    HAS_WHITENOISE = False

app = Flask(__name__, static_folder='static', static_url_path='/static', template_folder='templates')
app.config.from_object(Config)

BASE_DIR = os.path.abspath(os.path.dirname(__file__))
STATIC_DIR = os.path.join(BASE_DIR, 'static')

if HAS_WHITENOISE and os.path.exists(STATIC_DIR):
    app.wsgi_app = WhiteNoise(app.wsgi_app, root=STATIC_DIR, prefix='static/')

if os.environ.get('VERCEL') or os.environ.get('AWS_LAMBDA_FUNCTION_NAME'):
    UPLOAD_FOLDER = '/tmp/uploads'
else:
    UPLOAD_FOLDER = os.path.join(BASE_DIR, 'static', 'uploads')

os.makedirs(UPLOAD_FOLDER, exist_ok=True)
app.config['UPLOAD_FOLDER'] = UPLOAD_FOLDER

# Initialize Database on startup
database.init_db()

@app.after_request
def add_cors_headers(response):
    origin = request.headers.get('Origin')
    if origin:
        response.headers['Access-Control-Allow-Origin'] = origin
        response.headers['Access-Control-Allow-Credentials'] = 'true'
        response.headers['Access-Control-Allow-Headers'] = 'Content-Type, Authorization'
        response.headers['Access-Control-Allow-Methods'] = 'GET, POST, PUT, DELETE, OPTIONS'
    return response

def admin_required(f):
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if not session.get('admin_logged_in'):
            return jsonify({'success': False, 'message': 'Unauthorized. Admin login required.'}), 401
        return f(*args, **kwargs)
    return decorated_function

# ----------------- PUBLIC ROUTES ----------------- #

@app.route('/')
@app.route('/index.html')
def home():
    try:
        return render_template('index.html')
    except Exception:
        return send_from_directory(BASE_DIR, 'index.html')

@app.route('/login')
@app.route('/login.html')
def login_page():
    session.pop('admin_logged_in', None)
    session.pop('admin_username', None)
    try:
        return render_template('login.html')
    except Exception:
        return send_from_directory(BASE_DIR, 'login.html')

@app.route('/admin')
@app.route('/admin.html')
def admin_page():
    try:
        return render_template('admin.html')
    except Exception:
        return send_from_directory(BASE_DIR, 'admin.html')



@app.route('/sitemap.xml')
def serve_sitemap():
    return send_from_directory(BASE_DIR, 'sitemap.xml', mimetype='application/xml')

@app.route('/robots.txt')
def serve_robots():
    return send_from_directory(BASE_DIR, 'robots.txt', mimetype='text/plain')

@app.route('/admissions.json')
def serve_admissions_json():
    """Serves the admissions JSON backup file"""
    return send_from_directory(os.path.abspath(os.path.dirname(__file__)), 'admissions.json')

# ----------------- PUBLIC API ENDPOINTS ----------------- #

def save_uploaded_file(file_obj, prefix):
    if not file_obj or file_obj.filename == '':
        return ''
    filename = secure_filename(file_obj.filename)
    unique_filename = f"{prefix}_{int(os.times().system * 1000)}_{filename}"
    save_path = os.path.join(app.config['UPLOAD_FOLDER'], unique_filename)
    file_obj.save(save_path)
    return f"static/uploads/{unique_filename}"

@app.route('/api/admissions/submit', methods=['POST'])
def submit_admission():
    try:
        # Support both JSON payload and Multipart Form Data (for file uploads)
        data = {}
        files = request.files

        if request.is_json:
            data = request.get_json() or {}
        else:
            data = request.form.to_dict()

        required_fields = ['student_name', 'dob', 'grade', 'father_name', 'mother_name', 'phone', 'address']
        for field in required_fields:
            if not data.get(field):
                return jsonify({'success': False, 'message': f'Field {field.replace("_", " ").title()} is required.'}), 400

        # Process Uploaded Documents if present
        student_photo_path = save_uploaded_file(files.get('student_photo'), 'photo') if files else data.get('student_photo', '')
        birth_certificate_path = save_uploaded_file(files.get('birth_certificate'), 'birth_cert') if files else data.get('birth_certificate', '')
        tc_document_path = save_uploaded_file(files.get('tc_document'), 'tc_doc') if files else data.get('tc_document', '')

        data['student_photo'] = student_photo_path
        data['birth_certificate'] = birth_certificate_path
        data['tc_document'] = tc_document_path

        app_no, inserted_id = database.add_admission(data)
        
        return jsonify({
            'success': True,
            'message': 'Admission application submitted successfully!',
            'application_no': app_no,
            'id': inserted_id
        }), 201

    except Exception as e:
        return jsonify({'success': False, 'message': f'Server Error: {str(e)}'}), 500

@app.route('/api/contact', methods=['POST'])
def submit_contact():
    try:
        data = request.get_json() or {}
        if not data.get('name') or not data.get('email') or not data.get('message'):
            return jsonify({'success': False, 'message': 'Name, Email, and Message are required.'}), 400

        database.add_contact_message(data)
        return jsonify({'success': True, 'message': 'Thank you! Your message has been sent to school management.'}), 200

    except Exception as e:
        return jsonify({'success': False, 'message': f'Server Error: {str(e)}'}), 500

# ----------------- AUTH API ENDPOINTS ----------------- #

@app.route('/api/admin/login', methods=['POST'])
def admin_login_api():
    data = request.get_json() or {}
    username = data.get('username')
    password = data.get('password')

    if username == Config.ADMIN_USERNAME and password == Config.ADMIN_PASSWORD:
        session['admin_logged_in'] = True
        session['admin_username'] = username
        return jsonify({'success': True, 'message': 'Admin authenticated successfully.'})
    else:
        return jsonify({'success': False, 'message': 'Invalid username or password.'}), 401

@app.route('/api/admin/logout', methods=['POST', 'GET'])
def admin_logout_api():
    session.pop('admin_logged_in', None)
    session.pop('admin_username', None)
    if request.method == 'GET':
        return redirect('/login.html')
    return jsonify({'success': True, 'message': 'Logged out successfully.'})

@app.route('/api/admin/check-auth')
def check_auth():
    return jsonify({
        'is_logged_in': session.get('admin_logged_in', False),
        'username': session.get('admin_username', '')
    })

# ----------------- SECURED ADMIN API ENDPOINTS ----------------- #

@app.route('/api/admissions', methods=['GET'])
@admin_required
def get_admissions_api():
    search_query = request.args.get('search')
    status_filter = request.args.get('status')
    grade_filter = request.args.get('grade')
    
    admissions = database.get_all_admissions(search_query, status_filter, grade_filter)
    stats = database.get_stats()
    
    return jsonify({
        'success': True,
        'count': len(admissions),
        'admissions': admissions,
        'stats': stats
    })

@app.route('/api/admissions/<int:admission_id>/status', methods=['POST'])
@admin_required
def update_status_api(admission_id):
    data = request.get_json() or {}
    new_status = data.get('status')
    if new_status not in ['Pending', 'Approved', 'Rejected']:
        return jsonify({'success': False, 'message': 'Invalid status choice.'}), 400

    database.update_admission_status(admission_id, new_status)
    return jsonify({'success': True, 'message': f'Status updated to {new_status}.'})

@app.route('/api/admissions/<admission_id>', methods=['DELETE'])
@admin_required
def delete_admission_api(admission_id):
    database.delete_admission(admission_id)
    return jsonify({'success': True, 'message': 'Admission record deleted.'})

@app.route('/api/admin/export/csv')
@admin_required
def export_csv_api():
    admissions = database.get_all_admissions()
    output = io.StringIO()
    writer = csv.writer(output)
    
    # Header
    writer.writerow([
        'Application No', 'Student Name', 'DOB', 'Gender', 'Grade Seeking',
        'Father Name', 'Mother Name', 'Phone', 'Email', 'Address',
        'Previous School', 'Student Photo', 'Birth Certificate', 'TC Document',
        'Status', 'Submitted At'
    ])
    
    for row in admissions:
        writer.writerow([
            row['application_no'], row['student_name'], row['dob'], row['gender'], row['grade'],
            row['father_name'], row['mother_name'], row['phone'], row['email'], row['address'],
            row['previous_school'], row['student_photo'], row['birth_certificate'], row['tc_document'],
            row['status'], row['submitted_at']
        ])
        
@app.route('/api/admissions/all', methods=['DELETE'])
@admin_required
def clear_all_admissions_api():
    database.clear_all_admissions()
    return jsonify({'success': True, 'message': 'All admissions cleared from database.'})

@app.route('/api/data/<module>', methods=['GET'])
@admin_required
def get_module_data_api(module):
    records = database.get_module_data(module)
    return jsonify({'success': True, 'module': module, 'data': records})

@app.route('/api/data/<module>/all', methods=['DELETE'])
@admin_required
def clear_module_data_api(module):
    database.clear_module_data(module)
    return jsonify({'success': True, 'module': module, 'message': f'All {module} records deleted.'})

if __name__ == '__main__':
    print("=================================================================")
    print(" SHARON MATRICULATION HIGHER SECONDARY SCHOOL MANAGEMENT SERVER ")
    print(" Server Running at: http://127.0.0.1:5000 ")
    print(" Admin Login: Username='admin' | Password='admin123'")
    print("=================================================================")
    app.run(debug=True, host='0.0.0.0', port=5000)
