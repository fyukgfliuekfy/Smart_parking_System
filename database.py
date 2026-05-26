import sqlite3
import datetime
import os
from werkzeug.security import generate_password_hash, check_password_hash

DB_FILE = 'parking.db'
ZONES = {
    'A': {'capacity': 16, 'price_per_hour': 5},
    'B': {'capacity': 24, 'price_per_hour': 3}
}

def get_db_connection():
    conn = sqlite3.connect(DB_FILE)
    conn.row_factory = sqlite3.Row
    return conn

def init_db():
    conn = get_db_connection()
    c = conn.cursor()
    
    # Create tables
    c.execute('''
        CREATE TABLE IF NOT EXISTS vehicles (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            vehicle_number TEXT NOT NULL,
            owner_name TEXT NOT NULL,
            contact TEXT,
            slot_id TEXT NOT NULL,
            entry_time DATETIME NOT NULL,
            exit_time DATETIME,
            status TEXT NOT NULL,
            fare REAL
        )
    ''')
    
    c.execute('''
        CREATE TABLE IF NOT EXISTS slots (
            slot_id TEXT PRIMARY KEY,
            is_occupied BOOLEAN,
            vehicle_number TEXT
        )
    ''')
    
    c.execute('''
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT UNIQUE NOT NULL,
            password_hash TEXT NOT NULL,
            role TEXT NOT NULL
        )
    ''')
    
    c.execute('''
        CREATE TABLE IF NOT EXISTS booking_requests (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER NOT NULL,
            vehicle_number TEXT NOT NULL,
            slot_id TEXT NOT NULL,
            status TEXT NOT NULL,
            request_time DATETIME NOT NULL,
            FOREIGN KEY (user_id) REFERENCES users (id)
        )
    ''')
    
    # Initialize slots if empty
    c.execute('SELECT count(*) FROM slots')
    if c.fetchone()[0] == 0:
        for zone_id, config in ZONES.items():
            for i in range(1, config['capacity'] + 1):
                slot_id = f"{zone_id}{i}"
                c.execute('INSERT INTO slots (slot_id, is_occupied, vehicle_number) VALUES (?, ?, ?)',
                          (slot_id, False, None))
                          
    # Initialize default admin if no users exist
    c.execute('SELECT count(*) FROM users')
    if c.fetchone()[0] == 0:
        admin_hash = generate_password_hash('admin')
        c.execute('INSERT INTO users (username, password_hash, role) VALUES (?, ?, ?)',
                  ('admin', admin_hash, 'admin'))
        
    conn.commit()
    conn.close()

# --- User Auth Functions ---

def create_user(username, password, role='user'):
    conn = get_db_connection()
    try:
        pw_hash = generate_password_hash(password)
        conn.execute('INSERT INTO users (username, password_hash, role) VALUES (?, ?, ?)',
                     (username, pw_hash, role))
        conn.commit()
        return True, "User created successfully."
    except sqlite3.IntegrityError:
        return False, "Username already exists."
    finally:
        conn.close()

def verify_user(username, password):
    conn = get_db_connection()
    user = conn.execute('SELECT * FROM users WHERE username = ?', (username,)).fetchone()
    conn.close()
    
    if user and check_password_hash(user['password_hash'], password):
        return dict(user)
    return None

def get_user_by_id(user_id):
    conn = get_db_connection()
    user = conn.execute('SELECT * FROM users WHERE id = ?', (user_id,)).fetchone()
    conn.close()
    return dict(user) if user else None

# --- Vehicle Functions ---

def get_all_slots():
    conn = get_db_connection()
    slots = conn.execute('SELECT * FROM slots').fetchall()
    conn.close()
    return slots

def get_available_slots():
    conn = get_db_connection()
    slots = conn.execute('SELECT slot_id FROM slots WHERE is_occupied = ?', (False,)).fetchall()
    conn.close()
    return [slot['slot_id'] for slot in slots]

def register_vehicle(vehicle_number, owner_name, contact, slot_id):
    conn = get_db_connection()
    now = datetime.datetime.now().isoformat()
    
    # Check if slot is available
    slot = conn.execute('SELECT is_occupied FROM slots WHERE slot_id = ?', (slot_id,)).fetchone()
    if not slot or slot['is_occupied']:
        conn.close()
        return False, "Slot is already occupied or invalid."
        
    # Check if vehicle is already parked
    existing = conn.execute("SELECT id FROM vehicles WHERE vehicle_number = ? AND status = 'Parked'", (vehicle_number,)).fetchone()
    if existing:
        conn.close()
        return False, "Vehicle is already parked."

    c = conn.cursor()
    c.execute('''
        INSERT INTO vehicles (vehicle_number, owner_name, contact, slot_id, entry_time, status)
        VALUES (?, ?, ?, ?, ?, 'Parked')
    ''', (vehicle_number, owner_name, contact, slot_id, now))
    
    c.execute('UPDATE slots SET is_occupied = ?, vehicle_number = ? WHERE slot_id = ?', (True, vehicle_number, slot_id))
    
    conn.commit()
    conn.close()
    return True, "Vehicle registered successfully."

def exit_vehicle(vehicle_number):
    conn = get_db_connection()
    vehicle = conn.execute("SELECT * FROM vehicles WHERE vehicle_number = ? AND status = 'Parked'", (vehicle_number,)).fetchone()
    
    if not vehicle:
        conn.close()
        return False, "Vehicle not found or already exited."
        
    now = datetime.datetime.now()
    entry_time = datetime.datetime.fromisoformat(vehicle['entry_time'])
    duration = now - entry_time
    hours = max(1, (duration.total_seconds() / 3600))
    
    zone = vehicle['slot_id'][0]
    price_per_hour = ZONES.get(zone, {'price_per_hour': 3})['price_per_hour']
    
    fare = int(hours + 0.9999) * price_per_hour # Ceil hours
    now_str = now.isoformat()
    
    c = conn.cursor()
    c.execute('''
        UPDATE vehicles 
        SET exit_time = ?, status = 'Exited', fare = ?
        WHERE id = ?
    ''', (now_str, fare, vehicle['id']))
    
    c.execute('UPDATE slots SET is_occupied = ?, vehicle_number = NULL WHERE slot_id = ?', (False, vehicle['slot_id']))
    
    conn.commit()
    conn.close()
    
    return True, {"fare": fare, "duration": str(duration).split('.')[0]}

def search_vehicle(vehicle_number):
    conn = get_db_connection()
    vehicles = conn.execute("SELECT * FROM vehicles WHERE vehicle_number LIKE ?", (f'%{vehicle_number}%',)).fetchall()
    conn.close()
    return vehicles

def get_stats():
    conn = get_db_connection()
    total_slots = conn.execute("SELECT COUNT(*) FROM slots").fetchone()[0]
    occupied_slots = conn.execute("SELECT COUNT(*) FROM slots WHERE is_occupied = ?", (True,)).fetchone()[0]
    available_slots = total_slots - occupied_slots
    revenue = conn.execute("SELECT SUM(fare) FROM vehicles WHERE status = 'Exited'").fetchone()[0] or 0
    conn.close()
    return {
        'total': total_slots,
        'occupied': occupied_slots,
        'available': available_slots,
        'revenue': revenue
    }

# --- Booking Request Functions ---

def create_booking_request(user_id, vehicle_number, slot_id):
    conn = get_db_connection()
    now = datetime.datetime.now().isoformat()
    
    # Check if slot is available
    slot = conn.execute('SELECT is_occupied FROM slots WHERE slot_id = ?', (slot_id,)).fetchone()
    if not slot or slot['is_occupied']:
        conn.close()
        return False, "Slot is already occupied."
        
    conn.execute('''
        INSERT INTO booking_requests (user_id, vehicle_number, slot_id, status, request_time)
        VALUES (?, ?, ?, 'Pending', ?)
    ''', (user_id, vehicle_number, slot_id, now))
    
    conn.commit()
    conn.close()
    return True, "Booking request submitted successfully."

def get_user_requests(user_id):
    conn = get_db_connection()
    reqs = conn.execute('SELECT * FROM booking_requests WHERE user_id = ? ORDER BY request_time DESC', (user_id,)).fetchall()
    conn.close()
    return reqs

def get_pending_requests():
    conn = get_db_connection()
    reqs = conn.execute('''
        SELECT r.*, u.username 
        FROM booking_requests r
        JOIN users u ON r.user_id = u.id
        WHERE r.status = 'Pending'
        ORDER BY r.request_time ASC
    ''').fetchall()
    conn.close()
    return reqs

def update_request_status(request_id, status):
    conn = get_db_connection()
    req = conn.execute('SELECT * FROM booking_requests WHERE id = ?', (request_id,)).fetchone()
    if not req:
        conn.close()
        return False, "Request not found."
        
    if status == 'Approved':
        # Check if slot is still available
        slot = conn.execute('SELECT is_occupied FROM slots WHERE slot_id = ?', (req['slot_id'],)).fetchone()
        if slot and slot['is_occupied']:
            conn.execute("UPDATE booking_requests SET status = 'Rejected' WHERE id = ?", (request_id,))
            conn.commit()
            conn.close()
            return False, "Slot was taken by someone else. Request rejected automatically."
            
        # Call register vehicle (owner_name defaults to user_id for simplicity or fetch username)
        user = get_user_by_id(req['user_id'])
        success, msg = register_vehicle(req['vehicle_number'], user['username'], '', req['slot_id'])
        if not success:
            conn.close()
            return False, msg
            
    conn.execute('UPDATE booking_requests SET status = ? WHERE id = ?', (status, request_id))
    conn.commit()
    conn.close()
    return True, f"Request {status.lower()} successfully."
