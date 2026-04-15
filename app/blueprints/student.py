"""Student Blueprint - Dashboard, ticket creation, chatbot, rating"""
from flask import Blueprint, render_template, redirect, url_for, flash, request, jsonify, session
from app import get_db
from app.auth_helpers import student_required
from app.ai_utils import analyze_text, chatbot_to_ticket

student_bp = Blueprint('student', __name__, url_prefix='/student')


@student_bp.route('/')
@student_bp.route('/dashboard')
@student_required
def dashboard():
    db = get_db()
    uid = session['user_id']
    tickets = db.execute(
        "SELECT * FROM tickets WHERE student_id=? ORDER BY created_at DESC", (uid,)
    ).fetchall()
    tickets = [dict(t) for t in tickets]
    stats = {
        'total': len(tickets),
        'open': sum(1 for t in tickets if t['status'] == 'Open'),
        'in_progress': sum(1 for t in tickets if t['status'] == 'In Progress'),
        'resolved': sum(1 for t in tickets if t['status'] in ('Resolved', 'Closed')),
    }
    # Announcements for student
    announcements = db.execute(
        "SELECT * FROM announcements WHERE is_active=1 ORDER BY created_at DESC LIMIT 3"
    ).fetchall()
    return render_template('student/dashboard.html', tickets=tickets, stats=stats,
                           announcements=announcements)


@student_bp.route('/tickets/new', methods=['GET', 'POST'])
@student_required
def new_ticket():
    if request.method == 'POST':
        title = request.form.get('title', '').strip()
        description = request.form.get('description', '').strip()
        category = request.form.get('category', 'General')
        priority = request.form.get('priority', 'Normal')
        ai_suggestion = request.form.get('ai_suggestion', '')

        if not title or not description:
            flash('Title and description are required.', 'danger')
            return redirect(url_for('student.new_ticket'))

        db = get_db()
        # FIX: map category string to department via category column
        dept = db.execute("SELECT id FROM departments WHERE category=?", (category,)).fetchone()
        dept_id = dept['id'] if dept else None

        # Auto-assign: find active staff in that department with least tickets
        assigned_staff_id = None
        if dept_id:
            s = db.execute(
                """SELECT s.id, COUNT(t.id) as ticket_count
                   FROM staff s
                   JOIN users u ON u.id = s.user_id
                   LEFT JOIN tickets t ON t.assigned_to_id = s.id AND t.status NOT IN ('Resolved','Closed')
                   WHERE s.department_id=? AND u.is_active=1
                   GROUP BY s.id
                   ORDER BY ticket_count ASC
                   LIMIT 1""",
                (dept_id,)
            ).fetchone()
            if s:
                assigned_staff_id = s['id']

        db.execute(
            """INSERT INTO tickets (title, description, category, priority, ai_suggestion,
               student_id, department_id, assigned_to_id)
               VALUES (?,?,?,?,?,?,?,?)""",
            (title, description, category, priority, ai_suggestion,
             session['user_id'], dept_id, assigned_staff_id)
        )
        tid = db.execute("SELECT last_insert_rowid()").fetchone()[0]
        ticket_number = f'TKT{tid:05d}'
        db.execute("UPDATE tickets SET ticket_number=? WHERE id=?", (ticket_number, tid))
        db.commit()

        flash(f'Ticket {ticket_number} submitted successfully!', 'success')
        return redirect(url_for('student.view_ticket', ticket_id=tid))

    db = get_db()
    departments = db.execute("SELECT * FROM departments ORDER BY name").fetchall()
    return render_template('student/new_ticket.html', departments=departments)


@student_bp.route('/tickets/<int:ticket_id>')
@student_required
def view_ticket(ticket_id):
    db = get_db()
    ticket = db.execute(
        "SELECT * FROM tickets WHERE id=? AND student_id=?",
        (ticket_id, session['user_id'])
    ).fetchone()
    if not ticket:
        flash('Ticket not found.', 'danger')
        return redirect(url_for('student.dashboard'))
    ticket = dict(ticket)

    dept = None
    if ticket['department_id']:
        dept = db.execute("SELECT name FROM departments WHERE id=?", (ticket['department_id'],)).fetchone()
    ticket['dept_name'] = dept['name'] if dept else 'Unassigned'

    assignee_name = None
    if ticket['assigned_to_id']:
        row = db.execute(
            "SELECT u.name FROM users u JOIN staff s ON s.user_id=u.id WHERE s.id=?",
            (ticket['assigned_to_id'],)
        ).fetchone()
        assignee_name = row['name'] if row else None
    ticket['assignee_name'] = assignee_name or 'Pending'

    comments = db.execute(
        """SELECT c.*, u.name as author_name, u.role as author_role
           FROM comments c JOIN users u ON u.id=c.author_id
           WHERE c.ticket_id=? AND c.is_internal=0
           ORDER BY c.created_at""",
        (ticket_id,)
    ).fetchall()
    comments = [dict(c) for c in comments]

    return render_template('student/view_ticket.html', ticket=ticket, comments=comments)


@student_bp.route('/tickets/<int:ticket_id>/comment', methods=['POST'])
@student_required
def add_comment(ticket_id):
    db = get_db()
    ticket = db.execute(
        "SELECT id FROM tickets WHERE id=? AND student_id=?",
        (ticket_id, session['user_id'])
    ).fetchone()
    if not ticket:
        flash('Ticket not found.', 'danger')
        return redirect(url_for('student.dashboard'))
    content = request.form.get('content', '').strip()
    if content:
        db.execute(
            "INSERT INTO comments (content, ticket_id, author_id) VALUES (?,?,?)",
            (content, ticket_id, session['user_id'])
        )
        db.commit()
        flash('Reply added.', 'success')
    return redirect(url_for('student.view_ticket', ticket_id=ticket_id))


@student_bp.route('/tickets/<int:ticket_id>/rate', methods=['POST'])
@student_required
def rate_ticket(ticket_id):
    """Student rates resolved ticket (1-5 stars)"""
    db = get_db()
    ticket = db.execute(
        "SELECT * FROM tickets WHERE id=? AND student_id=? AND status IN ('Resolved','Closed')",
        (ticket_id, session['user_id'])
    ).fetchone()
    if not ticket:
        flash('Can only rate resolved tickets.', 'warning')
        return redirect(url_for('student.dashboard'))
    rating = request.form.get('rating', '')
    comment = request.form.get('rating_comment', '').strip()
    try:
        rating = int(rating)
        if rating < 1 or rating > 5:
            raise ValueError
    except (ValueError, TypeError):
        flash('Invalid rating.', 'danger')
        return redirect(url_for('student.view_ticket', ticket_id=ticket_id))
    db.execute(
        "UPDATE tickets SET rating=?, rating_comment=? WHERE id=?",
        (rating, comment, ticket_id)
    )
    db.commit()
    flash('Thank you for your feedback!', 'success')
    return redirect(url_for('student.view_ticket', ticket_id=ticket_id))


@student_bp.route('/chatbot')
@student_required
def chatbot():
    return render_template('student/chatbot.html')


@student_bp.route('/profile')
@student_required
def profile():
    db = get_db()
    user = db.execute("SELECT * FROM users WHERE id=?", (session['user_id'],)).fetchone()
    profile = db.execute(
        "SELECT * FROM student_profiles WHERE user_id=?", (session['user_id'],)
    ).fetchone()
    ticket_stats = db.execute(
        """SELECT
           COUNT(*) as total,
           SUM(CASE WHEN status='Open' THEN 1 ELSE 0 END) as open,
           SUM(CASE WHEN status='In Progress' THEN 1 ELSE 0 END) as in_progress,
           SUM(CASE WHEN status IN ('Resolved','Closed') THEN 1 ELSE 0 END) as resolved,
           AVG(CASE WHEN rating IS NOT NULL THEN rating END) as avg_rating
           FROM tickets WHERE student_id=?""",
        (session['user_id'],)
    ).fetchone()
    return render_template('student/profile.html',
                           user=dict(user),
                           profile=dict(profile) if profile else None,
                           ticket_stats=dict(ticket_stats))
