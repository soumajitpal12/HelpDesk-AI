"""Staff Blueprint - View assigned tickets, update status, comments, ticket pool"""
from flask import Blueprint, render_template, redirect, url_for, flash, request, session
from app import get_db
from app.auth_helpers import staff_required

staff_bp = Blueprint('staff', __name__, url_prefix='/staff')


@staff_bp.route('/')
@staff_bp.route('/dashboard')
@staff_required
def dashboard():
    db = get_db()
    staff = db.execute(
        """SELECT s.id, s.department_id, d.name as dept_name, d.category as dept_category
           FROM staff s LEFT JOIN departments d ON d.id=s.department_id
           WHERE s.user_id=?""",
        (session['user_id'],)
    ).fetchone()

    tickets = []
    unassigned = []
    if staff:
        rows = db.execute(
            """SELECT t.*, u.name as student_name
               FROM tickets t JOIN users u ON u.id=t.student_id
               WHERE t.assigned_to_id=?
               ORDER BY
                 CASE t.priority WHEN 'High' THEN 0 WHEN 'Normal' THEN 1 ELSE 2 END,
                 t.created_at DESC""",
            (staff['id'],)
        ).fetchall()
        tickets = [dict(r) for r in rows]

        # Unassigned tickets in same department
        unassigned_rows = db.execute(
            """SELECT t.*, u.name as student_name
               FROM tickets t JOIN users u ON u.id=t.student_id
               WHERE t.assigned_to_id IS NULL AND t.department_id=? AND t.status='Open'
               ORDER BY t.created_at ASC""",
            (staff['department_id'],)
        ).fetchall()
        unassigned = [dict(r) for r in unassigned_rows]

    stats = {
        'total': len(tickets),
        'open': sum(1 for t in tickets if t['status'] == 'Open'),
        'in_progress': sum(1 for t in tickets if t['status'] == 'In Progress'),
        'resolved': sum(1 for t in tickets if t['status'] in ('Resolved', 'Closed')),
        'high_priority': sum(1 for t in tickets if t['priority'] == 'High'),
    }
    return render_template('staff/dashboard.html', tickets=tickets, stats=stats,
                           staff=dict(staff) if staff else None,
                           unassigned=unassigned)


@staff_bp.route('/tickets/claim/<int:ticket_id>', methods=['POST'])
@staff_required
def claim_ticket(ticket_id):
    """Staff claims an unassigned ticket from their department pool"""
    db = get_db()
    staff = db.execute("SELECT id FROM staff WHERE user_id=?", (session['user_id'],)).fetchone()
    if not staff:
        flash('Staff record not found.', 'danger')
        return redirect(url_for('staff.dashboard'))
    ticket = db.execute(
        "SELECT id, assigned_to_id FROM tickets WHERE id=?", (ticket_id,)
    ).fetchone()
    if not ticket:
        flash('Ticket not found.', 'danger')
        return redirect(url_for('staff.dashboard'))
    if ticket['assigned_to_id']:
        flash('This ticket is already assigned.', 'warning')
        return redirect(url_for('staff.dashboard'))
    db.execute(
        "UPDATE tickets SET assigned_to_id=?, status='In Progress', updated_at=CURRENT_TIMESTAMP WHERE id=?",
        (staff['id'], ticket_id)
    )
    db.commit()
    flash('Ticket claimed successfully!', 'success')
    return redirect(url_for('staff.view_ticket', ticket_id=ticket_id))


@staff_bp.route('/tickets/<int:ticket_id>')
@staff_required
def view_ticket(ticket_id):
    db = get_db()
    ticket = db.execute(
        """SELECT t.*, u.name as student_name, d.name as dept_name
           FROM tickets t
           JOIN users u ON u.id=t.student_id
           LEFT JOIN departments d ON d.id=t.department_id
           WHERE t.id=?""",
        (ticket_id,)
    ).fetchone()
    if not ticket:
        flash('Ticket not found.', 'danger')
        return redirect(url_for('staff.dashboard'))
    ticket = dict(ticket)

    comments = db.execute(
        """SELECT c.*, u.name as author_name, u.role as author_role
           FROM comments c JOIN users u ON u.id=c.author_id
           WHERE c.ticket_id=? ORDER BY c.created_at""",
        (ticket_id,)
    ).fetchall()
    comments = [dict(c) for c in comments]

    return render_template('staff/view_ticket.html', ticket=ticket, comments=comments)


@staff_bp.route('/tickets/<int:ticket_id>/update', methods=['POST'])
@staff_required
def update_ticket(ticket_id):
    db = get_db()
    new_status = request.form.get('status', '')
    note = request.form.get('note', '').strip()
    is_internal = 1 if request.form.get('internal') == 'on' else 0

    valid = ['Open', 'In Progress', 'Resolved', 'Closed']
    if new_status in valid:
        if new_status in ('Resolved', 'Closed'):
            db.execute(
                "UPDATE tickets SET status=?, resolved_at=CURRENT_TIMESTAMP, updated_at=CURRENT_TIMESTAMP WHERE id=?",
                (new_status, ticket_id)
            )
        else:
            db.execute(
                "UPDATE tickets SET status=?, updated_at=CURRENT_TIMESTAMP WHERE id=?",
                (new_status, ticket_id)
            )

    if note:
        db.execute(
            "INSERT INTO comments (content, ticket_id, author_id, is_internal) VALUES (?,?,?,?)",
            (note, ticket_id, session['user_id'], is_internal)
        )
    db.commit()
    flash('Ticket updated successfully.', 'success')
    return redirect(url_for('staff.view_ticket', ticket_id=ticket_id))
