"""Main Blueprint - Landing, About, Contact pages"""
from flask import Blueprint, render_template, redirect, url_for, session, request, flash
from app import get_db

main_bp = Blueprint('main', __name__)


@main_bp.route('/')
def landing():
    if session.get('user_id'):
        role = session.get('role')
        if role == 'admin':
            return redirect(url_for('admin.dashboard'))
        elif role == 'staff':
            return redirect(url_for('staff.dashboard'))
        else:
            return redirect(url_for('student.dashboard'))
    db = get_db()
    announcements = db.execute(
        "SELECT * FROM announcements WHERE is_active=1 ORDER BY created_at DESC LIMIT 3"
    ).fetchall()
    return render_template('landing.html', announcements=announcements)


@main_bp.route('/about')
def about():
    db = get_db()
    total_tickets = db.execute("SELECT COUNT(*) FROM tickets").fetchone()[0]
    resolved_tickets = db.execute(
        "SELECT COUNT(*) FROM tickets WHERE status IN ('Resolved','Closed')"
    ).fetchone()[0]
    total_students = db.execute("SELECT COUNT(*) FROM users WHERE role='student'").fetchone()[0]
    departments = db.execute("SELECT * FROM departments ORDER BY name").fetchall()
    stats = {
        'total_tickets': total_tickets,
        'resolved': resolved_tickets,
        'students': total_students,
        'departments': len(departments),
    }
    return render_template('main/about.html', stats=stats, departments=departments)


@main_bp.route('/contact', methods=['GET', 'POST'])
def contact():
    if request.method == 'POST':
        name = request.form.get('name', '').strip()
        email = request.form.get('email', '').strip()
        subject = request.form.get('subject', '').strip()
        message = request.form.get('message', '').strip()
        if not name or not email or not subject or not message:
            flash('All fields are required.', 'danger')
        else:
            db = get_db()
            db.execute(
                "INSERT INTO contact_messages (name, email, subject, message) VALUES (?,?,?,?)",
                (name, email, subject, message)
            )
            db.commit()
            flash('Your message has been sent! We will get back to you within 24 hours.', 'success')
            return redirect(url_for('main.contact'))
    db = get_db()
    departments = db.execute("SELECT * FROM departments ORDER BY name").fetchall()
    return render_template('main/contact.html', departments=departments)
