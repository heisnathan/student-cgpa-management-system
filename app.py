import os, io, csv, sqlite3
from functools import wraps
from flask import Flask, request, redirect, url_for, session, flash, render_template, send_file, abort
from werkzeug.security import generate_password_hash, check_password_hash

APP_DIR=os.path.dirname(os.path.abspath(__file__))
DB=os.path.join(APP_DIR,"cgpa_system.db")
app=Flask(__name__)
app.secret_key=os.environ.get("SECRET_KEY","change-this-secret-before-deployment")

FACTORS=["Study habits","Lecture attendance","Time management","Financial status","Learning environment and facilities","Peer influence","Social media usage"]

def db():
    c=sqlite3.connect(DB); c.row_factory=sqlite3.Row
    return c

def init_db():
    with db() as c:
        c.executescript("""
        CREATE TABLE IF NOT EXISTS admins(id INTEGER PRIMARY KEY, username TEXT UNIQUE NOT NULL, password_hash TEXT NOT NULL);
        CREATE TABLE IF NOT EXISTS students(id INTEGER PRIMARY KEY, matric_no TEXT UNIQUE NOT NULL, full_name TEXT NOT NULL, level TEXT NOT NULL, department TEXT NOT NULL DEFAULT '', created_at TEXT DEFAULT CURRENT_TIMESTAMP);
        CREATE TABLE IF NOT EXISTS courses(id INTEGER PRIMARY KEY, student_id INTEGER NOT NULL REFERENCES students(id) ON DELETE CASCADE, session TEXT NOT NULL, semester TEXT NOT NULL, course_code TEXT NOT NULL, credit_units INTEGER NOT NULL, grade_point REAL NOT NULL);
        CREATE TABLE IF NOT EXISTS surveys(id INTEGER PRIMARY KEY, level TEXT NOT NULL, study INTEGER NOT NULL, attendance INTEGER NOT NULL, time_mgmt INTEGER NOT NULL, finance INTEGER NOT NULL, facilities INTEGER NOT NULL, peers INTEGER NOT NULL, social_media INTEGER NOT NULL, created_at TEXT DEFAULT CURRENT_TIMESTAMP);
        """)
        c.execute("PRAGMA foreign_keys=ON")
        if not c.execute("SELECT id FROM admins LIMIT 1").fetchone():
            c.execute("INSERT INTO admins(username,password_hash) VALUES(?,?)",("admin",generate_password_hash("ChangeMe123!")))

def login_required(f):
    @wraps(f)
    def w(*a,**k):
        if not session.get("admin"): return redirect(url_for("login"))
        return f(*a,**k)
    return w

@app.route("/")
def home():
    with db() as c:
        students=c.execute("SELECT COUNT(*) n FROM students").fetchone()["n"]
        surveys=c.execute("SELECT COUNT(*) n FROM surveys").fetchone()["n"]
        course_count=c.execute("SELECT COUNT(*) n FROM courses").fetchone()["n"]
        means={}
        for col,label in [("study","Study habits"),("attendance","Lecture attendance"),("time_mgmt","Time management"),("finance","Financial status"),("facilities","Learning facilities"),("peers","Peer influence"),("social_media","Social media")]:
            row=c.execute(f"SELECT AVG({col}) a FROM surveys").fetchone()
            means[label]=round(row["a"],2) if row["a"] is not None else None
    return render_template("home.html",students=students,surveys=surveys,course_count=course_count,means=means)

@app.route("/login",methods=["GET","POST"])
def login():
    if request.method=="POST":
        with db() as c: a=c.execute("SELECT * FROM admins WHERE username=?",(request.form["username"],)).fetchone()
        if a and check_password_hash(a["password_hash"],request.form["password"]):
            session["admin"]=a["username"]; return redirect(url_for("admin"))
        flash("Invalid username or password.")
    return render_template("login.html")

@app.route("/logout")
def logout():
    session.clear(); return redirect(url_for("home"))

@app.route("/admin")
@login_required
def admin():
    with db() as c:
        students=c.execute("SELECT * FROM students ORDER BY created_at DESC").fetchall()
    return render_template("admin.html",students=students)

@app.route("/students/add",methods=["POST"])
@login_required
def add_student():
    try:
        with db() as c:
            c.execute("INSERT INTO students(matric_no,full_name,level,department) VALUES(?,?,?,?)",
              (request.form["matric_no"].strip(),request.form["full_name"].strip(),request.form["level"],request.form.get("department","").strip()))
        flash("Student record saved.")
    except sqlite3.IntegrityError: flash("That matriculation number already exists.")
    return redirect(url_for("admin"))

@app.route("/students/<int:sid>")
@login_required
def student(sid):
    with db() as c:
        s=c.execute("SELECT * FROM students WHERE id=?",(sid,)).fetchone()
        if not s: abort(404)
        courses=c.execute("SELECT * FROM courses WHERE student_id=? ORDER BY session,semester,course_code",(sid,)).fetchall()
    total_units=sum(x["credit_units"] for x in courses)
    cgpa=sum(x["credit_units"]*x["grade_point"] for x in courses)/total_units if total_units else None
    return render_template("student.html",s=s,courses=courses,cgpa=cgpa)

@app.route("/students/<int:sid>/courses",methods=["POST"])
@login_required
def add_course(sid):
    with db() as c:
        if not c.execute("SELECT id FROM students WHERE id=?",(sid,)).fetchone(): abort(404)
        units=int(request.form["credit_units"]); gp=float(request.form["grade_point"])
        if units<1 or units>20 or gp<0 or gp>5: abort(400)
        c.execute("INSERT INTO courses(student_id,session,semester,course_code,credit_units,grade_point) VALUES(?,?,?,?,?,?)",
         (sid,request.form["session"],request.form["semester"],request.form["course_code"].upper(),units,gp))
    flash("Course result saved."); return redirect(url_for("student",sid=sid))

@app.route("/survey",methods=["GET","POST"])
def survey():
    if request.method=="POST":
        vals=[int(request.form[k]) for k in ["study","attendance","time_mgmt","finance","facilities","peers","social_media"]]
        if any(v<1 or v>5 for v in vals): abort(400)
        with db() as c:
            c.execute("INSERT INTO surveys(level,study,attendance,time_mgmt,finance,facilities,peers,social_media) VALUES(?,?,?,?,?,?,?,?)",
             (request.form["level"],*vals))
        flash("Thank you. Your anonymous response was saved."); return redirect(url_for("survey"))
    return render_template("survey.html",factors=FACTORS)

@app.route("/reports/surveys.csv")
@login_required
def survey_csv():
    with db() as c: rows=c.execute("SELECT id,level,study,attendance,time_mgmt,finance,facilities,peers,social_media,created_at FROM surveys ORDER BY id").fetchall()
    out=io.StringIO(); w=csv.writer(out); w.writerow(rows[0].keys() if rows else ["id","level","study","attendance","time_mgmt","finance","facilities","peers","social_media","created_at"])
    for r in rows: w.writerow(list(r))
    mem=io.BytesIO(out.getvalue().encode("utf-8-sig")); mem.seek(0)
    return send_file(mem,mimetype="text/csv",as_attachment=True,download_name="survey_responses.csv")

@app.route("/reports/students.csv")
@login_required
def students_csv():
    with db() as c:
        rows=c.execute("""SELECT s.matric_no,s.full_name,s.level,s.department,
        CASE WHEN SUM(c.credit_units)>0 THEN ROUND(SUM(c.credit_units*c.grade_point)*1.0/SUM(c.credit_units),2) ELSE NULL END cgpa
        FROM students s LEFT JOIN courses c ON s.id=c.student_id GROUP BY s.id ORDER BY s.matric_no""").fetchall()
    out=io.StringIO(); w=csv.writer(out); w.writerow(["Matric No","Full Name","Level","Department","CGPA"])
    for r in rows: w.writerow(list(r))
    mem=io.BytesIO(out.getvalue().encode("utf-8-sig")); mem.seek(0)
    return send_file(mem,mimetype="text/csv",as_attachment=True,download_name="student_cgpa_report.csv")

@app.route("/admin/password",methods=["GET","POST"])
@login_required
def password():
    if request.method=="POST":
        old=request.form["old"]; new=request.form["new"]
        with db() as c:
            a=c.execute("SELECT * FROM admins WHERE username=?",(session["admin"],)).fetchone()
            if not check_password_hash(a["password_hash"],old) or len(new)<10:
                flash("Current password is incorrect or new password is shorter than 10 characters.")
            else:
                c.execute("UPDATE admins SET password_hash=? WHERE id=?",(generate_password_hash(new),a["id"]))
                flash("Password updated.")
    return render_template("password.html")

if __name__=="__main__":
    init_db()
    app.run(debug=False,host="127.0.0.1",port=5000)
