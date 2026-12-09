from flask import Flask, render_template, request, redirect, session, jsonify, flash
import mysql.connector
import random
from werkzeug.security import generate_password_hash, check_password_hash
from datetime import date as date_type
import os
from dotenv import load_dotenv

load_dotenv()

app = Flask(__name__)
SECRET_KEY = os.getenv("SECRET_KEY")
if not SECRET_KEY:
    raise RuntimeError("SECRET_KEY is missing. Copy .env.example to .env and set a strong SECRET_KEY.")
app.secret_key = SECRET_KEY

# ─── DB CONFIG ────────────────────────────────────────────────
DB_CONFIG = {
    "host":       os.getenv("DB_HOST", "localhost"),
    "user":       os.getenv("DB_USER", "root"),
    "password":   os.getenv("DB_PASSWORD", ""),
    "database":   os.getenv("DB_NAME", "srm_enrollment"),
    "autocommit": False,
}

def get_db():
    try:
        return mysql.connector.connect(**DB_CONFIG)
    except mysql.connector.Error as e:
        raise Exception(f"DB connection failed: {e}")

# ─── BRANCH RULES (min_score, min_twelfth%, branch) ──────────
BRANCH_RULES = [
    (13, 80, "CSE - Artificial Intelligence"),
    (11, 75, "CSE Core"),
    (9,  70, "CSE Data Science"),
    (7,  65, "Electronics & Communication"),
    (5,  60, "Mechanical Engineering"),
    (0,  0,  "Civil Engineering"),
]

def allocate_branch(score, twelfth):
    for min_score, min_twelfth, branch in BRANCH_RULES:
        if score >= min_score and twelfth >= min_twelfth:
            return branch
    return "Civil Engineering"

def recalc_ranks():
    """Safe rank recalculation using Python ordering."""
    conn   = get_db()
    cursor = conn.cursor()
    cursor.execute(
        "SELECT result_id FROM results ORDER BY exam_score DESC, submitted_at ASC"
    )
    rows = cursor.fetchall()
    for i, row in enumerate(rows, start=1):
        cursor.execute("UPDATE results SET rank_pos=%s WHERE result_id=%s", (i, row[0]))
    conn.commit()
    cursor.close()
    conn.close()

# ══════════════════════════════════════════════════════════════
# HOME
# ══════════════════════════════════════════════════════════════
@app.route("/")
def home():
    return render_template("index.html")

# ══════════════════════════════════════════════════════════════
# REGISTER
# ══════════════════════════════════════════════════════════════
@app.route("/register")
def register():
    return render_template("register.html")

@app.route("/register_student", methods=["POST"])
def register_student():
    name         = request.form.get("name","").strip()
    email        = request.form.get("email","").strip().lower()
    phone        = request.form.get("phone","").strip()
    password     = request.form.get("password","")
    father       = request.form.get("father_name","").strip()
    mother       = request.form.get("mother_name","").strip()
    parent_phone = request.form.get("parent_phone","").strip()
    captcha_in   = request.form.get("captcha","").strip()

    try:
        tenth   = float(request.form.get("tenth", 0))
        twelfth = float(request.form.get("twelfth", 0))
    except ValueError:
        flash("Invalid percentage values.", "error")
        return redirect("/register")

    jee_rank = None
    if request.form.get("jee","").strip():
        try: jee_rank = int(request.form["jee"])
        except ValueError: pass

    captcha_ans = session.pop("captcha_answer", None)
    try:
        if captcha_ans is None or int(captcha_in) != int(captcha_ans):
            flash("Invalid CAPTCHA. Please try again.", "error")
            return redirect("/register")
    except (ValueError, TypeError):
        flash("Please enter a valid number for the CAPTCHA.", "error")
        return redirect("/register")

    hashed_pw = generate_password_hash(password)
    conn = get_db(); cursor = conn.cursor()
    try:
        cursor.execute("""
            INSERT INTO students
              (name,email,phone,password,father_name,mother_name,parent_phone,tenth,twelfth,jee_rank)
            VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s)
        """, (name,email,phone,hashed_pw,father,mother,parent_phone,tenth,twelfth,jee_rank))
        conn.commit()
        flash("Registration successful! Please login.", "success")
        return redirect("/login")
    except mysql.connector.IntegrityError:
        conn.rollback()
        flash("Email already registered. Please login.", "error")
        return redirect("/register")
    except mysql.connector.Error as err:
        conn.rollback()
        flash("Registration failed: "+str(err), "error")
        return redirect("/register")
    finally:
        cursor.close(); conn.close()

# ══════════════════════════════════════════════════════════════
# CAPTCHA
# ══════════════════════════════════════════════════════════════
@app.route("/generate_captcha")
def generate_captcha():
    n1, n2 = random.randint(1,10), random.randint(1,10)
    session["captcha_answer"] = n1 + n2
    session.modified = True
    resp = jsonify({"question": f"{n1} + {n2}"})
    resp.headers["Cache-Control"] = "no-store,no-cache,must-revalidate,max-age=0"
    resp.headers["Pragma"] = "no-cache"
    return resp

# ══════════════════════════════════════════════════════════════
# LOGIN (students)
# ══════════════════════════════════════════════════════════════
@app.route("/login", methods=["GET","POST"])
def login():
    if "email" in session: return redirect("/dashboard")
    if request.method == "POST":
        email      = request.form.get("email","").strip().lower()
        password   = request.form.get("password","")
        captcha_in = request.form.get("captcha","").strip()

        captcha_ans = session.pop("captcha_answer", None)
        try:
            if captcha_ans is None or int(captcha_in) != int(captcha_ans):
                flash("Invalid CAPTCHA.", "error"); return redirect("/login")
        except (ValueError, TypeError):
            flash("Invalid CAPTCHA.", "error"); return redirect("/login")

        conn = get_db(); cursor = conn.cursor()
        cursor.execute("SELECT password FROM students WHERE email=%s", (email,))
        row = cursor.fetchone(); cursor.close(); conn.close()

        if row and check_password_hash(row[0], password):
            session["email"] = email
            flash("Login successful!", "success")
            return redirect("/dashboard")
        flash("Invalid Email or Password.", "error")
        return redirect("/login")
    return render_template("login.html")

# ══════════════════════════════════════════════════════════════
# DASHBOARD (student sees own data + rank only)
# ══════════════════════════════════════════════════════════════
@app.route("/dashboard")
def dashboard():
    if "email" not in session:
        flash("Please login first.", "error")
        return redirect("/login")

    conn = get_db()
    cursor = conn.cursor(dictionary=True)

    cursor.execute("SELECT * FROM students WHERE email=%s", (session["email"],))
    student = cursor.fetchone()

    if not student:
        session.clear()
        return redirect("/login")

    cursor.execute(
        "SELECT exam_score, branch, rank_pos FROM results WHERE student_id=%s",
        (student["student_id"],)
    )
    rank_info = cursor.fetchone()

    # ✅ FIX: handle None safely
    if not rank_info:
        rank_info = {
            "exam_score": 0,
            "branch": "Not Assigned",
            "rank_pos": "-"
        }

    cursor.close()
    conn.close()

    return render_template("dashboard.html", student=student, rank_info=rank_info)

# ══════════════════════════════════════════════════════════════
# COURSES / BRANCH
# ══════════════════════════════════════════════════════════════
@app.route("/courses")
def courses():
    if "email" not in session: return redirect("/login")

    conn = get_db(); cursor = conn.cursor(dictionary=True)
    cursor.execute("SELECT twelfth FROM students WHERE email=%s", (session["email"],))
    srow = cursor.fetchone()

    cursor.execute("""
        SELECT r.exam_score, r.branch
        FROM results r
        JOIN students s ON r.student_id=s.student_id
        WHERE s.email=%s
    """, (session["email"],))
    rrow = cursor.fetchone()
    cursor.close(); conn.close()

    twelfth        = srow["twelfth"] if srow else 0
    current_branch = rrow["branch"]  if rrow else "Not Assigned"
    exam_done      = rrow is not None
    return render_template("courses.html",
        current_branch=current_branch, exam_done=exam_done, twelfth=twelfth,
        branch_rules=BRANCH_RULES)

@app.route("/change_branch", methods=["POST"])
def change_branch():
    if "email" not in session:
        return jsonify({"error": "Not logged in"}), 401
    data = request.get_json()
    if not data or "branch" not in data:
        return jsonify({"error": "Invalid request"}), 400
    req_branch = data["branch"]

    conn = get_db(); cursor = conn.cursor(dictionary=True)
    cursor.execute("""
        SELECT r.exam_score, s.twelfth
        FROM students s
        LEFT JOIN results r ON r.student_id=s.student_id
        WHERE s.email=%s
    """, (session["email"],))
    row = cursor.fetchone()

    if not row or row.get("exam_score") is None:
        cursor.close(); conn.close()
        return jsonify({"error": "Complete the entrance exam first."}), 403

    score   = row["exam_score"]
    twelfth = row["twelfth"] or 0
    eligible = False
    for ms, mt, bn in BRANCH_RULES:
        if bn == req_branch:
            if score >= ms and twelfth >= mt: eligible = True
            break

    if not eligible:
        best = allocate_branch(score, twelfth)
        cursor.close(); conn.close()
        return jsonify({"error": f"Not eligible for {req_branch}. Your score ({score}/15) "
                                 f"and 12th% ({twelfth}%) qualify you for: {best}"}), 403

    cursor.execute(
        "UPDATE results SET branch=%s WHERE student_id=(SELECT student_id FROM students WHERE email=%s)",
        (req_branch, session["email"])
    )
    conn.commit(); cursor.close(); conn.close()
    return jsonify({"message": f"Branch changed to {req_branch}!"})

# ══════════════════════════════════════════════════════════════
# HOSTEL
# ══════════════════════════════════════════════════════════════
@app.route("/hostel", methods=["GET","POST"])
def hostel():
    if "email" not in session: return redirect("/login")
    if request.method == "POST":
        ht = request.form.get("hostel_type","").strip()
        if not ht:
            flash("Please select a hostel option.", "error"); return redirect("/hostel")
        conn = get_db(); cursor = conn.cursor()
        cursor.execute("UPDATE students SET hostel=%s WHERE email=%s", (ht, session["email"]))
        conn.commit(); cursor.close(); conn.close()
        flash(f"Hostel '{ht}' saved!", "success"); return redirect("/transport")

    conn = get_db(); cursor = conn.cursor()
    cursor.execute("SELECT hostel FROM students WHERE email=%s", (session["email"],))
    row = cursor.fetchone(); cursor.close(); conn.close()
    return render_template("hostel.html", current_hostel=row[0] if row else None)

# ══════════════════════════════════════════════════════════════
# TRANSPORT
# ══════════════════════════════════════════════════════════════
@app.route("/transport", methods=["GET","POST"])
def transport():
    if "email" not in session: return redirect("/login")
    if request.method == "POST":
        tt = request.form.get("transport_type","").strip()
        if not tt:
            flash("Please select a transport option.", "error"); return redirect("/transport")
        conn = get_db(); cursor = conn.cursor()
        cursor.execute("UPDATE students SET transport=%s WHERE email=%s", (tt, session["email"]))
        conn.commit(); cursor.close(); conn.close()
        flash(f"Transport '{tt}' saved!", "success"); return redirect("/idcard")

    conn = get_db(); cursor = conn.cursor()
    cursor.execute("SELECT transport FROM students WHERE email=%s", (session["email"],))
    row = cursor.fetchone(); cursor.close(); conn.close()
    return render_template("transport.html", current_transport=row[0] if row else None)

# ══════════════════════════════════════════════════════════════
# EXAM SLOT
# ══════════════════════════════════════════════════════════════
@app.route("/exam_slot")
def exam_slot():
    if "email" not in session: return redirect("/login")
    return render_template("exam_slot.html", today=date_type.today().isoformat())

@app.route("/save_exam_slot", methods=["POST"])
def save_exam_slot():
    if "email" not in session: return redirect("/login")
    today_str = date_type.today().isoformat()
    ed = request.form.get("date","").strip()
    et = request.form.get("time","").strip()
    if not ed or not et:
        flash("Please select date and time.", "error")
        return render_template("exam_slot.html", today=today_str)
    try:
        if date_type.fromisoformat(ed) < date_type.today():
            flash("Past dates not allowed.", "error")
            return render_template("exam_slot.html", today=today_str)
    except ValueError:
        flash("Invalid date.", "error")
        return render_template("exam_slot.html", today=today_str)

    conn = get_db(); cursor = conn.cursor()
    cursor.execute("UPDATE students SET exam_date=%s, exam_time=%s WHERE email=%s",
                   (ed, et, session["email"]))
    conn.commit(); cursor.close(); conn.close()
    flash("Exam slot booked!", "success"); return redirect("/admit_card")

# ══════════════════════════════════════════════════════════════
# ADMIT CARD
# ══════════════════════════════════════════════════════════════
@app.route("/admit_card")
def admit_card():
    if "email" not in session: return redirect("/login")
    conn = get_db(); cursor = conn.cursor(dictionary=True)
    cursor.execute(
        "SELECT name,email,phone,exam_date,exam_time,student_id FROM students WHERE email=%s",
        (session["email"],))
    student = cursor.fetchone(); cursor.close(); conn.close()
    if not student or not student.get("exam_date"):
        flash("Please book an exam slot first.", "error"); return redirect("/exam_slot")
    return render_template("admit_card.html", student=student)

# ══════════════════════════════════════════════════════════════
# EXAM
# ══════════════════════════════════════════════════════════════
@app.route("/exam")
def exam():
    if "email" not in session: return redirect("/login")
    conn = get_db(); cursor = conn.cursor(dictionary=True)
    cursor.execute("SELECT student_id,exam_date FROM students WHERE email=%s", (session["email"],))
    st = cursor.fetchone()
    if not st or not st.get("exam_date"):
        cursor.close(); conn.close()
        flash("Book an exam slot first.", "error"); return redirect("/exam_slot")

    cursor.execute("SELECT result_id FROM results WHERE student_id=%s", (st["student_id"],))
    already = cursor.fetchone()
    if already:
        cursor.close(); conn.close()
        flash("You have already completed the exam.", "error"); return redirect("/dashboard")

    cursor2 = conn.cursor()
    cursor2.execute("SELECT * FROM questions ORDER BY RAND() LIMIT 20")
    questions = cursor2.fetchall()
    cursor.close(); cursor2.close(); conn.close()

    session["exam_qids"]       = [str(q[0]) for q in questions]
    session["exam_student_id"] = st["student_id"]
    session.modified = True
    return render_template("exam.html", questions=questions)

# ══════════════════════════════════════════════════════════════
# SUBMIT EXAM → saves to results → recalculates ranks
# ══════════════════════════════════════════════════════════════
@app.route("/submit_exam", methods=["POST"])
def submit_exam():
    if "email" not in session: return redirect("/login")

    shown_qids = session.get("exam_qids", [])
    student_id = session.get("exam_student_id")

    conn = get_db(); cursor = conn.cursor(dictionary=True)
    cursor.execute("SELECT twelfth,exam_date,exam_time FROM students WHERE email=%s",
                   (session["email"],))
    srow = cursor.fetchone()
    twelfth   = float(srow["twelfth"])   if srow and srow["twelfth"]   else 0
    exam_date = srow["exam_date"]         if srow else None
    exam_time = srow["exam_time"]         if srow else None

    # Block re-submission
    cursor.execute("SELECT result_id FROM results WHERE student_id=%s", (student_id,))
    if cursor.fetchone():
        cursor.close(); conn.close()
        flash("Exam already submitted.", "error"); return redirect("/dashboard")

    # Score calculation
    cursor2 = conn.cursor()
    if shown_qids:
        fmt = ",".join(["%s"]*len(shown_qids))
        cursor2.execute(f"SELECT id,answer FROM questions WHERE id IN ({fmt})", shown_qids)
    else:
        cursor2.execute("SELECT id,answer FROM questions")
    questions = cursor2.fetchall()
    cursor.close(); cursor2.close()

    score = 0
    total = len(questions)
    for q in questions:
        qid      = str(q[0])
        correct  = str(q[1]).strip().lower()
        submitted = request.form.get(qid,"").strip().lower()
        if submitted and submitted == correct:
            score += 1

    branch = allocate_branch(score, twelfth)

    # Save to results table (Foreign Key → students)
    cursor3 = conn.cursor()
    cursor3.execute("""
        INSERT INTO results (student_id, exam_score, branch, exam_date, exam_time)
        VALUES (%s,%s,%s,%s,%s)
    """, (student_id, score, branch, exam_date, exam_time))
    conn.commit(); cursor3.close(); conn.close()

    # Recalculate all ranks
    recalc_ranks()

    session.pop("exam_qids", None)
    session.pop("exam_student_id", None)
    return render_template("result.html", score=score, total=total,
                           branch=branch, twelfth=twelfth)

# ══════════════════════════════════════════════════════════════
# ID CARD
# ══════════════════════════════════════════════════════════════
@app.route("/idcard")
def idcard():
    if "email" not in session: return redirect("/login")
    conn = get_db(); cursor = conn.cursor(dictionary=True)
    cursor.execute(
        "SELECT student_id,name,email,phone,hostel,transport FROM students WHERE email=%s",
        (session["email"],))
    student = cursor.fetchone()
    rrow = None
    if student:
        cursor.execute("""
            SELECT r.exam_score, r.branch, r.rank_pos
            FROM results r WHERE r.student_id=%s
        """, (student["student_id"],))
        rrow = cursor.fetchone()
    cursor.close(); conn.close()
    if not student:
        flash("Student not found.", "error"); return redirect("/dashboard")
    return render_template("idcard.html", student=student, rrow=rrow)

# ══════════════════════════════════════════════════════════════
# GUIDELINES / HELPDESK / LOGOUT
# ══════════════════════════════════════════════════════════════
@app.route("/guidelines")
def guidelines():
    if "email" not in session: return redirect("/login")
    return render_template("guidelines.html")

@app.route("/helpdesk", methods=["GET","POST"])
def helpdesk():
    if "email" not in session: return redirect("/login")
    if request.method == "POST":
        name    = request.form.get("name","").strip()
        email   = request.form.get("email","").strip()
        subject = request.form.get("subject","General Query").strip()
        query   = request.form.get("query","").strip()
        if not name or not email or not query:
            flash("Please fill all fields.", "error"); return redirect("/helpdesk")
        conn = get_db(); cursor = conn.cursor()
        cursor.execute(
            "INSERT INTO helpdesk_queries (name,email,subject,query) VALUES (%s,%s,%s,%s)",
            (name,email,subject,query))
        conn.commit(); cursor.close(); conn.close()
        flash("Query submitted! We'll respond within 48 hours.", "success")
        return redirect("/helpdesk")

    conn = get_db(); cursor = conn.cursor()
    cursor.execute("SELECT name,email FROM students WHERE email=%s", (session["email"],))
    row = cursor.fetchone(); cursor.close(); conn.close()
    prefill = {"name": row[0], "email": row[1]} if row else {}
    return render_template("helpdesk.html", prefill=prefill)

@app.route("/logout")
def logout():
    session.clear()
    flash("Logged out successfully.", "success"); return redirect("/")

# ══════════════════════════════════════════════════════════════
# ADMIN LOGIN
# ══════════════════════════════════════════════════════════════
@app.route("/admin_login", methods=["GET","POST"])
def admin_login():
    if "admin" in session: return redirect("/admin_dashboard")
    if request.method == "POST":
        username = request.form.get("username","").strip()
        password = request.form.get("password","")

        # Admin credentials are supplied through environment variables.
        # Store only a Werkzeug password hash in ADMIN_PASSWORD_HASH.
        admin_username = os.getenv("ADMIN_USERNAME", "")
        admin_password_hash = os.getenv("ADMIN_PASSWORD_HASH", "")
        if (admin_username and admin_password_hash
                and username == admin_username
                and check_password_hash(admin_password_hash, password)):
            session["admin"] = username
            flash("Admin login successful!", "success")
            return redirect("/admin_dashboard")

        flash("Invalid admin credentials.", "error")
        return redirect("/admin_login")
    return render_template("admin_login.html")

@app.route("/admin_logout")
def admin_logout():
    session.pop("admin", None)
    flash("Admin logged out.", "success"); return redirect("/admin_login")

# ══════════════════════════════════════════════════════════════
# ADMIN DASHBOARD — with 3 charts data
# ══════════════════════════════════════════════════════════════
@app.route("/admin_dashboard")
def admin_dashboard():
    if "admin" not in session:
        flash("Admin login required.", "error"); return redirect("/admin_login")

    conn = get_db(); cursor = conn.cursor(dictionary=True)

    # KPI cards
    cursor.execute("SELECT COUNT(*) AS total FROM students")
    total_students = cursor.fetchone()["total"]

    cursor.execute("SELECT MAX(exam_score) AS top FROM results")
    top_score = cursor.fetchone()["top"] or 0

    cursor.execute("""
        SELECT s.name AS topper_name, r.exam_score
        FROM results r JOIN students s ON r.student_id=s.student_id
        WHERE r.rank_pos=1
    """)
    topper = cursor.fetchone()

    # Full ranked table: S.No, Name, Marks, Date, Slot, Course, Rank
    cursor.execute("""
        SELECT
            r.rank_pos,
            s.name,
            r.exam_score,
            r.exam_date,
            r.exam_time,
            r.branch,
            s.student_id
        FROM results r
        JOIN students s ON r.student_id=s.student_id
        ORDER BY r.rank_pos ASC
    """)
    ranked_students = cursor.fetchall()

    # ── CHART 1: Pie — course allocation ──────────────────────
    cursor.execute("SELECT branch, COUNT(*) AS cnt FROM results GROUP BY branch ORDER BY cnt DESC")
    branch_data = cursor.fetchall()

    # ── CHART 2: Bar — slot distribution ──────────────────────
    cursor.execute("""
        SELECT exam_time, COUNT(*) AS cnt
        FROM results
        GROUP BY exam_time
        ORDER BY FIELD(exam_time,'9:00 AM','11:00 AM','2:00 PM','4:00 PM')
    """)
    slot_data = cursor.fetchall()

    # ── CHART 3: Scatter — marks vs rank ──────────────────────
    cursor.execute("SELECT exam_score, rank_pos FROM results ORDER BY rank_pos ASC")
    scatter_data = cursor.fetchall()

    # Total exams given (for KPI)
    cursor.execute("SELECT COUNT(*) AS cnt FROM results")
    total_exams = cursor.fetchone()["cnt"]

    cursor.close(); conn.close()

    return render_template("admin_dashboard.html",
        total_students=total_students,
        total_exams=total_exams,
        top_score=top_score,
        topper=topper,
        ranked_students=ranked_students,
        branch_data=branch_data,
        slot_data=slot_data,
        scatter_data=scatter_data,
    )

# ══════════════════════════════════════════════════════════════
# ADMIN API — export JSON for PDF generation
# ══════════════════════════════════════════════════════════════
@app.route("/admin/export_data")
def export_data():
    if "admin" not in session:
        return jsonify({"error": "Unauthorized"}), 401
    conn = get_db(); cursor = conn.cursor(dictionary=True)
    cursor.execute("""
        SELECT r.rank_pos, s.name, r.exam_score, r.exam_date, r.exam_time, r.branch
        FROM results r JOIN students s ON r.student_id=s.student_id
        ORDER BY r.rank_pos ASC
    """)
    rows = cursor.fetchall()
    cursor.close(); conn.close()
    for r in rows:
        if r.get("exam_date"):
            r["exam_date"] = str(r["exam_date"])
    return jsonify(rows)

# ══════════════════════════════════════════════════════════════
# DB CHECK (debug utility)
# ══════════════════════════════════════════════════════════════
@app.route("/dbcheck")
def dbcheck():
    try:
        conn = get_db(); cursor = conn.cursor()
        cursor.execute("SELECT COUNT(*) FROM students"); sc = cursor.fetchone()[0]
        cursor.execute("SELECT COUNT(*) FROM questions"); qc = cursor.fetchone()[0]
        cursor.execute("SELECT COUNT(*) FROM results");   rc = cursor.fetchone()[0]
        cursor.execute("SELECT COUNT(*) FROM admin");     ac = cursor.fetchone()[0]
        cursor.close(); conn.close()
        def st(n): return "✅ Has data" if n>0 else "⚠️ Empty"
        return f"""<html><body style="font-family:Arial;padding:40px;background:#f0f4f8;">
        <h2 style="color:#002147;">✅ DB Connected Successfully</h2>
        <table border="1" cellpadding="12" style="border-collapse:collapse;background:#fff;border-radius:8px;">
        <tr style="background:#002147;color:#fff;"><th>Table</th><th>Rows</th><th>Status</th></tr>
        <tr><td>students</td><td>{sc}</td><td>{st(sc)}</td></tr>
        <tr><td>questions</td><td>{qc}</td><td>{st(qc)}</td></tr>
        <tr><td>results</td><td>{rc}</td><td>{st(rc)}</td></tr>
        <tr><td>admin</td><td>{ac}</td><td>{st(ac)}</td></tr>
        </table><br>
        <a href="/" style="color:#002147;font-weight:600;">← Home</a> &nbsp;
        <a href="/admin_login" style="color:#002147;font-weight:600;">Admin Login →</a>
        </body></html>"""
    except Exception as e:
        return f"<h2 style='color:red;padding:40px;'>❌ DB FAILED: {e}</h2>"

# ══════════════════════════════════════════════════════════════
if __name__ == "__main__":
    app.run(debug=os.getenv("FLASK_DEBUG", "false").lower() == "true", host="127.0.0.1", port=5000)
