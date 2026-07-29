# QR Code Based Garment Bundle Operation Tracking System with Real-Time Production Monitoring

An industry-level, production-grade Final Year Project designed for Fashion Technology & Apparel Manufacturing Engineering.

This web application tracks garment bundle flow across manufacturing departments (Cutting, Sewing, Checking, Finishing, Packing) using unique QR Codes. Department supervisors scan QR codes to start and complete operations, logging real-time timestamps, operator durations, delay alerts, and production output into a central database.

---

## Key System Features

1. **Role-Based Login & Security**:
   - Administrator & Department Supervisor accounts.
   - Session authentication and password hashing using `werkzeug.security`.
2. **Cutting Department Bundle Creation & QR Code Generator**:
   - Captures Bundle ID, Style No, PO Number, Buyer, Color, Size, Quantity, Fabric, and Remarks.
   - Automatically generates high-resolution QR code images (`/static/qr_codes/`) containing bundle payload data.
   - Includes printable ticket label view.
3. **QR Scan & Operation Tracking Module**:
   - Supports webcam scanning (via HTML5 QR Reader) and hardware USB Barcode/QR readers.
   - Dynamic START and COMPLETE operation triggers.
   - Automatic duration calculation in minutes.
4. **Sequential Production Flow Validation**:
   - Enforces factory order: `Cutting -> Sewing -> Checking -> Finishing -> Packing -> Completed`.
   - Prevents stage skipping; displays **"Invalid Process"** warning if out-of-sequence scanning occurs.
5. **Target Duration & Production Delay Alert**:
   - Compares operation durations against target thresholds.
   - Automatically flags **"Production Delay"** if target time is breached.
6. **Real-Time Production Dashboard**:
   - Metrics cards for Total, Running, Completed, Pending bundles, and Today's Piece Count.
   - Chart.js visual analytics: Bar Chart (Department Distribution) & Doughnut Chart (Status Ratio).
   - Live activity table with auto-refresh polling.
7. **One-Click Formatted Excel Export**:
   - Generates formatted `.xlsx` reports using OpenPyXL and Pandas with custom headers, borders, and column auto-fitting.
8. **Admin User Management**:
   - Full CRUD: Add user, edit roles/departments, reset passwords, delete users.

---

## Project Directory Structure

```
GarmentTracking/
│
├── app.py                   # Central Flask application routes & workflow logic
├── config.py                # Environment configuration, database URIs, folder paths
├── database.py              # Flask-SQLAlchemy instance declaration
├── models.py                # Database models (User, Department, Bundle, Operation, DailyReport)
├── database.sql             # MySQL database creation script with DDL & seed data
├── requirements.txt         # Required Python packages
├── README.md                # Documentation and run guide
│
├── templates/               # Jinja2 HTML Templates
│   ├── base.html            # Master layout with navbar, dark blue theme, CDNs
│   ├── login.html           # Authentication screen
│   ├── dashboard.html       # Real-time production monitoring dashboard with Chart.js
│   ├── create_bundle.html   # Cutting department bundle creation & QR generator
│   ├── scan_bundle.html     # QR code scanner module & START/COMPLETE triggers
│   ├── bundle_history.html  # Searchable bundle directory & filter
│   ├── bundle_detail.html   # Visual process timeline & department history
│   ├── reprint_qr.html      # Printable QR code label ticket
│   ├── reports.html         # Analytics reports page
│   └── users.html           # Admin user management modal interface
│
├── static/                  # Static web assets
│   ├── css/
│   │   └── style.css        # Dark blue modern industrial theme & CSS rules
│   ├── js/
│   │   ├── main.js          # USB barcode listener & audio feedback helper
│   │   └── qr_scanner.js    # Camera stream QR decoder & API handler
│   └── images/
│
├── qr_codes/                # Directory storing generated QR PNG files
├── exports/                 # Directory storing exported Excel workbooks
└── uploads/                 # Storage for uploads if required
```

---

## Installation & Setup Instructions

### Prerequisites
- Python 3.9+
- MySQL Server (Optional; application automatically falls back to zero-configuration SQLite if MySQL is not running)

### Step 1: Clone / Copy Project Folder
Navigate to the project folder:
```bash
cd /Users/siva/.gemini/antigravity/scratch/GarmentTracking
```

### Step 2: Set Up Virtual Environment & Install Dependencies
```bash
# Create virtual environment
python3 -m venv venv

# Activate virtual environment
source venv/bin/activate  # On macOS/Linux
# venv\Scripts\activate   # On Windows

# Install required libraries
pip install -r requirements.txt
```

### Step 3: Database Setup

#### Option A: MySQL Setup (Recommended for Production)
1. Log into MySQL:
   ```bash
   mysql -u root -p
   ```
2. Run the database initialization script:
   ```sql
   SOURCE database.sql;
   ```
3. Update database credentials in `config.py` or export environment variables:
   ```bash
   export MYSQL_USER="root"
   export MYSQL_PASSWORD="your_password"
   export MYSQL_HOST="localhost"
   export MYSQL_DB="garment_db"
   ```

#### Option B: SQLite Zero-Config Fallback (Immediate Out-of-the-Box Testing)
If MySQL is not installed or configured, simply run `python app.py`. The system will automatically detect the absence of MySQL, initialize `garment_db.sqlite`, create all necessary tables, and seed default user accounts and departments automatically!

---

## Running the Application

```bash
python app.py
```

The application will start at:
👉 **`http://localhost:5000`** (or `http://127.0.0.1:5000`)

---

## Default System Credentials

| Username | Password | Department | Role |
| :--- | :--- | :--- | :--- |
| `admin` | `admin123` | Admin | Administrator |
| `cutting_sup` | `admin123` | Cutting | Supervisor |
| `sewing_sup` | `admin123` | Sewing | Supervisor |
| `checking_sup` | `admin123` | Checking | Supervisor |
| `finishing_sup` | `admin123` | Finishing | Supervisor |
| `packing_sup` | `admin123` | Packing | Supervisor |

---

## Testing & Verification Workflow

1. **Log in as Cutting Supervisor** (`cutting_sup` / `admin123`).
2. Go to **New Bundle** (`/bundle/create`).
3. Fill in lot details (Style Number, PO, Buyer, Quantity, Color, Size).
4. Click **Generate Bundle & QR Code**.
5. The system creates the bundle, generates a QR PNG image, and opens the printable ticket.
6. Go to **QR Scanner** (`/scan`). Scan or enter the Bundle ID.
7. Click **START OPERATION** -> Status changes to `Running`.
8. Click **COMPLETE OPERATION** -> System calculates duration, logs end time, and advances bundle stage to `Sewing`.
9. Log in as `sewing_sup` (or `admin`) to process subsequent departments through `Packing`.
10. Go to **Reports & Analytics** (`/reports`) and click **One-Click Export to Excel** to download the formatted `.xlsx` workbook.
