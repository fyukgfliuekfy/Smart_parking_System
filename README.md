# Smart Parking System Using Python Flask

## Abstract
The Smart Parking System is a web application that automates parking management. It allows parking operators to register vehicles, assign slots, track occupancy, and manage exits efficiently. 

## Objectives
- Automate parking operations
- Track occupied and available slots
- Improve parking efficiency
- Reduce manual record keeping

## Software Requirements
- Python 3.10+
- Flask
- SQLite
- Web Browser

## Hardware Requirements
- Intel i3 or higher
- 4GB RAM
- 500MB Storage

## Modules
1. **Dashboard**: Displays total, occupied, and available parking slots.
2. **Vehicle Entry**: Registers incoming vehicles. (Admin only)
3. **Vehicle Exit**: Removes vehicles and frees parking slots. (Admin only)
4. **Search Vehicle**: Searches vehicles by registration number.
5. **Database Management**: Stores all parking records using SQLite.
6. **User Authentication**: Secure Login/Registration system differentiating between 'Admin' operators and standard 'Users'.

## Default Credentials
- **Admin**: Username: `admin`, Password: `admin`

## Future Enhancements
- RFID-based parking
- QR code scanning
- Online payments
- IoT sensor integration
- Android application
- AI-based slot prediction

## Installation & Running
1. Navigate to the project directory:
   ```bash
   cd smart-parking-system
   ```
2. Install dependencies:
   ```bash
   pip install -r requirements.txt
   ```
3. Run the application:
   ```bash
   python app.py
   ```
4. Access the web dashboard at: `http://localhost:5000`
