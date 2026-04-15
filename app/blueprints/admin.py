"""Admin Blueprint - Dashboard, analytics, student registry, ticket management, staff management, announcements"""
from flask import Blueprint, render_template, redirect, url_for, flash, request, session, jsonify
from werkzeug.security import generate_password_hash
from app import get_db
from app.auth_helpers import admin_required
from app.ai_utils import generate_insights

admin_bp = Blueprint('admin', __name__, url_prefix='/admin')


@admin_bp.route('/')
@admin_bp.route('/dashboard')
@admin_required
def dashboard():
    db = get_db()
    total = db.execute("SELECT COUNT(*) FROM tickets").fetchone()[0]
    open_count = db.execute("SELECT COUNT(*) FROM tickets WHERE status='Open'").fetchone()[0]
    in_progress = db.execute("SELECT COUNT(*) FROM tickets WHERE status='In Progress'").fetchone()[0]
    resolved = db.execute("SELECT COUNT(*) FROM tickets WHERE status IN ('Resolved','Closed')").fetchone()[0]
    high_priority = db.execute("SELECT COUNT(*) FROM tickets WHERE priority='High'").fetchone()[0]
    cat_rows = db.execute("SELECT category, COUNT(*) as cnt FROM tickets GROUP BY category").fetchall()
    by_category = {r['category']: r['cnt'] for r in cat_rows}
    status_rows = db.execute("SELECT status, COUNT(*) as cnt FROM tickets GROUP BY status").fetchall()
    by_status = {r['status']: r['cnt'] for r in status_rows}
    priority_rows = db.execute("SELECT priority, COUNT(*) as cnt FROM tickets GROUP BY priority").fetchall()
    by_priority = {r['priority']: r['cnt'] for r in priority_rows}
    recent = db.execute(
        """SELECT t.*, u.name as student_name FROM tickets t
           JOIN users u ON u.id=t.student_id
           ORDER BY t.created_at DESC LIMIT 10"""
    ).fetchall()
    recent_tickets = [dict(r) for r in recent]
    total_students = db.execute("SELECT COUNT(*) FROM users WHERE role='student'").fetchone()[0]
    total_staff = db.execute("SELECT COUNT(*) FROM users WHERE role='staff'").fetchone()[0]
    unread_contacts = db.execute("SELECT COUNT(*) FROM contact_messages WHERE is_read=0").fetchone()[0]
    # Avg resolution time in hours
    avg_row = db.execute(
        """SELECT AVG((julianday(resolved_at)-julianday(created_at))*24)
           FROM tickets WHERE resolved_at IS NOT NULL"""
    ).fetchone()[0]
    avg_resolution_hours = round(avg_row, 1) if avg_row else 0

    # Satisfaction rating avg
    avg_rating = db.execute(
        "SELECT AVG(rating) FROM tickets WHERE rating IS NOT NULL"
    ).fetchone()[0]
    avg_rating = round(avg_rating, 1) if avg_rating else None

    stats = {
        'total': total, 'open_count': open_count, 'in_progress': in_progress,
        'resolved_count': resolved, 'high_priority_count': high_priority,
        'by_category': by_category, 'by_status': by_status,
        'total_students': total_students, 'total_staff': total_staff,
        'unread_contacts': unread_contacts,
        'avg_resolution_hours': avg_resolution_hours,
        'avg_rating': avg_rating,
    }
    ai_insights = generate_insights(stats)
    return render_template('admin/dashboard.html',
                           stats=stats, by_category=by_category,
                           by_status=by_status, by_priority=by_priority,
                           recent_tickets=recent_tickets, ai_insights=ai_insights)


# ── Student Registry ──────────────────────────────────────

@admin_bp.route('/students')
@admin_required
def students():
    db = get_db()
    records = [dict(r) for r in db.execute("SELECT * FROM student_records ORDER BY student_id").fetchall()]
    return render_template('admin/students.html', records=records)


@admin_bp.route('/students/add', methods=['POST'])
@admin_required
def add_student():
    sid = request.form.get('student_id', '').strip().upper()
    name = request.form.get('name', '').strip()
    branch = request.form.get('branch', '').strip()
    room = request.form.get('room_number', '').strip()
    db = get_db()
    if db.execute("SELECT id FROM student_records WHERE student_id=?", (sid,)).fetchone():
        flash('Student ID already exists.', 'warning')
    elif not sid or not name:
        flash('Student ID and name are required.', 'danger')
    else:
        db.execute(
            "INSERT INTO student_records (student_id, name, branch, room_number) VALUES (?,?,?,?)",
            (sid, name, branch, room)
        )
        db.commit()
        flash(f'Student {sid} added to registry.', 'success')
    return redirect(url_for('admin.students'))


@admin_bp.route('/students/delete/<int:record_id>', methods=['POST'])
@admin_required
def delete_student(record_id):
    db = get_db()
    rec = db.execute("SELECT * FROM student_records WHERE id=?", (record_id,)).fetchone()
    if rec and not rec['is_registered']:
        db.execute("DELETE FROM student_records WHERE id=?", (record_id,))
        db.commit()
        flash('Student record deleted.', 'info')
    else:
        flash('Cannot delete a registered student.', 'warning')
    return redirect(url_for('admin.students'))


# ── Staff Management ──────────────────────────────────────

@admin_bp.route('/staff')
@admin_required
def staff():
    db = get_db()
    rows = db.execute(
        """SELECT u.id as user_id, u.name, u.email, u.is_active,
                  s.id as staff_id, s.employee_id, s.department_id,
                  d.name as dept_name, d.category as dept_category
           FROM users u
           JOIN staff s ON s.user_id = u.id
           LEFT JOIN departments d ON d.id = s.department_id
           WHERE u.role = 'staff'
           ORDER BY u.name"""
    ).fetchall()
    staff_list = [dict(r) for r in rows]
    departments = [dict(d) for d in db.execute("SELECT * FROM departments ORDER BY name").fetchall()]
    return render_template('admin/staff.html', staff_list=staff_list, departments=departments)


@admin_bp.route('/staff/add', methods=['POST'])
@admin_required
def add_staff():
    name = request.form.get('name', '').strip()
    email = request.form.get('email', '').strip().lower()
    dept_id = request.form.get('department_id', '').strip()
    employee_id = request.form.get('employee_id', '').strip() or None
    password = request.form.get('password', '')
    db = get_db()
    if not name or not email or not password or not dept_id:
        flash('Name, email, department, and password are required.', 'danger')
        return redirect(url_for('admin.staff'))
    if len(password) < 6:
        flash('Password must be at least 6 characters.', 'danger')
        return redirect(url_for('admin.staff'))
    if db.execute("SELECT id FROM users WHERE email=?", (email,)).fetchone():
        flash('Email address already in use.', 'warning')
        return redirect(url_for('admin.staff'))
    if employee_id and db.execute("SELECT id FROM staff WHERE employee_id=?", (employee_id,)).fetchone():
        flash('Employee ID already exists.', 'warning')
        return redirect(url_for('admin.staff'))
    db.execute(
        "INSERT INTO users (name, email, password_hash, role) VALUES (?,?,?,?)",
        (name, email, generate_password_hash(password), 'staff')
    )
    uid = db.execute("SELECT last_insert_rowid()").fetchone()[0]
    if not employee_id:
        employee_id = f'EMP{uid:03d}'
    db.execute(
        "INSERT INTO staff (user_id, department_id, employee_id) VALUES (?,?,?)",
        (uid, int(dept_id), employee_id)
    )
    db.commit()
    flash(f'Staff member {name} ({employee_id}) added successfully.', 'success')
    return redirect(url_for('admin.staff'))


@admin_bp.route('/staff/assign-department', methods=['POST'])
@admin_required
def assign_department():
    """Fix: dedicated route to reassign a staff member's department"""
    user_id = request.form.get('user_id', '').strip()
    dept_id = request.form.get('department_id', '').strip()
    db = get_db()
    if not user_id or not dept_id:
        flash('User and department are required.', 'danger')
        return redirect(url_for('admin.staff'))
    staff_row = db.execute("SELECT id FROM staff WHERE user_id=?", (int(user_id),)).fetchone()
    if not staff_row:
        flash('Staff member not found.', 'danger')
        return redirect(url_for('admin.staff'))
    db.execute("UPDATE staff SET department_id=? WHERE user_id=?", (int(dept_id), int(user_id)))
    db.commit()
    flash('Department assigned successfully.', 'success')
    return redirect(url_for('admin.staff'))


@admin_bp.route('/staff/reset-password', methods=['POST'])
@admin_required
def reset_staff_password():
    user_id = request.form.get('user_id', '').strip()
    new_password = request.form.get('new_password', '')
    confirm = request.form.get('confirm_password', '')
    if not user_id or not new_password:
        flash('Missing required fields.', 'danger')
        return redirect(url_for('admin.staff'))
    if new_password != confirm:
        flash('Passwords do not match.', 'danger')
        return redirect(url_for('admin.staff'))
    if len(new_password) < 6:
        flash('Password must be at least 6 characters.', 'danger')
        return redirect(url_for('admin.staff'))
    db = get_db()
    user = db.execute("SELECT id, name FROM users WHERE id=? AND role='staff'", (user_id,)).fetchone()
    if not user:
        flash('Staff member not found.', 'danger')
        return redirect(url_for('admin.staff'))
    db.execute(
        "UPDATE users SET password_hash=? WHERE id=?",
        (generate_password_hash(new_password), int(user_id))
    )
    db.commit()
    flash(f"Password updated for {user['name']}.", 'success')
    return redirect(url_for('admin.staff'))


@admin_bp.route('/staff/toggle/<int:user_id>', methods=['POST'])
@admin_required
def toggle_staff(user_id):
    db = get_db()
    user = db.execute("SELECT id, name, is_active FROM users WHERE id=? AND role='staff'", (user_id,)).fetchone()
    if not user:
        flash('Staff member not found.', 'danger')
        return redirect(url_for('admin.staff'))
    new_status = 0 if user['is_active'] else 1
    db.execute("UPDATE users SET is_active=? WHERE id=?", (new_status, user_id))
    db.commit()
    action = 'activated' if new_status else 'deactivated'
    flash(f"{user['name']} has been {action}.", 'success')
    return redirect(url_for('admin.staff'))


@admin_bp.route('/staff/delete/<int:user_id>', methods=['POST'])
@admin_required
def delete_staff(user_id):
    db = get_db()
    user = db.execute("SELECT id, name FROM users WHERE id=? AND role='staff'", (user_id,)).fetchone()
    if not user:
        flash('Staff member not found.', 'danger')
        return redirect(url_for('admin.staff'))
    assigned = db.execute(
        "SELECT COUNT(*) FROM tickets t JOIN staff s ON s.id=t.assigned_to_id WHERE s.user_id=?",
        (user_id,)
    ).fetchone()[0]
    if assigned > 0:
        flash(f'Cannot delete {user["name"]} — they have {assigned} assigned ticket(s). Reassign first.', 'warning')
        return redirect(url_for('admin.staff'))
    db.execute("DELETE FROM staff WHERE user_id=?", (user_id,))
    db.execute("DELETE FROM users WHERE id=?", (user_id,))
    db.commit()
    flash(f"Staff member {user['name']} deleted.", 'info')
    return redirect(url_for('admin.staff'))


# ── All Tickets ───────────────────────────────────────────

@admin_bp.route('/tickets')
@admin_required
def tickets():
    db = get_db()
    status_f = request.args.get('status', '')
    category_f = request.args.get('category', '')
    priority_f = request.args.get('priority', '')
    search = request.args.get('search', '')
    query = """SELECT t.*, u.name as student_name,
                      su.name as assignee_name
               FROM tickets t
               JOIN users u ON u.id=t.student_id
               LEFT JOIN staff s ON s.id=t.assigned_to_id
               LEFT JOIN users su ON su.id=s.user_id
               WHERE 1=1"""
    params = []
    if status_f:
        query += " AND t.status=?"; params.append(status_f)
    if category_f:
        query += " AND t.category=?"; params.append(category_f)
    if priority_f:
        query += " AND t.priority=?"; params.append(priority_f)
    if search:
        query += " AND (t.title LIKE ? OR t.ticket_number LIKE ?)"
        params += [f'%{search}%', f'%{search}%']
    query += " ORDER BY t.created_at DESC"
    rows = db.execute(query, params).fetchall()
    ticket_list = [dict(r) for r in rows]
    categories = [r[0] for r in db.execute("SELECT DISTINCT category FROM tickets").fetchall()]
    return render_template('admin/tickets.html', tickets=ticket_list,
                           categories=categories,
                           filters={'status': status_f, 'category': category_f,
                                    'priority': priority_f, 'search': search})


@admin_bp.route('/tickets/<int:ticket_id>')
@admin_required
def view_ticket(ticket_id):
    db = get_db()
    row = db.execute(
        """SELECT t.*, u.name as student_name, d.name as dept_name,
                  su.name as assignee_name
           FROM tickets t
           JOIN users u ON u.id=t.student_id
           LEFT JOIN departments d ON d.id=t.department_id
           LEFT JOIN staff s ON s.id=t.assigned_to_id
           LEFT JOIN users su ON su.id=s.user_id
           WHERE t.id=?""",
        (ticket_id,)
    ).fetchone()
    if not row:
        flash('Ticket not found.', 'danger')
        return redirect(url_for('admin.tickets'))
    ticket = dict(row)
    comments = [dict(c) for c in db.execute(
        """SELECT c.*, u.name as author_name, u.role as author_role
           FROM comments c JOIN users u ON u.id=c.author_id
           WHERE c.ticket_id=? ORDER BY c.created_at""",
        (ticket_id,)
    ).fetchall()]
    # Fix: load staff WITH their department so admin can pick right person
    all_staff = [dict(s) for s in db.execute(
        """SELECT s.id as staff_id, u.name, u.email, d.name as dept_name, d.category as dept_category
           FROM staff s JOIN users u ON u.id=s.user_id
           LEFT JOIN departments d ON d.id=s.department_id
           WHERE u.is_active=1
           ORDER BY d.name, u.name"""
    ).fetchall()]
    departments = [dict(d) for d in db.execute("SELECT * FROM departments ORDER BY name").fetchall()]
    return render_template('admin/view_ticket.html',
                           ticket=ticket, comments=comments,
                           all_staff=all_staff, departments=departments)


@admin_bp.route('/tickets/<int:ticket_id>/assign', methods=['POST'])
@admin_required
def assign_ticket(ticket_id):
    db = get_db()
    staff_id = request.form.get('staff_id', '').strip()
    dept_id = request.form.get('department_id', '').strip()
    if staff_id:
        db.execute("UPDATE tickets SET assigned_to_id=?, updated_at=CURRENT_TIMESTAMP WHERE id=?",
                   (int(staff_id), ticket_id))
    if dept_id:
        db.execute("UPDATE tickets SET department_id=?, updated_at=CURRENT_TIMESTAMP WHERE id=?",
                   (int(dept_id), ticket_id))
    db.commit()
    flash('Ticket assignment updated successfully.', 'success')
    return redirect(url_for('admin.view_ticket', ticket_id=ticket_id))


@admin_bp.route('/tickets/<int:ticket_id>/comment', methods=['POST'])
@admin_required
def add_comment(ticket_id):
    db = get_db()
    content = request.form.get('content', '').strip()
    is_internal = 1 if request.form.get('internal') == 'on' else 0
    if content:
        db.execute(
            "INSERT INTO comments (content, ticket_id, author_id, is_internal) VALUES (?,?,?,?)",
            (content, ticket_id, session['user_id'], is_internal)
        )
        db.commit()
        flash('Comment added.', 'success')
    return redirect(url_for('admin.view_ticket', ticket_id=ticket_id))


# ── Announcements ─────────────────────────────────────────

@admin_bp.route('/announcements')
@admin_required
def announcements():
    db = get_db()
    rows = db.execute(
        """SELECT a.*, u.name as author_name
           FROM announcements a JOIN users u ON u.id=a.author_id
           ORDER BY a.created_at DESC"""
    ).fetchall()
    return render_template('admin/announcements.html', announcements=[dict(r) for r in rows])


@admin_bp.route('/announcements/add', methods=['POST'])
@admin_required
def add_announcement():
    title = request.form.get('title', '').strip()
    content = request.form.get('content', '').strip()
    if not title or not content:
        flash('Title and content are required.', 'danger')
        return redirect(url_for('admin.announcements'))
    db = get_db()
    db.execute(
        "INSERT INTO announcements (title, content, author_id) VALUES (?,?,?)",
        (title, content, session['user_id'])
    )
    db.commit()
    flash('Announcement published.', 'success')
    return redirect(url_for('admin.announcements'))


@admin_bp.route('/announcements/toggle/<int:ann_id>', methods=['POST'])
@admin_required
def toggle_announcement(ann_id):
    db = get_db()
    ann = db.execute("SELECT is_active FROM announcements WHERE id=?", (ann_id,)).fetchone()
    if ann:
        db.execute("UPDATE announcements SET is_active=? WHERE id=?", (0 if ann['is_active'] else 1, ann_id))
        db.commit()
        flash('Announcement updated.', 'success')
    return redirect(url_for('admin.announcements'))


@admin_bp.route('/announcements/delete/<int:ann_id>', methods=['POST'])
@admin_required
def delete_announcement(ann_id):
    db = get_db()
    db.execute("DELETE FROM announcements WHERE id=?", (ann_id,))
    db.commit()
    flash('Announcement deleted.', 'info')
    return redirect(url_for('admin.announcements'))


# ── Contact Messages ──────────────────────────────────────

@admin_bp.route('/contacts')
@admin_required
def contact_messages():
    db = get_db()
    msgs = db.execute(
        "SELECT * FROM contact_messages ORDER BY created_at DESC"
    ).fetchall()
    db.execute("UPDATE contact_messages SET is_read=1 WHERE is_read=0")
    db.commit()
    return render_template('admin/contacts.html', messages=[dict(m) for m in msgs])


@admin_bp.route('/contacts/delete/<int:msg_id>', methods=['POST'])
@admin_required
def delete_contact(msg_id):
    db = get_db()
    db.execute("DELETE FROM contact_messages WHERE id=?", (msg_id,))
    db.commit()
    flash('Message deleted.', 'info')
    return redirect(url_for('admin.contact_messages'))


# ── Chart Data API ────────────────────────────────────────

@admin_bp.route('/api/chart-data')
@admin_required
def chart_data():
    db = get_db()
    cats = {r[0]: r[1] for r in db.execute("SELECT category, COUNT(*) FROM tickets GROUP BY category").fetchall()}
    statuses = {r[0]: r[1] for r in db.execute("SELECT status, COUNT(*) FROM tickets GROUP BY status").fetchall()}
    priorities = {r[0]: r[1] for r in db.execute("SELECT priority, COUNT(*) FROM tickets GROUP BY priority").fetchall()}
    # Weekly trend (last 7 days)
    weekly = db.execute(
        """SELECT date(created_at) as day, COUNT(*) as cnt
           FROM tickets
           WHERE created_at >= date('now','-6 days')
           GROUP BY date(created_at)
           ORDER BY day"""
    ).fetchall()
    weekly_data = [{'day': r['day'], 'count': r['cnt']} for r in weekly]
    return jsonify({'categories': cats, 'statuses': statuses, 'priorities': priorities, 'weekly': weekly_data})
