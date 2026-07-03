from flask import Flask, render_template, request, redirect, url_for, session, flash, send_from_directory
from database_utils import DatabaseUtils
from mqtt_publisher import MQTTPublisher
from report_generator import ReportGenerator
from functools import wraps
import os
import requests  # used to push status changes to Room Pi
from master_config import ROOM_PI_URLS, SECRET_KEY, MASTER_HOST, MASTER_WEB_PORT

app = Flask(__name__)
app.secret_key = SECRET_KEY

# Room Pi URLs are loaded from master_config.py so IP changes are handled in one place.


def push_status_to_room_pi(room_id, new_status):
    """
    Push a status change directly to the Room Pi dashboard via HTTP POST.
    Called after admin updates room status on /rooms page.
    Non-fatal — if Room Pi is offline the DB update still succeeded.
    """
    url = ROOM_PI_URLS.get(room_id)
    if not url:
        return  # no Room Pi registered for this room_id
    try:
        resp = requests.post(
            f"{url}/remote-set",
            json={"new_status": new_status},
            timeout=3
        )
        if resp.status_code == 200:
            print(f"[Master] Pushed {new_status} to Room Pi {room_id} OK")
        else:
            print(f"[Master] Room Pi {room_id} returned {resp.status_code}")
    except Exception as e:
        print(f"[Master] Could not reach Room Pi {room_id}: {e}")


def admin_required(f):
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if 'user_id' not in session or session.get('role') != 'admin':
            flash('Admin access required.', 'error')
            return redirect(url_for('login'))
        return f(*args, **kwargs)
    return decorated_function


@app.route('/')
def index():
    if 'user_id' in session:
        return redirect(url_for('dashboard'))
    return redirect(url_for('login'))


@app.route('/request_access', methods=['GET', 'POST'])
def request_access():
    if request.method == 'POST':
        full_name = request.form['full_name']
        email = request.form['email']
        staff_id = request.form['staff_id']
        password = request.form['password']
        reason = request.form['reason']
        with DatabaseUtils() as db:
            cursor = db.connection.cursor()
            cursor.execute(
                "INSERT INTO access_requests (full_name, email, staff_id, password, reason) VALUES (%s, %s, %s, %s, %s)",
                (full_name, email, staff_id, password, reason)
            )
            db.connection.commit()
            cursor.close()
        flash('Access request submitted! Please wait for admin approval.', 'success')
        return redirect(url_for('login'))
    return render_template('request_access.html')


@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        email = request.form['email']
        password = request.form['password']
        with DatabaseUtils() as db:
            user = db.login_user(email, password)
            if user and user['role'] == 'admin':
                session['user_id'] = user['user_id']
                session['full_name'] = user['full_name']
                session['role'] = user['role']
                db.add_log(user['user_id'], 'admin_login', 'Admin logged in')
                flash('Login successful!', 'success')
                return redirect(url_for('dashboard'))
            else:
                flash('Invalid credentials or not an admin account.', 'error')
    return render_template('login.html')


@app.route('/logout')
def logout():
    if 'user_id' in session:
        with DatabaseUtils() as db:
            db.add_log(session['user_id'], 'admin_logout', 'Admin logged out')
    session.clear()
    flash('Logged out successfully.', 'success')
    return redirect(url_for('login'))


@app.route('/dashboard')
@admin_required
def dashboard():
    with DatabaseUtils() as db:
        users = db.get_all_users()
        rooms = db.get_all_rooms()
        bookings = db.get_all_bookings()
        active_bookings = [b for b in bookings if b['status'] == 'active']
        logs = db.get_all_logs()
    return render_template('dashboard.html', users=users, rooms=rooms, bookings=active_bookings, logs=logs)


@app.route('/users')
@admin_required
def manage_users():
    with DatabaseUtils() as db:
        users = db.get_all_users()
    return render_template('users.html', users=users)


@app.route('/users/delete/<int:user_id>')
@admin_required
def delete_user(user_id):
    with DatabaseUtils() as db:
        db.delete_user(user_id)
        db.add_log(session['user_id'], 'delete_user', 'Deleted user ID: ' + str(user_id))
    flash('User deleted.', 'success')
    return redirect(url_for('manage_users'))


@app.route('/users/add_security', methods=['GET', 'POST'])
@admin_required
def add_security():
    if request.method == 'POST':
        email = request.form['email']
        password = request.form['password']
        full_name = request.form['full_name']
        staff_id = request.form['staff_id']
        with DatabaseUtils() as db:
            result = db.register_user(email, password, full_name, staff_id, 'security')
            if result:
                db.add_log(session['user_id'], 'create_security', 'Created security staff: ' + full_name)
                flash('Security staff created.', 'success')
            else:
                flash('Email or ID already exists.', 'error')
        return redirect(url_for('manage_users'))
    return render_template('add_security.html')


@app.route('/rooms')
@admin_required
def manage_rooms():
    with DatabaseUtils() as db:
        rooms = db.get_all_rooms()
    return render_template('rooms.html', rooms=rooms)


@app.route('/rooms/update/<int:room_id>', methods=['POST'])
@admin_required
def update_room(room_id):
    new_status = request.form['status']
    with DatabaseUtils() as db:
        cursor = db.connection.cursor(dictionary=True)
        cursor.execute("SELECT room_name FROM rooms WHERE room_id = %s", (room_id,))
        room = cursor.fetchone()
        cursor.close()
        room_name = room['room_name'] if room else str(room_id)
        db.update_room_status(room_id, new_status)
        db.add_log(session['user_id'], 'update_room', 'Room ' + room_name + ' changed to ' + new_status)
        # Push status change directly to Room Pi dashboard
        push_status_to_room_pi(room_id, new_status)
        try:
            publisher = MQTTPublisher()
            if publisher.connect():
                if new_status == 'Fault':
                    publisher.notify_fault(room_name, room_id)
                elif new_status == 'Maintenance':
                    publisher.announce_maintenance(room_name)
                    publisher.broadcast_room_status(room_name, new_status)
                else:
                    publisher.broadcast_room_status(room_name, new_status)
                publisher.disconnect()
        except Exception as e:
            print("MQTT error: " + str(e))
    flash('Room ' + room_name + ' status updated to ' + new_status + '.', 'success')
    return redirect(url_for('manage_rooms'))


@app.route('/bookings')
@admin_required
def manage_bookings():
    with DatabaseUtils() as db:
        bookings = db.get_all_bookings()
    return render_template('bookings.html', bookings=bookings)


@app.route('/bookings/cancel/<int:booking_id>')
@admin_required
def admin_cancel_booking(booking_id):
    with DatabaseUtils() as db:
        cursor = db.connection.cursor()
        cursor.execute("UPDATE bookings SET status = 'cancelled' WHERE booking_id = %s", (booking_id,))
        db.connection.commit()
        cursor.close()
        db.add_log(session['user_id'], 'admin_cancel_booking', 'Cancelled booking ID: ' + str(booking_id))
    flash('Booking cancelled.', 'success')
    return redirect(url_for('manage_bookings'))


@app.route('/logs')
@admin_required
def view_logs():
    with DatabaseUtils() as db:
        logs = db.get_all_logs()
    return render_template('logs.html', logs=logs)


@app.route('/generate_report')
@admin_required
def generate_report():
    gen = ReportGenerator()
    gen.generate_all_reports()
    with DatabaseUtils() as db:
        db.add_log(session['user_id'], 'generate_report', 'Admin generated usage reports')
    flash('Reports generated successfully!', 'success')
    return redirect(url_for('view_reports'))


@app.route('/reports')
@admin_required
def view_reports():
    report_dir = os.path.join(os.path.dirname(__file__), 'reports')
    reports = []
    if os.path.exists(report_dir):
        reports = [f for f in os.listdir(report_dir) if f.endswith('.png')]
    return render_template('reports.html', reports=reports)


@app.route('/reports/<filename>')
@admin_required
def serve_report(filename):
    report_dir = os.path.join(os.path.dirname(__file__), 'reports')
    return send_from_directory(report_dir, filename)


@app.route('/qrcode/<filename>')
@admin_required
def serve_qrcode(filename):
    qr_dir = os.path.join(os.path.dirname(__file__), 'static', 'qrcodes')
    return send_from_directory(qr_dir, filename)


@app.route('/access_requests')
@admin_required
def view_access_requests():
    with DatabaseUtils() as db:
        cursor = db.connection.cursor(dictionary=True)
        cursor.execute("SELECT * FROM access_requests ORDER BY created_at DESC")
        requests_list = cursor.fetchall()
        cursor.close()
    return render_template('access_requests.html', requests=requests_list)


@app.route('/access_requests/approve/<int:request_id>')
@admin_required
def approve_request(request_id):
    with DatabaseUtils() as db:
        cursor = db.connection.cursor(dictionary=True)
        cursor.execute("SELECT * FROM access_requests WHERE request_id = %s", (request_id,))
        req = cursor.fetchone()
        cursor.close()
        if req:
            pwd = req['password'] if req.get('password') else 'Default@123'
            role = 'admin' if req.get('request_type', 'admin') == 'admin' else 'user'
            result = db.register_user(req['email'], pwd, req['full_name'], req['staff_id'], role)
            if result:
                cursor = db.connection.cursor()
                cursor.execute("UPDATE access_requests SET status = 'approved' WHERE request_id = %s", (request_id,))
                db.connection.commit()
                cursor.close()
                db.add_log(session['user_id'], 'approve_access', 'Approved access for: ' + req['full_name'])
                flash('Access approved for ' + req['full_name'] + '.', 'success')
            else:
                flash('Email or ID already exists.', 'error')
    return redirect(url_for('view_access_requests'))


@app.route('/access_requests/reject/<int:request_id>')
@admin_required
def reject_request(request_id):
    with DatabaseUtils() as db:
        cursor = db.connection.cursor()
        cursor.execute("UPDATE access_requests SET status = 'rejected' WHERE request_id = %s", (request_id,))
        db.connection.commit()
        cursor.close()
        db.add_log(session['user_id'], 'reject_access', 'Rejected access request ID: ' + str(request_id))
    flash('Access request rejected.', 'success')
    return redirect(url_for('view_access_requests'))

@app.route('/waitlist')
@admin_required
def view_waitlist():
    """View all waitlist entries - Smart Waitlist System enhancement."""
    with DatabaseUtils() as db:
        waitlist = db.get_all_waitlist()
    return render_template('waitlist.html', waitlist=waitlist)


if __name__ == '__main__':
    app.run(host=MASTER_HOST, port=MASTER_WEB_PORT, debug=False, use_reloader=False, threaded=False)
