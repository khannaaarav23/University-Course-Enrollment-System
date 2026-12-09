# SRM Enrollment System

A full-stack student enrollment and examination portal built with **Flask + MySQL**.

---

## 📁 Project Structure

```
SRM_PROJECT/
├── app.py                    # Flask backend — all routes
├── Database.sql              # MySQL database setup + sample data
├── requirements.txt          # Python dependencies
├── .env.example              # Environment variable template
├── static/
│   ├── css/
│   │   └── style.css         # All styles (navy + gold theme)
│   ├── js/
│   │   └── script.js         # CAPTCHA, timer, toast, validation
│   └── images/
│       ├── srm_logo.png      # SRM logo
│       └── srm_bg.jpg        # Background watermark
└── templates/
    ├── base.html             # Master layout (navbar + footer)
    ├── index.html            # Home / landing page
    ├── register.html         # Student registration
    ├── login.html            # Student login
    ├── dashboard.html        # Student dashboard (personal data only)
    ├── exam_slot.html        # Book exam date & time
    ├── admit_card.html       # Printable admit card
    ├── exam.html             # Online entrance exam (30-min timer)
    ├── result.html           # Exam result + branch allocation
    ├── courses.html          # Branch selection / change
    ├── hostel.html           # Hostel accommodation selection
    ├── transport.html        # Transport route selection
    ├── idcard.html           # Printable student ID card
    ├── guidelines.html       # Admission rules & guidelines
    ├── helpdesk.html         # Support / query form
    ├── admin_login.html      # Admin login page
    └── admin_dashboard.html  # Admin analytics dashboard
```

---

## 🚀 Setup Instructions

### 1. Clone / Extract the Project
```bash
cd SRM_PROJECT
```

### 2. Install Python Dependencies
```bash
pip install -r requirements.txt
```

### 3. Setup the Database
- Open **MySQL Workbench** or **phpMyAdmin**
- Open `Database.sql`
- Select All (Ctrl+A) → Execute All (Ctrl+Shift+Enter)

### 4. Configure Environment
Create your local environment file (do not commit it):

**Windows PowerShell:**
```powershell
Copy-Item .env.example .env
```

**macOS / Linux:**
```bash
cp .env.example .env
```

Edit `.env` and set your MySQL password, a long random `SECRET_KEY`, and the admin settings. Generate an admin password hash with:

```bash
python -c "from werkzeug.security import generate_password_hash; print(generate_password_hash(input('Admin password: ')))"
```

Paste the resulting hash into `ADMIN_PASSWORD_HASH` and choose your own `ADMIN_USERNAME`. Do not put the plain-text admin password in `.env`, source code, SQL files, or README.

### 5. Run the Application
```bash
python app.py
```

Visit: **http://localhost:5000**

---

## 🔐 Login

- **Student:** Register through `/register`, then sign in at `/login`.
- **Admin:** Use the username and password configured locally through `ADMIN_USERNAME` and `ADMIN_PASSWORD_HASH` in your untracked `.env` file. No default admin account is created by the SQL script.


---

## 📊 Database Schema

```
students  ──────────────────────────────────────────
  student_id (PK) | name | email | phone | password
  father_name | mother_name | parent_phone
  tenth | twelfth | jee_rank
  exam_date | exam_time | hostel | transport

results  (FK → students.student_id) ───────────────
  result_id (PK) | student_id (FK) | exam_score
  branch | rank_pos | exam_date | exam_time

admin ──────────────────────────────────────────────
  admin_id (PK) | username | password

questions ──────────────────────────────────────────
  id (PK) | question | option1-4 | answer | type

helpdesk_queries ───────────────────────────────────
  id (PK) | name | email | subject | query | status
```

---

## ✨ Features

### Student Side
- ✅ Register with CAPTCHA verification
- ✅ Login with CAPTCHA
- ✅ Dashboard — personal data only (no analytics)
- ✅ Book exam slot (date + time)
- ✅ Printable admit card
- ✅ Online exam — 15 MCQ + Math questions, 30-min timer
- ✅ Auto-evaluation + branch allocation
- ✅ Hostel & transport selection
- ✅ Printable ID card
- ✅ Guidelines & Helpdesk

### Admin Side
- ✅ Admin login configured through environment variables (no default credentials)
- ✅ KPI cards: Total Students, Top Score, 🥇 Topper
- ✅ **Pie Chart** → Course allocation per branch
- ✅ **Bar Graph** → Students per exam slot
- ✅ **Scatter Plot** → Marks vs Rank
- ✅ Full ranked table: S.No | Name | Marks | Date | Slot | Course | Rank
- ✅ Search by name + Filter by slot
- ✅ PDF export (jsPDF + AutoTable)

### Backend
- ✅ Flask + MySQL with `mysql-connector-python`
- ✅ Foreign key: `results.student_id → students.student_id`
- ✅ `recalc_ranks()` — real-time rank update after every submission
- ✅ Role-based access (student session vs admin session)
- ✅ Password hashing with Werkzeug

---

## 🏗️ Tech Stack
- **Backend**: Python Flask
- **Database**: MySQL (InnoDB with Foreign Keys)
- **Frontend**: HTML5, CSS3, Vanilla JS
- **Charts**: Chart.js 4.4.1
- **PDF**: jsPDF + jsPDF-AutoTable
- **Auth**: Werkzeug password hashing + Flask sessions


## 🔒 Security Notes

- Keep `.env` private; it is excluded by `.gitignore`.
- `.env.example` contains placeholders only.
- The SQL setup creates tables and question-bank data, but no default admin/student accounts.
- Use a dedicated MySQL user with only the permissions this application needs instead of using the MySQL root account in a deployed environment.
- This is an academic project; review authentication, authorization, input validation, and deployment settings before using it with real student data.
