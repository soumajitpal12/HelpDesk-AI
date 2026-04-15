"""
Student Support Ticket System — v2
Flask Application Factory
Uses: Flask + sqlite3 (no external ORM)
"""
import os
import sqlite3
from flask import Flask, g

DB_PATH = None


def get_db():
    if 'db' not in g:
        g.db = sqlite3.connect(DB_PATH, detect_types=sqlite3.PARSE_DECLTYPES)
        g.db.row_factory = sqlite3.Row
        g.db.execute("PRAGMA journal_mode=WAL")
        g.db.execute("PRAGMA foreign_keys=ON")
    return g.db


def close_db(e=None):
    db = g.pop('db', None)
    if db is not None:
        db.close()


def create_app():
    global DB_PATH
    app = Flask(__name__, instance_relative_config=True)
    app.config['SECRET_KEY'] = os.environ.get('SECRET_KEY', 'dev-secret-key-2024')
    app.config['GROQ_API_KEY'] = os.environ.get('GROQ_API_KEY', '')

    os.makedirs(app.instance_path, exist_ok=True)
    DB_PATH = os.path.join(app.instance_path, 'support.db')

    app.teardown_appcontext(close_db)

    from app.blueprints.main import main_bp
    from app.blueprints.auth import auth_bp
    from app.blueprints.student import student_bp
    from app.blueprints.staff import staff_bp
    from app.blueprints.admin import admin_bp
    from app.blueprints.ai_api import ai_bp

    app.register_blueprint(main_bp)
    app.register_blueprint(auth_bp)
    app.register_blueprint(student_bp)
    app.register_blueprint(staff_bp)
    app.register_blueprint(admin_bp)
    app.register_blueprint(ai_bp)

    with app.app_context():
        init_db()
        seed_data()

    return app


def init_db():
    db = get_db()
    db.executescript("""
    CREATE TABLE IF NOT EXISTS users (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        name TEXT NOT NULL,
        email TEXT UNIQUE NOT NULL,
        password_hash TEXT,
        role TEXT NOT NULL DEFAULT 'student',
        is_active INTEGER DEFAULT 1,
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
    );
    CREATE TABLE IF NOT EXISTS student_records (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        student_id TEXT UNIQUE NOT NULL,
        name TEXT NOT NULL,
        branch TEXT,
        room_number TEXT,
        is_registered INTEGER DEFAULT 0
    );
    CREATE TABLE IF NOT EXISTS student_profiles (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER NOT NULL,
        student_id TEXT UNIQUE NOT NULL,
        branch TEXT,
        room_number TEXT,
        FOREIGN KEY(user_id) REFERENCES users(id)
    );
    CREATE TABLE IF NOT EXISTS departments (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        name TEXT NOT NULL,
        category TEXT NOT NULL,
        email TEXT,
        phone TEXT,
        description TEXT
    );
    CREATE TABLE IF NOT EXISTS staff (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER NOT NULL,
        department_id INTEGER,
        employee_id TEXT UNIQUE,
        FOREIGN KEY(user_id) REFERENCES users(id),
        FOREIGN KEY(department_id) REFERENCES departments(id)
    );
    CREATE TABLE IF NOT EXISTS tickets (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        ticket_number TEXT UNIQUE,
        title TEXT NOT NULL,
        description TEXT NOT NULL,
        category TEXT DEFAULT 'General',
        priority TEXT DEFAULT 'Normal',
        status TEXT DEFAULT 'Open',
        ai_suggestion TEXT,
        student_id INTEGER NOT NULL,
        department_id INTEGER,
        assigned_to_id INTEGER,
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
        updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
        resolved_at TIMESTAMP,
        rating INTEGER,
        rating_comment TEXT,
        FOREIGN KEY(student_id) REFERENCES users(id),
        FOREIGN KEY(department_id) REFERENCES departments(id),
        FOREIGN KEY(assigned_to_id) REFERENCES staff(id)
    );
    CREATE TABLE IF NOT EXISTS comments (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        content TEXT NOT NULL,
        ticket_id INTEGER NOT NULL,
        author_id INTEGER NOT NULL,
        is_internal INTEGER DEFAULT 0,
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
        FOREIGN KEY(ticket_id) REFERENCES tickets(id),
        FOREIGN KEY(author_id) REFERENCES users(id)
    );
    CREATE TABLE IF NOT EXISTS announcements (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        title TEXT NOT NULL,
        content TEXT NOT NULL,
        author_id INTEGER NOT NULL,
        is_active INTEGER DEFAULT 1,
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
        FOREIGN KEY(author_id) REFERENCES users(id)
    );
    CREATE TABLE IF NOT EXISTS contact_messages (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        name TEXT NOT NULL,
        email TEXT NOT NULL,
        subject TEXT NOT NULL,
        message TEXT NOT NULL,
        is_read INTEGER DEFAULT 0,
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
    );
    CREATE TABLE IF NOT EXISTS ticket_attachments (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        ticket_id INTEGER NOT NULL,
        filename TEXT NOT NULL,
        original_name TEXT NOT NULL,
        uploaded_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
        FOREIGN KEY(ticket_id) REFERENCES tickets(id)
    );
    """)
    db.commit()


def seed_data():
    from werkzeug.security import generate_password_hash
    db = get_db()

    if db.execute("SELECT COUNT(*) FROM departments").fetchone()[0] == 0:
        depts = [
            ('Technical Support', 'Technical', 'tech@college.edu', '+91-9876540001',
             'Handles IT issues, portal access, software and hardware problems.'),
            ('Hostel Management', 'Hostel', 'hostel@college.edu', '+91-9876540002',
             'Manages room allocation, maintenance, and hostel-related complaints.'),
            ('Academic Affairs', 'Academic', 'academic@college.edu', '+91-9876540003',
             'Handles course registrations, grades, attendance, and academic queries.'),
            ('Library Services', 'Library', 'library@college.edu', '+91-9876540004',
             'Manages book issuing, returns, digital resources, and library access.'),
            ('Transport', 'Transport', 'transport@college.edu', '+91-9876540005',
             'Oversees bus routes, passes, and transportation-related issues.'),
            ('General', 'General', 'general@college.edu', '+91-9876540006',
             'All other general queries and miscellaneous support requests.'),
        ]
        db.executemany(
            "INSERT INTO departments (name, category, email, phone, description) VALUES (?,?,?,?,?)",
            depts
        )
        db.commit()
    else:
        # Add new columns if they don't exist (migration)
        try:
            db.execute("ALTER TABLE departments ADD COLUMN email TEXT")
        except Exception:
            pass
        try:
            db.execute("ALTER TABLE departments ADD COLUMN phone TEXT")
        except Exception:
            pass
        try:
            db.execute("ALTER TABLE departments ADD COLUMN description TEXT")
        except Exception:
            pass
        db.commit()

    if not db.execute("SELECT id FROM users WHERE email=?", ('admin@college.edu',)).fetchone():
        db.execute(
            "INSERT INTO users (name, email, password_hash, role) VALUES (?,?,?,?)",
            ('System Admin', 'admin@college.edu', generate_password_hash('admin123'), 'admin')
        )
        db.commit()

    if db.execute("SELECT COUNT(*) FROM users WHERE role='staff'").fetchone()[0] == 0:
        staff_data = [
            ('Tech Support Team', 'tech@college.edu', 'Technical'),
            ('Hostel Warden', 'hostel@college.edu', 'Hostel'),
            ('Academic Office', 'academic@college.edu', 'Academic'),
        ]
        for name, email, dept_cat in staff_data:
            dept = db.execute("SELECT id FROM departments WHERE category=?", (dept_cat,)).fetchone()
            db.execute(
                "INSERT INTO users (name, email, password_hash, role) VALUES (?,?,?,?)",
                (name, email, generate_password_hash('staff123'), 'staff')
            )
            uid = db.execute("SELECT last_insert_rowid()").fetchone()[0]
            db.execute(
                "INSERT INTO staff (user_id, department_id, employee_id) VALUES (?,?,?)",
                (uid, dept['id'] if dept else 1, f'EMP{uid:03d}')
            )
        db.commit()

    if db.execute("SELECT COUNT(*) FROM student_records").fetchone()[0] == 0:
        students = [
            ('STU001', 'Aarav Sharma', 'CSE', 'A-101'),
            ('STU002', 'Priya Patel', 'ECE', 'B-202'),
            ('STU003', 'Rohan Mehta', 'ME', 'C-303'),
            ('STU004', 'Sneha Roy', 'CSE', 'A-105'),
            ('STU005', 'Amit Kumar', 'Civil', 'B-210'),
        ]
        db.executemany(
            "INSERT INTO student_records (student_id, name, branch, room_number) VALUES (?,?,?,?)",
            students
        )
        db.commit()

    if db.execute("SELECT COUNT(*) FROM announcements").fetchone()[0] == 0:
        admin = db.execute("SELECT id FROM users WHERE role='admin' LIMIT 1").fetchone()
        if admin:
            db.execute(
                "INSERT INTO announcements (title, content, author_id) VALUES (?,?,?)",
                ('Welcome to HelpDesk AI!',
                 'This is the official student support portal. Submit your tickets here and our team will assist you promptly. Available 24/7 with AI-powered support.',
                 admin['id'])
            )
            db.commit()
