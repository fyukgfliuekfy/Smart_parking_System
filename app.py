from flask import Flask, render_template, request, jsonify, redirect, url_for, flash, session
from functools import wraps
import database

app = Flask(__name__)
app.secret_key = 'super_secret_parking_key'

# Ensure DB is initialized
with app.app_context():
    database.init_db()

# --- Auth Decorators ---

def login_required(f):
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if 'user_id' not in session:
            flash('Please log in to access this page.', 'warning')
            return redirect(url_for('login', next=request.url))
        return f(*args, **kwargs)
    return decorated_function

def admin_required(f):
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if 'user_id' not in session:
            flash('Please log in to access this page.', 'warning')
            return redirect(url_for('login', next=request.url))
        if session.get('user_role') != 'admin':
            flash('Admin privileges required.', 'danger')
            return redirect(url_for('user_dashboard'))
        return f(*args, **kwargs)
    return decorated_function

# --- Auth Routes ---

@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        username = request.form['username'].strip()
        password = request.form['password']
        
        user = database.verify_user(username, password)
        if user:
            session['user_id'] = user['id']
            session['username'] = user['username']
            session['user_role'] = user['role']
            flash(f'Welcome back, {user["username"]}!', 'success')
            return redirect(url_for('index'))
        else:
            flash('Invalid username or password.', 'danger')
            
    return render_template('login.html')

@app.route('/register', methods=['GET', 'POST'])
def register():
    if request.method == 'POST':
        username = request.form['username'].strip()
        password = request.form['password']
        
        if not username or not password:
            flash('Please provide both username and password.', 'danger')
            return redirect(url_for('register'))
            
        success, msg = database.create_user(username, password, role='user')
        if success:
            flash('Registration successful! You can now log in.', 'success')
            return redirect(url_for('login'))
        else:
            flash(msg, 'danger')
            
    return render_template('register.html')

@app.route('/logout')
def logout():
    session.clear()
    flash('You have been logged out.', 'success')
    return redirect(url_for('login'))

# --- Main/Admin Routes ---

@app.route('/')
@login_required
def index():
    if session.get('user_role') != 'admin':
        return redirect(url_for('user_dashboard'))
        
    stats = database.get_stats()
    slots = database.get_all_slots()
    return render_template('index.html', stats=stats, slots=slots)

@app.route('/add', methods=['GET', 'POST'])
@admin_required
def add_vehicle():
    available_slots = database.get_available_slots()
    if request.method == 'POST':
        vehicle_number = request.form['vehicle_number'].strip().upper()
        owner_name = request.form['owner_name'].strip()
        contact = request.form['contact'].strip()
        slot_id = request.form['slot_id']

        if not vehicle_number or not owner_name or not slot_id:
            flash('Please fill in all required fields.', 'danger')
            return redirect(url_for('add_vehicle'))

        success, msg = database.register_vehicle(vehicle_number, owner_name, contact, slot_id)
        if success:
            flash(f"Vehicle {vehicle_number} registered successfully at slot {slot_id}!", 'success')
            return redirect(url_for('index'))
        else:
            flash(msg, 'danger')
            
    return render_template('add_vehicle.html', available_slots=available_slots)

@app.route('/exit', methods=['GET', 'POST'])
@admin_required
def exit_vehicle():
    if request.method == 'POST':
        vehicle_number = request.form['vehicle_number'].strip().upper()
        if not vehicle_number:
            flash('Please enter a vehicle number.', 'danger')
            return redirect(url_for('exit_vehicle'))
            
        success, result = database.exit_vehicle(vehicle_number)
        if success:
            fare = result['fare']
            duration = result['duration']
            flash(f"Vehicle {vehicle_number} has exited. Duration: {duration}. Total Fare: ${fare:.2f}", 'success')
            return redirect(url_for('index'))
        else:
            flash(result, 'danger')
            
    return render_template('exit_vehicle.html')

@app.route('/search', methods=['GET', 'POST'])
@login_required
def search():
    results = None
    if request.method == 'POST':
        vehicle_number = request.form['vehicle_number'].strip().upper()
        if vehicle_number:
            results = database.search_vehicle(vehicle_number)
            if not results:
                flash('No vehicles found matching that number.', 'warning')
    return render_template('search.html', results=results)

@app.route('/api/stats')
@login_required
def api_stats():
    stats = database.get_stats()
    slots = [dict(s) for s in database.get_all_slots()]
    return jsonify({'stats': stats, 'slots': slots})

# --- User Booking Requests Routes ---

@app.route('/user_dashboard')
@login_required
def user_dashboard():
    available_slots = database.get_available_slots()
    my_requests = database.get_user_requests(session['user_id'])
    return render_template('user_dashboard.html', available_slots=available_slots, requests=my_requests)

@app.route('/request_slot', methods=['POST'])
@login_required
def request_slot():
    vehicle_number = request.form.get('vehicle_number', '').strip().upper()
    slot_id = request.form.get('slot_id')
    
    if not vehicle_number or not slot_id:
        flash('Please fill out all fields to request a slot.', 'danger')
        return redirect(url_for('user_dashboard'))
        
    success, msg = database.create_booking_request(session['user_id'], vehicle_number, slot_id)
    if success:
        flash(msg, 'success')
    else:
        flash(msg, 'danger')
        
    return redirect(url_for('user_dashboard'))

# --- Admin Requests Routes ---

@app.route('/admin/requests')
@admin_required
def admin_requests():
    pending = database.get_pending_requests()
    return render_template('admin_requests.html', requests=pending)

@app.route('/admin/requests/<int:req_id>/<action>', methods=['POST'])
@admin_required
def manage_request(req_id, action):
    if action == 'approve':
        success, msg = database.update_request_status(req_id, 'Approved')
    elif action == 'reject':
        success, msg = database.update_request_status(req_id, 'Rejected')
    else:
        success, msg = False, "Invalid action."
        
    if success:
        flash(msg, 'success')
    else:
        flash(msg, 'danger')
        
    return redirect(url_for('admin_requests'))

if __name__ == '__main__':
    app.run(host='0.0.0.0', port=5000, debug=True)
