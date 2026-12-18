import sqlite3
import json
import os
from datetime import datetime
from config import Config

def get_db_connection():
    conn = sqlite3.connect(Config.DATABASE)
    conn.row_factory = sqlite3.Row
    return conn

def init_db():
    conn = get_db_connection()
    cursor = conn.cursor()
    
    # Check if table needs upgrade
    cursor.execute("PRAGMA table_info(admissions)")
    cols = [column[1] for column in cursor.fetchall()]
    if cols and 'student_name_tamil' not in cols:
        cursor.execute("DROP TABLE admissions")

    cursor.execute('''
        CREATE TABLE IF NOT EXISTS admissions (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            application_no TEXT UNIQUE NOT NULL,
            student_name TEXT NOT NULL,
            student_name_tamil TEXT,
            dob TEXT NOT NULL,
            gender TEXT NOT NULL,
            blood_group TEXT,
            mother_tongue TEXT,
            nationality TEXT,
            aadhaar_no TEXT,
            grade TEXT NOT NULL,
            father_name TEXT NOT NULL,
            mother_name TEXT NOT NULL,
            parent_occupation TEXT,
            phone TEXT NOT NULL,
            emergency_contact TEXT,
            email TEXT,
            address TEXT NOT NULL,
            pincode TEXT,
            preschool_details TEXT,
            previous_school TEXT,
            previous_board TEXT,
            academic_year TEXT,
            emis_number TEXT,
            previous_marks TEXT,
            hsc_stream TEXT,
            medium_instruction TEXT,
            community_category TEXT,
            medical_details TEXT,
            transport_required TEXT,
            student_photo TEXT,
            birth_certificate TEXT,
            tc_document TEXT,
            status TEXT DEFAULT 'Pending',
            submitted_at TEXT NOT NULL
        )
    ''')
    
    # Table for Contact Messages
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS contact_messages (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            email TEXT NOT NULL,
            phone TEXT,
            subject TEXT NOT NULL,
            message TEXT NOT NULL,
            submitted_at TEXT NOT NULL
        )
    ''')

    # Module Tables
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS staff (
            id TEXT PRIMARY KEY,
            name TEXT NOT NULL,
            type TEXT NOT NULL,
            role TEXT NOT NULL,
            phone TEXT NOT NULL,
            email TEXT,
            salary INTEGER DEFAULT 30000,
            status TEXT DEFAULT 'Present'
        )
    ''')

    cursor.execute('''
        CREATE TABLE IF NOT EXISTS student_attendance (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            roll TEXT NOT NULL,
            name TEXT NOT NULL,
            grade TEXT NOT NULL,
            status TEXT DEFAULT 'Present',
            date TEXT DEFAULT CURRENT_DATE
        )
    ''')

    cursor.execute('''
        CREATE TABLE IF NOT EXISTS exams (
            code TEXT PRIMARY KEY,
            name TEXT NOT NULL,
            grade TEXT NOT NULL,
            subject TEXT DEFAULT 'General',
            date TEXT NOT NULL,
            max INTEGER DEFAULT 100
        )
    ''')

    cursor.execute('''
        CREATE TABLE IF NOT EXISTS books (
            isbn TEXT PRIMARY KEY,
            title TEXT NOT NULL,
            author TEXT NOT NULL,
            category TEXT NOT NULL,
            copies INTEGER DEFAULT 10,
            status TEXT DEFAULT 'Available'
        )
    ''')

    cursor.execute('''
        CREATE TABLE IF NOT EXISTS bus_routes (
            routeNo TEXT PRIMARY KEY,
            start TEXT NOT NULL,
            dest TEXT NOT NULL,
            stops TEXT NOT NULL,
            bus TEXT DEFAULT 'Bus No 1',
            fee INTEGER DEFAULT 1000
        )
    ''')

    cursor.execute('''
        CREATE TABLE IF NOT EXISTS vehicles (
            busNo TEXT PRIMARY KEY,
            regNo TEXT NOT NULL,
            capacity INTEGER DEFAULT 50,
            driver TEXT NOT NULL,
            fitness TEXT DEFAULT '2027-12-31',
            status TEXT DEFAULT 'Active Service'
        )
    ''')

    cursor.execute('''
        CREATE TABLE IF NOT EXISTS drivers (
            driverId TEXT PRIMARY KEY,
            name TEXT NOT NULL,
            license TEXT NOT NULL,
            phone TEXT NOT NULL,
            bus TEXT DEFAULT 'Bus No 1'
        )
    ''')
    
    conn.commit()
    conn.close()
    
    if not os.path.exists(Config.JSON_BACKUP):
        sync_to_json()

def clear_all_admissions():
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute("DELETE FROM admissions")
    conn.commit()
    conn.close()
    sync_to_json()
    return True

def get_module_data(table_name):
    allowed_tables = ['staff', 'student_attendance', 'exams', 'books', 'bus_routes', 'vehicles', 'drivers']
    if table_name not in allowed_tables:
        return []
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute(f"SELECT * FROM {table_name}")
    rows = cursor.fetchall()
    conn.close()
    return [dict(r) for r in rows]

def clear_module_data(table_name):
    allowed_tables = ['staff', 'student_attendance', 'exams', 'books', 'bus_routes', 'vehicles', 'drivers']
    if table_name not in allowed_tables:
        return False
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute(f"DELETE FROM {table_name}")
    conn.commit()
    conn.close()
    return True

def sync_to_json():
    """Backup admissions table into admissions.json"""
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM admissions ORDER BY id DESC")
    rows = cursor.fetchall()
    conn.close()
    
    admissions_list = [dict(row) for row in rows]
    
    with open(Config.JSON_BACKUP, 'w', encoding='utf-8') as f:
        json.dump(admissions_list, f, indent=2)

def add_admission(data):
    conn = get_db_connection()
    cursor = conn.cursor()
    
    timestamp_id = int(datetime.now().timestamp() * 1000) % 10000
    app_no = f"SMS-2026-{timestamp_id:04d}"
    submitted_at = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    
    cursor.execute('''
        INSERT INTO admissions (
            application_no, student_name, student_name_tamil, dob, gender,
            blood_group, mother_tongue, nationality, aadhaar_no, grade,
            father_name, mother_name, parent_occupation, phone, emergency_contact,
            email, address, pincode, preschool_details, previous_school,
            previous_board, academic_year, emis_number, previous_marks,
            hsc_stream, medium_instruction, community_category, medical_details,
            transport_required, student_photo, birth_certificate, tc_document,
            status, submitted_at
        ) VALUES (
            ?, ?, ?, ?, ?,
            ?, ?, ?, ?, ?,
            ?, ?, ?, ?, ?,
            ?, ?, ?, ?, ?,
            ?, ?, ?, ?,
            ?, ?, ?, ?,
            ?, ?, ?, ?,
            'Pending', ?
        )
    ''', (
        app_no,
        data.get('student_name'),
        data.get('student_name_tamil', ''),
        data.get('dob'),
        data.get('gender', 'Not Specified'),
        data.get('blood_group', ''),
        data.get('mother_tongue', ''),
        data.get('nationality', 'Indian'),
        data.get('aadhaar_no', ''),
        data.get('grade'),
        data.get('father_name'),
        data.get('mother_name'),
        data.get('parent_occupation', ''),
        data.get('phone'),
        data.get('emergency_contact', ''),
        data.get('email', ''),
        data.get('address'),
        data.get('pincode', ''),
        data.get('preschool_details', ''),
        data.get('previous_school', ''),
        data.get('previous_board', ''),
        data.get('academic_year', ''),
        data.get('emis_number', ''),
        data.get('previous_marks', ''),
        data.get('hsc_stream', ''),
        data.get('medium_instruction', ''),
        data.get('community_category', ''),
        data.get('medical_details', ''),
        data.get('transport_required', 'No'),
        data.get('student_photo', ''),
        data.get('birth_certificate', ''),
        data.get('tc_document', ''),
        submitted_at
    ))
    
    conn.commit()
    inserted_id = cursor.lastrowid
    conn.close()
    
    sync_to_json()
    return app_no, inserted_id

def get_all_admissions(search_query=None, status_filter=None, grade_filter=None):
    conn = get_db_connection()
    cursor = conn.cursor()
    
    sql = "SELECT * FROM admissions WHERE 1=1"
    params = []
    
    if status_filter and status_filter != 'All':
        sql += " AND status = ?"
        params.append(status_filter)
        
    if grade_filter and grade_filter != 'All':
        sql += " AND grade = ?"
        params.append(grade_filter)
        
    if search_query:
        sql += " AND (student_name LIKE ? OR father_name LIKE ? OR mother_name LIKE ? OR application_no LIKE ? OR phone LIKE ?)"
        q = f"%{search_query}%"
        params.extend([q, q, q, q, q])
        
    sql += " ORDER BY id DESC"
    
    cursor.execute(sql, params)
    rows = cursor.fetchall()
    conn.close()
    
    return [dict(row) for row in rows]

def update_admission_status(admission_id, new_status):
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute("UPDATE admissions SET status = ? WHERE id = ?", (new_status, admission_id))
    conn.commit()
    conn.close()
    sync_to_json()
    return True

def delete_admission(admission_id):
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute("DELETE FROM admissions WHERE id = ? OR application_no = ?", (admission_id, str(admission_id)))
    conn.commit()
    conn.close()
    sync_to_json()
    return True

def add_contact_message(data):
    conn = get_db_connection()
    cursor = conn.cursor()
    submitted_at = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    cursor.execute('''
        INSERT INTO contact_messages (name, email, phone, subject, message, submitted_at)
        VALUES (?, ?, ?, ?, ?, ?)
    ''', (
        data.get('name'),
        data.get('email'),
        data.get('phone', ''),
        data.get('subject'),
        data.get('message'),
        submitted_at
    ))
    conn.commit()
    conn.close()
    return True

def get_stats():
    conn = get_db_connection()
    cursor = conn.cursor()
    
    cursor.execute("SELECT COUNT(*) as total FROM admissions")
    total = cursor.fetchone()['total']
    
    cursor.execute("SELECT COUNT(*) as pending FROM admissions WHERE status = 'Pending'")
    pending = cursor.fetchone()['pending']
    
    cursor.execute("SELECT COUNT(*) as approved FROM admissions WHERE status = 'Approved'")
    approved = cursor.fetchone()['approved']
    
    cursor.execute("SELECT COUNT(*) as rejected FROM admissions WHERE status = 'Rejected'")
    rejected = cursor.fetchone()['rejected']
    
    conn.close()
    return {
        'total': total,
        'pending': pending,
        'approved': approved,
        'rejected': rejected
    }
