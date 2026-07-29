"""
Main Flask Application for QR Code Based Garment Bundle Operation Tracking System
Real-Time Production Monitoring, Operations Workflow Engine, Excel Exports & Analytics.
"""
import os
import json
from datetime import datetime, timedelta
from flask import (
    Flask, render_template, request, redirect, url_for, 
    flash, session, jsonify, send_from_directory, send_file
)
import qrcode
from PIL import Image
import pandas as pd
import openpyxl
from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
from werkzeug.security import generate_password_hash

from config import Config
from database import db
from models import User, Department, Bundle, Operation, DailyReport

app = Flask(__name__)
app.config.from_object(Config)

# Serve QR Code static files from configured folder
@app.route('/static/qr_codes/<path:filename>')
def serve_qr_codes(filename):
    """Serve QR code images from storage directory."""
    return send_from_directory(Config.QR_CODE_DIR, filename)

# Initialize Database with automatic SQLite fallback if MySQL is unreachable
def init_db():
    """Initialize database tables and seed default users & department workflow."""
    with app.app_context():
        db.init_app(app)
        db.create_all()

        # Seed default departments if missing
        if Department.query.count() == 0:
            departments = [
                Department(name='Cutting', sequence_order=1, target_time_minutes=45),
                Department(name='Sewing', sequence_order=2, target_time_minutes=90),
                Department(name='Checking', sequence_order=3, target_time_minutes=30),
                Department(name='Finishing', sequence_order=4, target_time_minutes=40),
                Department(name='Packing', sequence_order=5, target_time_minutes=25)
            ]
            db.session.add_all(departments)
            db.session.commit()

        # Seed default admin and department supervisors if no users exist
        if User.query.count() == 0:
            users = [
                User(username='admin', department='Admin', role='Admin'),
                User(username='cutting_sup', department='Cutting', role='Supervisor'),
                User(username='sewing_sup', department='Sewing', role='Supervisor'),
                User(username='checking_sup', department='Checking', role='Supervisor'),
                User(username='finishing_sup', department='Finishing', role='Supervisor'),
                User(username='packing_sup', department='Packing', role='Supervisor')
            ]
            for u in users:
                u.set_password('admin123')
                db.session.add(u)
            db.session.commit()

# Initialize DB before handling requests
init_db()

# ---------------------------------------------------------
# Authentication & Authorization Helpers
# ---------------------------------------------------------
def is_logged_in():
    return 'user_id' in session

def get_current_user():
    if is_logged_in():
        return User.query.get(session['user_id'])
    return None

def login_required(f):
    """Decorator to enforce session authentication."""
    def wrapper(*args, **kwargs):
        if not is_logged_in():
            flash('Please log in to access this system page.', 'warning')
            return redirect(url_for('login'))
        return f(*args, **kwargs)
    wrapper.__name__ = f.__name__
    return wrapper

def admin_required(f):
    """Decorator to enforce Admin role access."""
    def wrapper(*args, **kwargs):
        user = get_current_user()
        if not user or user.role != 'Admin':
            flash('Access Denied. Administrator privileges required.', 'danger')
            return redirect(url_for('dashboard'))
        return f(*args, **kwargs)
    wrapper.__name__ = f.__name__
    return wrapper

# Inject logged-in user context into all templates
@app.context_processor
def inject_user():
    return dict(current_user=get_current_user())

# ---------------------------------------------------------
# Auth Routes (Login, Logout)
# ---------------------------------------------------------
@app.route('/login', methods=['GET', 'POST'])
def login():
    """User Login for Admin and Department Supervisors."""
    if is_logged_in():
        return redirect(url_for('dashboard'))

    if request.method == 'POST':
        username = request.form.get('username', '').strip()
        password = request.form.get('password', '').strip()

        user = User.query.filter_by(username=username).first()
        if user and user.check_password(password):
            session['user_id'] = user.id
            session['username'] = user.username
            session['department'] = user.department
            session['role'] = user.role
            flash(f'Welcome back, {user.username}! ({user.department} Department)', 'success')
            return redirect(url_for('dashboard'))
        else:
            flash('Invalid username or password. Please try again.', 'danger')

    return render_template('login.html')

@app.route('/logout')
def logout():
    """Log out current user and clear session."""
    session.clear()
    flash('You have been logged out successfully.', 'info')
    return redirect(url_for('login'))

# ---------------------------------------------------------
# Dashboard & Production Analytics Routes
# ---------------------------------------------------------
@app.route('/')
@app.route('/dashboard')
@login_required
def dashboard():
    """Main Real-Time Production Dashboard view."""
    return render_template('dashboard.html')

@app.route('/api/dashboard-data')
@login_required
def api_dashboard_data():
    """API endpoint providing metrics and chart data for real-time dashboard updates."""
    total_bundles = Bundle.query.count()
    running_bundles = Bundle.query.filter_by(current_status='Running').count()
    completed_bundles = Bundle.query.filter_by(current_status='Completed').count()
    pending_bundles = Bundle.query.filter_by(current_status='Pending').count()

    today_start = datetime.now().replace(hour=0, minute=0, second=0, microsecond=0)
    today_completed_ops = Operation.query.filter(
        Operation.end_time >= today_start,
        Operation.status == 'Completed'
    ).all()

    today_pieces = sum(op.bundle.quantity for op in today_completed_ops if op.bundle)

    # Department-wise breakdown
    departments = ['Cutting', 'Sewing', 'Checking', 'Finishing', 'Packing']
    dept_counts = {}
    for d in departments:
        dept_counts[d] = Bundle.query.filter_by(current_department=d).count()

    # Recent activity logs (latest 10 operations)
    recent_ops = Operation.query.order_by(Operation.start_time.desc()).limit(10).all()
    recent_list = []
    for op in recent_ops:
        recent_list.append({
            'bundle_id': op.bundle_id,
            'department': op.department,
            'supervisor': op.supervisor,
            'status': op.status,
            'time': op.end_time.strftime('%H:%M:%S') if op.end_time else op.start_time.strftime('%H:%M:%S'),
            'duration': f"{op.duration:.1f} m" if op.duration else 'In Progress',
            'is_delayed': op.is_delayed
        })

    return jsonify({
        'total_bundles': total_bundles,
        'running_bundles': running_bundles,
        'completed_bundles': completed_bundles,
        'pending_bundles': pending_bundles,
        'today_pieces': today_pieces,
        'dept_counts': dept_counts,
        'recent_activities': recent_list
    })

# ---------------------------------------------------------
# Bundle Creation Module (Cutting Department)
# ---------------------------------------------------------
@app.route('/bundle/create', methods=['GET', 'POST'])
@login_required
def create_bundle():
    """Bundle creation form for Cutting Department & QR Code Generator."""
    user = get_current_user()
    # Ensure only Cutting supervisor or Admin can create bundles
    if user.department != 'Cutting' and user.role != 'Admin':
        flash('Only Cutting Department supervisors can create new garment bundles.', 'danger')
        return redirect(url_for('dashboard'))

    if request.method == 'POST':
        bundle_id = request.form.get('bundle_id', '').strip()
        style_no = request.form.get('style_no', '').strip()
        po_no = request.form.get('po_no', '').strip()
        buyer = request.form.get('buyer', '').strip()
        color = request.form.get('color', '').strip()
        size = request.form.get('size', '').strip()
        quantity = int(request.form.get('quantity', 0))
        fabric = request.form.get('fabric', '').strip()
        remarks = request.form.get('remarks', '').strip()

        # Generate auto Bundle ID if empty
        if not bundle_id:
            bundle_id = f"BND-{datetime.now().strftime('%Y%m%d%H%M%S')}"

        existing = Bundle.query.get(bundle_id)
        if existing:
            flash(f'Bundle ID {bundle_id} already exists! Use a unique ID.', 'danger')
            return redirect(url_for('create_bundle'))

        # QR Code payload text
        qr_payload = {
            'bundle_id': bundle_id,
            'style_no': style_no,
            'po_no': po_no,
            'color': color,
            'size': size,
            'quantity': quantity
        }
        qr_data_string = json.dumps(qr_payload)

        # Generate QR Code image file
        qr_filename = f"{bundle_id}.png"
        qr_filepath = os.path.join(Config.QR_CODE_DIR, qr_filename)
        
        qr = qrcode.QRCode(
            version=1,
            error_correction=qrcode.constants.ERROR_CORRECT_H,
            box_size=8,
            border=2
        )
        qr.add_data(qr_data_string)
        qr.make(fit=True)
        img = qr.make_image(fill_color="black", back_color="white")
        img.save(qr_filepath)

        rel_qr_path = f"/static/qr_codes/{qr_filename}"

        # Save Bundle record
        new_bundle = Bundle(
            bundle_id=bundle_id,
            style_no=style_no,
            po_no=po_no,
            buyer=buyer,
            color=color,
            size=size,
            quantity=quantity,
            fabric=fabric,
            supervisor_name=user.username,
            remarks=remarks,
            current_department='Cutting',
            current_status='Pending',
            qr_path=rel_qr_path
        )
        db.session.add(new_bundle)
        db.session.commit()

        flash(f'Bundle {bundle_id} created successfully with generated QR code!', 'success')
        return redirect(url_for('view_bundle', bundle_id=bundle_id))

    # Auto generate preliminary ID for display
    suggested_id = f"BND-{datetime.now().strftime('%Y%m%d')}-{Bundle.query.count() + 101}"
    return render_template('create_bundle.html', suggested_id=suggested_id)

# ---------------------------------------------------------
# Bundle History & Search
# ---------------------------------------------------------
@app.route('/bundle/history')
@login_required
def bundle_history():
    """Bundle directory search and history tracking page."""
    search_query = request.args.get('search', '').strip()
    status_filter = request.args.get('status', '').strip()
    dept_filter = request.args.get('dept', '').strip()

    query = Bundle.query

    if search_query:
        query = query.filter(
            (Bundle.bundle_id.ilike(f'%{search_query}%')) |
            (Bundle.style_no.ilike(f'%{search_query}%')) |
            (Bundle.po_no.ilike(f'%{search_query}%')) |
            (Bundle.buyer.ilike(f'%{search_query}%')) |
            (Bundle.color.ilike(f'%{search_query}%'))
        )
    if status_filter:
        query = query.filter_by(current_status=status_filter)
    if dept_filter:
        query = query.filter_by(current_department=dept_filter)

    bundles = query.order_by(Bundle.created_date.desc()).all()
    return render_template('bundle_history.html', bundles=bundles, search_query=search_query)

@app.route('/bundle/view/<bundle_id>')
@login_required
def view_bundle(bundle_id):
    """View detailed timeline and operations history for a specific bundle."""
    bundle = Bundle.query.get_or_404(bundle_id)
    operations = Operation.query.filter_by(bundle_id=bundle_id).order_by(Operation.id.asc()).all()
    flow = Config.DEPARTMENTS_FLOW
    return render_template('bundle_detail.html', bundle=bundle, operations=operations, flow=flow)

@app.route('/bundle/reprint/<bundle_id>')
@login_required
def reprint_qr(bundle_id):
    """Print preview template for Bundle QR Code label."""
    bundle = Bundle.query.get_or_404(bundle_id)
    return render_template('reprint_qr.html', bundle=bundle)

# ---------------------------------------------------------
# QR Scan & Operation Tracking Module
# ---------------------------------------------------------
@app.route('/scan')
@login_required
def scan_page():
    """QR Scan page for department supervisors."""
    return render_template('scan_bundle.html')

@app.route('/api/bundle/scan', methods=['POST'])
@login_required
def api_scan_bundle():
    """
    Process scanned QR raw data from webcam or USB barcode reader.
    Returns bundle info, active operations, and allowed workflow actions.
    """
    data = request.get_json() or {}
    raw_qr = data.get('qr_data', '').strip()

    if not raw_qr:
        return jsonify({'success': False, 'message': 'No QR code payload received.'}), 400

    # Try parsing JSON QR code structure or direct Bundle ID
    bundle_id = None
    try:
        qr_obj = json.loads(raw_qr)
        bundle_id = qr_obj.get('bundle_id')
    except Exception:
        bundle_id = raw_qr

    bundle = Bundle.query.get(bundle_id)
    if not bundle:
        return jsonify({'success': False, 'message': f'Bundle ID "{bundle_id}" not found in system database.'}), 404

    operations = Operation.query.filter_by(bundle_id=bundle.bundle_id).order_by(Operation.id.asc()).all()
    ops_data = [op.to_dict() for op in operations]

    # Department workflow check
    user = get_current_user()
    dept_flow = Config.DEPARTMENTS_FLOW

    # Determine validation status for current user's department
    can_start = False
    can_complete = False
    workflow_message = ""

    user_dept = user.department
    if user.role == 'Admin':
        user_dept = bundle.current_department

    if user_dept in dept_flow:
        current_dept_idx = dept_flow.index(user_dept) if user_dept in dept_flow else -1
        bundle_dept_idx = dept_flow.index(bundle.current_department) if bundle.current_department in dept_flow else 99

        # Find active operation in this department
        active_op = Operation.query.filter_by(
            bundle_id=bundle.bundle_id,
            department=user_dept,
            status='Running'
        ).first()

        if active_op:
            can_complete = True
            workflow_message = f"Operation currently RUNNING in {user_dept}. Click COMPLETE to finish."
        else:
            # Check sequential rule: Previous department must be completed
            if current_dept_idx == 0: # Cutting
                if bundle.current_department == 'Cutting' and bundle.current_status in ['Pending', 'Completed']:
                    can_start = True
                    workflow_message = "Ready to START Cutting operation."
            else:
                prev_dept = dept_flow[current_dept_idx - 1]
                prev_op = Operation.query.filter_by(
                    bundle_id=bundle.bundle_id,
                    department=prev_dept,
                    status='Completed'
                ).first()

                if prev_op and (bundle.current_department == user_dept or bundle.current_department == prev_dept):
                    can_start = True
                    workflow_message = f"Previous department ({prev_dept}) completed. Ready to START {user_dept}."
                else:
                    workflow_message = f"Invalid Process! Previous department ({prev_dept}) is NOT completed yet."

    return jsonify({
        'success': True,
        'bundle': bundle.to_dict(),
        'operations': ops_data,
        'can_start': can_start,
        'can_complete': can_complete,
        'workflow_message': workflow_message,
        'user_department': user.department
    })

@app.route('/api/operation/start', methods=['POST'])
@login_required
def api_start_operation():
    """
    START button trigger: Save Department Name, Start Time, Supervisor Name, Status = Running.
    Strictly validates sequential production flow rule.
    """
    data = request.get_json() or {}
    bundle_id = data.get('bundle_id')
    user = get_current_user()
    dept = data.get('department') or user.department

    bundle = Bundle.query.get(bundle_id)
    if not bundle:
        return jsonify({'success': False, 'message': 'Bundle not found.'}), 404

    flow = Config.DEPARTMENTS_FLOW
    if dept not in flow:
        return jsonify({'success': False, 'message': f'Invalid department "{dept}".'}), 400

    dept_idx = flow.index(dept)

    # Validate Sequential Workflow Rule (Each dept can proceed only after previous dept completed)
    if dept_idx > 0:
        prev_dept = flow[dept_idx - 1]
        prev_completed = Operation.query.filter_by(
            bundle_id=bundle_id,
            department=prev_dept,
            status='Completed'
        ).first()

        if not prev_completed:
            return jsonify({
                'success': False,
                'error_type': 'INVALID_PROCESS',
                'message': f'Invalid Process: Department "{prev_dept}" must be completed before starting "{dept}".'
            }), 400

    # Prevent duplicate active operations in same department
    existing_active = Operation.query.filter_by(bundle_id=bundle_id, department=dept, status='Running').first()
    if existing_active:
        return jsonify({'success': False, 'message': f'Operation already running in {dept} department.'}), 400

    # Create new running operation record
    new_op = Operation(
        bundle_id=bundle_id,
        department=dept,
        start_time=datetime.now(),
        supervisor=user.username,
        status='Running'
    )
    bundle.current_department = dept
    bundle.current_status = 'Running'

    db.session.add(new_op)
    db.session.commit()

    return jsonify({
        'success': True,
        'message': f'{dept} operation started successfully.',
        'operation': new_op.to_dict(),
        'bundle_status': bundle.current_status
    })

@app.route('/api/operation/complete', methods=['POST'])
@login_required
def api_complete_operation():
    """
    COMPLETE button trigger: Save End Time, Status = Completed, calculate Duration automatically.
    Checks target operation duration threshold; triggers 'Production Delay' if target exceeded.
    Moves bundle to next department or marks bundle Completed if final stage (Packing).
    """
    data = request.get_json() or {}
    bundle_id = data.get('bundle_id')
    user = get_current_user()
    dept = data.get('department') or user.department

    bundle = Bundle.query.get(bundle_id)
    if not bundle:
        return jsonify({'success': False, 'message': 'Bundle not found.'}), 404

    active_op = Operation.query.filter_by(
        bundle_id=bundle_id,
        department=dept,
        status='Running'
    ).first()

    if not active_op:
        return jsonify({'success': False, 'message': f'No active running operation found in {dept} for bundle {bundle_id}.'}), 400

    active_op.end_time = datetime.now()
    duration_mins = active_op.calculate_duration()
    active_op.status = 'Completed'

    # Check target time breach for delay alert
    dept_obj = Department.query.filter_by(name=dept).first()
    target_time = dept_obj.target_time_minutes if dept_obj else Config.TARGET_OPERATION_TIME_MINUTES
    
    is_delayed = duration_mins > target_time
    active_op.is_delayed = is_delayed

    # Advance bundle department stage
    flow = Config.DEPARTMENTS_FLOW
    curr_idx = flow.index(dept)
    if curr_idx < len(flow) - 1:
        bundle.current_department = flow[curr_idx + 1]
        bundle.current_status = 'Pending'
    else:
        bundle.current_department = 'Packing'
        bundle.current_status = 'Completed'

    db.session.commit()

    delay_alert = None
    if is_delayed:
        delay_alert = f"Production Delay Warning: Operation took {duration_mins:.1f} mins (Target: {target_time} mins)."

    return jsonify({
        'success': True,
        'message': f'{dept} operation marked as COMPLETED.',
        'duration': duration_mins,
        'is_delayed': is_delayed,
        'delay_alert': delay_alert,
        'next_department': bundle.current_department,
        'bundle_status': bundle.current_status
    })

# ---------------------------------------------------------
# Reports & Excel Export Module
# ---------------------------------------------------------
@app.route('/reports')
@login_required
def reports_page():
    """Production reports dashboard with filters."""
    period = request.args.get('period', 'daily')
    dept_filter = request.args.get('department', 'All')

    query = Operation.query.filter_by(status='Completed')

    now = datetime.now()
    if period == 'daily':
        start_date = now.replace(hour=0, minute=0, second=0)
    elif period == 'weekly':
        start_date = now - timedelta(days=7)
    elif period == 'monthly':
        start_date = now - timedelta(days=30)
    else:
        start_date = now - timedelta(days=365)

    query = query.filter(Operation.end_time >= start_date)

    if dept_filter != 'All':
        query = query.filter_by(department=dept_filter)

    completed_ops = query.order_by(Operation.end_time.desc()).all()

    # Calculate summaries
    total_bundles = len(set(op.bundle_id for op in completed_ops))
    total_pieces = sum(op.bundle.quantity for op in completed_ops if op.bundle)
    avg_duration = (sum(op.duration for op in completed_ops) / len(completed_ops)) if completed_ops else 0.0
    total_delays = sum(1 for op in completed_ops if op.is_delayed)

    return render_template(
        'reports.html',
        operations=completed_ops,
        period=period,
        selected_dept=dept_filter,
        total_bundles=total_bundles,
        total_pieces=total_pieces,
        avg_duration=round(avg_duration, 1),
        total_delays=total_delays
    )

@app.route('/export/excel')
@login_required
def export_excel():
    """One-click Excel export generator containing full garment tracking & operations log."""
    operations = Operation.query.order_by(Operation.start_time.desc()).all()

    excel_data = []
    for op in operations:
        bundle = op.bundle
        excel_data.append({
            'Bundle ID': op.bundle_id,
            'Style Number': bundle.style_no if bundle else 'N/A',
            'PO Number': bundle.po_no if bundle else 'N/A',
            'Buyer': bundle.buyer if bundle else 'N/A',
            'Color': bundle.color if bundle else 'N/A',
            'Size': bundle.size if bundle else 'N/A',
            'Quantity': bundle.quantity if bundle else 0,
            'Department': op.department,
            'Supervisor': op.supervisor,
            'Start Time': op.start_time.strftime('%Y-%m-%d %H:%M:%S') if op.start_time else '',
            'End Time': op.end_time.strftime('%Y-%m-%d %H:%M:%S') if op.end_time else 'In Progress',
            'Duration (Mins)': round(op.duration, 2) if op.duration else 0.0,
            'Status': op.status,
            'Production Delay': 'YES' if op.is_delayed else 'NO',
            'Date': op.start_time.strftime('%Y-%m-%d') if op.start_time else ''
        })

    df = pd.DataFrame(excel_data)

    filename = f"Garment_Tracking_Report_{datetime.now().strftime('%Y%m%d_%H%M%S')}.xlsx"
    filepath = os.path.join(Config.EXPORTS_DIR, filename)

    # Format Excel file professionally using OpenPyXL
    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = "Operations Report"

    # Define Theme Styles
    header_fill = PatternFill(start_color="1F2937", end_color="1F2937", fill_type="solid")
    header_font = Font(name="Calibri", size=11, bold=True, color="FFFFFF")
    cell_font = Font(name="Calibri", size=10)
    thin_border = Border(
        left=Side(style='thin', color='D1D5DB'),
        right=Side(style='thin', color='D1D5DB'),
        top=Side(style='thin', color='D1D5DB'),
        bottom=Side(style='thin', color='D1D5DB')
    )

    if not df.empty:
        # Write Title Header
        ws.merge_cells('A1:O1')
        title_cell = ws['A1']
        title_cell.value = "GARMENT BUNDLE OPERATION TRACKING SYSTEM - PRODUCTION REPORT"
        title_cell.font = Font(name="Calibri", size=14, bold=True, color="1E3A8A")
        title_cell.alignment = Alignment(horizontal="center", vertical="center")
        ws.row_dimensions[1].height = 35

        # Write Headers
        headers = list(df.columns)
        ws.append([]) # Row 2 empty
        ws.append(headers) # Row 3 headers
        ws.row_dimensions[3].height = 25

        for col_num, header in enumerate(headers, 1):
            cell = ws.cell(row=3, column=col_num)
            cell.fill = header_fill
            cell.font = header_font
            cell.alignment = Alignment(horizontal="center", vertical="center")

        # Write Data Rows
        for row_idx, row_data in enumerate(df.values, 4):
            ws.append(list(row_data))
            ws.row_dimensions[row_idx].height = 20
            for col_num in range(1, len(headers) + 1):
                c = ws.cell(row=row_idx, column=col_num)
                c.font = cell_font
                c.border = thin_border
                c.alignment = Alignment(horizontal="center", vertical="center")

        # Auto-fit column widths
        for col in ws.columns:
            max_len = max(len(str(cell.value or '')) for cell in col)
            col_letter = openpyxl.utils.get_column_letter(col[0].column)
            ws.column_dimensions[col_letter].width = max(max_len + 4, 12)

    wb.save(filepath)
    return send_file(filepath, as_attachment=True, download_name=filename)

# ---------------------------------------------------------
# User Management Module (Admin Access Only)
# ---------------------------------------------------------
@app.route('/users', methods=['GET', 'POST'])
@login_required
@admin_required
def manage_users():
    """User Management CRUD for Admin."""
    if request.method == 'POST':
        action = request.form.get('action')

        if action == 'add':
            username = request.form.get('username', '').strip()
            password = request.form.get('password', '').strip()
            department = request.form.get('department', '').strip()
            role = request.form.get('role', 'Supervisor').strip()

            if User.query.filter_by(username=username).first():
                flash(f'Username "{username}" already exists!', 'danger')
            else:
                new_user = User(username=username, department=department, role=role)
                new_user.set_password(password)
                db.session.add(new_user)
                db.session.commit()
                flash(f'User "{username}" added successfully.', 'success')

        elif action == 'reset_password':
            user_id = request.form.get('user_id')
            new_pass = request.form.get('new_password', '').strip()
            u = User.query.get(user_id)
            if u:
                u.set_password(new_pass)
                db.session.commit()
                flash(f'Password reset successfully for user "{u.username}".', 'success')

        elif action == 'delete':
            user_id = request.form.get('user_id')
            u = User.query.get(user_id)
            if u:
                if u.username == 'admin':
                    flash('Default system admin user cannot be deleted!', 'danger')
                else:
                    db.session.delete(u)
                    db.session.commit()
                    flash(f'User "{u.username}" deleted.', 'success')

        return redirect(url_for('manage_users'))

    users = User.query.order_by(User.id.asc()).all()
    departments = ['Cutting', 'Sewing', 'Checking', 'Finishing', 'Packing', 'Admin']
    return render_template('users.html', users=users, departments=departments)

# Run server entry point
if __name__ == '__main__':
    app.run(host='0.0.0.0', port=5001, debug=True)

