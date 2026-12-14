"""
Job & Placement Management Portal
Flask + MySQL backend
"""
from functools import wraps
from datetime import date

import mysql.connector
from flask import (
    Flask, render_template, request, redirect,
    url_for, session, flash, g
)
from werkzeug.security import generate_password_hash, check_password_hash

from config import Config

app = Flask(__name__)
app.config.from_object(Config)


# ======================================================================
# DATABASE HELPERS
# ======================================================================
def get_db():
    """Open a new MySQL connection for this request if one doesn't exist."""
    if "db" not in g:
        g.db = mysql.connector.connect(
            host=app.config["MYSQL_HOST"],
            user=app.config["MYSQL_USER"],
            password=app.config["MYSQL_PASSWORD"],
            database=app.config["MYSQL_DB"],
            port=app.config["MYSQL_PORT"],
        )
    return g.db


@app.teardown_appcontext
def close_db(exception=None):
    db = g.pop("db", None)
    if db is not None:
        db.close()


def query_db(sql, params=None, fetchone=False, commit=False):
    """Run a SQL query and return dict rows."""
    conn = get_db()
    cursor = conn.cursor(dictionary=True)
    cursor.execute(sql, params or ())
    result = None
    if commit:
        conn.commit()
        result = cursor.lastrowid
    else:
        result = cursor.fetchone() if fetchone else cursor.fetchall()
    cursor.close()
    return result


# ======================================================================
# AUTH HELPERS
# ======================================================================
def login_required(role=None):
    """Decorator to require login, optionally restricted to a role."""
    def decorator(view_func):
        @wraps(view_func)
        def wrapped(*args, **kwargs):
            if "user_id" not in session:
                flash("Please log in to continue.", "warning")
                return redirect(url_for("login"))
            if role and session.get("role") != role:
                flash("You don't have access to that page.", "danger")
                return redirect(url_for("index"))
            return view_func(*args, **kwargs)
        return wrapped
    return decorator


@app.context_processor
def inject_user():
    return {
        "current_user": {
            "id": session.get("user_id"),
            "name": session.get("name"),
            "role": session.get("role"),
        }
    }


# ======================================================================
# PUBLIC ROUTES
# ======================================================================
@app.route("/")
def index():
    jobs = query_db(
        """SELECT j.id, j.title, j.location, j.package_lpa, j.job_type,
                  j.deadline, c.name AS company_name
           FROM jobs j JOIN companies c ON j.company_id = c.id
           WHERE j.status = 'open'
           ORDER BY j.created_at DESC LIMIT 6"""
    )
    stats = {
        "jobs": query_db("SELECT COUNT(*) AS c FROM jobs WHERE status='open'", fetchone=True)["c"],
        "companies": query_db("SELECT COUNT(*) AS c FROM companies", fetchone=True)["c"],
        "students": query_db("SELECT COUNT(*) AS c FROM users WHERE role='student'", fetchone=True)["c"],
        "placed": query_db("SELECT COUNT(*) AS c FROM student_profiles WHERE is_placed=TRUE", fetchone=True)["c"],
    }
    return render_template("index.html", jobs=jobs, stats=stats)


@app.route("/register", methods=["GET", "POST"])
def register():
    if request.method == "POST":
        name = request.form["name"].strip()
        email = request.form["email"].strip().lower()
        password = request.form["password"]
        roll_no = request.form["roll_no"].strip()
        branch = request.form["branch"].strip()
        batch_year = request.form["batch_year"]
        cgpa = request.form.get("cgpa") or 0

        existing = query_db("SELECT id FROM users WHERE email = %s", (email,), fetchone=True)
        if existing:
            flash("An account with that email already exists.", "danger")
            return redirect(url_for("register"))

        pw_hash = generate_password_hash(password)
        user_id = query_db(
            "INSERT INTO users (name, email, password_hash, role) VALUES (%s,%s,%s,'student')",
            (name, email, pw_hash), commit=True
        )
        query_db(
            """INSERT INTO student_profiles (user_id, roll_no, branch, batch_year, cgpa)
               VALUES (%s,%s,%s,%s,%s)""",
            (user_id, roll_no, branch, batch_year, cgpa), commit=True
        )
        flash("Registration successful! Please log in.", "success")
        return redirect(url_for("login"))

    return render_template("register.html")


@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        email = request.form["email"].strip().lower()
        password = request.form["password"]

        user = query_db("SELECT * FROM users WHERE email = %s", (email,), fetchone=True)
        if user and check_password_hash(user["password_hash"], password):
            session["user_id"] = user["id"]
            session["name"] = user["name"]
            session["role"] = user["role"]
            flash(f"Welcome back, {user['name']}!", "success")
            if user["role"] == "admin":
                return redirect(url_for("admin_dashboard"))
            return redirect(url_for("student_dashboard"))

        flash("Invalid email or password.", "danger")
    return render_template("login.html")


@app.route("/logout")
def logout():
    session.clear()
    flash("You have been logged out.", "info")
    return redirect(url_for("index"))


@app.route("/jobs")
def jobs_list():
    search = request.args.get("q", "").strip()
    if search:
        like = f"%{search}%"
        jobs = query_db(
            """SELECT j.*, c.name AS company_name FROM jobs j
               JOIN companies c ON j.company_id = c.id
               WHERE j.status='open' AND (j.title LIKE %s OR c.name LIKE %s OR j.location LIKE %s)
               ORDER BY j.created_at DESC""",
            (like, like, like)
        )
    else:
        jobs = query_db(
            """SELECT j.*, c.name AS company_name FROM jobs j
               JOIN companies c ON j.company_id = c.id
               WHERE j.status='open' ORDER BY j.created_at DESC"""
        )
    return render_template("jobs.html", jobs=jobs, search=search)


@app.route("/jobs/<int:job_id>")
def job_detail(job_id):
    job = query_db(
        """SELECT j.*, c.name AS company_name, c.description AS company_desc, c.website
           FROM jobs j JOIN companies c ON j.company_id = c.id WHERE j.id = %s""",
        (job_id,), fetchone=True
    )
    if not job:
        flash("Job not found.", "danger")
        return redirect(url_for("jobs_list"))

    already_applied = False
    if session.get("role") == "student":
        already_applied = bool(query_db(
            "SELECT id FROM applications WHERE job_id=%s AND student_id=%s",
            (job_id, session["user_id"]), fetchone=True
        ))
    return render_template("job_detail.html", job=job, already_applied=already_applied)


# ======================================================================
# STUDENT ROUTES
# ======================================================================
@app.route("/student/dashboard")
@login_required(role="student")
def student_dashboard():
    profile = query_db(
        "SELECT * FROM student_profiles WHERE user_id = %s",
        (session["user_id"],), fetchone=True
    )
    applications = query_db(
        """SELECT a.id, a.status, a.applied_at, j.title, c.name AS company_name
           FROM applications a
           JOIN jobs j ON a.job_id = j.id
           JOIN companies c ON j.company_id = c.id
           WHERE a.student_id = %s ORDER BY a.applied_at DESC""",
        (session["user_id"],)
    )
    return render_template("student_dashboard.html", profile=profile, applications=applications)


@app.route("/student/profile", methods=["GET", "POST"])
@login_required(role="student")
def student_profile():
    if request.method == "POST":
        query_db(
            """UPDATE student_profiles SET branch=%s, batch_year=%s, cgpa=%s,
               phone=%s, skills=%s, resume_link=%s WHERE user_id=%s""",
            (request.form["branch"], request.form["batch_year"], request.form["cgpa"],
             request.form["phone"], request.form["skills"], request.form["resume_link"],
             session["user_id"]),
            commit=True
        )
        flash("Profile updated.", "success")
        return redirect(url_for("student_profile"))

    profile = query_db(
        """SELECT u.name, u.email, sp.* FROM users u
           JOIN student_profiles sp ON u.id = sp.user_id WHERE u.id = %s""",
        (session["user_id"],), fetchone=True
    )
    return render_template("student_profile.html", profile=profile)


@app.route("/jobs/<int:job_id>/apply", methods=["POST"])
@login_required(role="student")
def apply_job(job_id):
    job = query_db("SELECT * FROM jobs WHERE id=%s AND status='open'", (job_id,), fetchone=True)
    if not job:
        flash("This job is no longer accepting applications.", "danger")
        return redirect(url_for("jobs_list"))

    profile = query_db(
        "SELECT cgpa FROM student_profiles WHERE user_id=%s", (session["user_id"],), fetchone=True
    )
    if profile and job["min_cgpa"] and float(profile["cgpa"] or 0) < float(job["min_cgpa"]):
        flash(f"You need a minimum CGPA of {job['min_cgpa']} to apply for this role.", "warning")
        return redirect(url_for("job_detail", job_id=job_id))

    existing = query_db(
        "SELECT id FROM applications WHERE job_id=%s AND student_id=%s",
        (job_id, session["user_id"]), fetchone=True
    )
    if existing:
        flash("You have already applied to this job.", "info")
    else:
        query_db(
            "INSERT INTO applications (job_id, student_id) VALUES (%s,%s)",
            (job_id, session["user_id"]), commit=True
        )
        flash("Application submitted successfully!", "success")
    return redirect(url_for("job_detail", job_id=job_id))


@app.route("/student/applications")
@login_required(role="student")
def student_applications():
    applications = query_db(
        """SELECT a.id, a.status, a.applied_at, j.id AS job_id, j.title,
                  c.name AS company_name
           FROM applications a
           JOIN jobs j ON a.job_id = j.id
           JOIN companies c ON j.company_id = c.id
           WHERE a.student_id = %s ORDER BY a.applied_at DESC""",
        (session["user_id"],)
    )
    return render_template("student_applications.html", applications=applications)


# ======================================================================
# ADMIN ROUTES
# ======================================================================
@app.route("/admin/dashboard")
@login_required(role="admin")
def admin_dashboard():
    stats = {
        "jobs": query_db("SELECT COUNT(*) AS c FROM jobs", fetchone=True)["c"],
        "open_jobs": query_db("SELECT COUNT(*) AS c FROM jobs WHERE status='open'", fetchone=True)["c"],
        "students": query_db("SELECT COUNT(*) AS c FROM users WHERE role='student'", fetchone=True)["c"],
        "applications": query_db("SELECT COUNT(*) AS c FROM applications", fetchone=True)["c"],
        "placed": query_db("SELECT COUNT(*) AS c FROM student_profiles WHERE is_placed=TRUE", fetchone=True)["c"],
    }
    recent_apps = query_db(
        """SELECT a.id, a.status, a.applied_at, u.name AS student_name, j.title
           FROM applications a
           JOIN users u ON a.student_id = u.id
           JOIN jobs j ON a.job_id = j.id
           ORDER BY a.applied_at DESC LIMIT 8"""
    )
    return render_template("admin_dashboard.html", stats=stats, recent_apps=recent_apps)


@app.route("/admin/jobs")
@login_required(role="admin")
def admin_jobs():
    jobs = query_db(
        """SELECT j.*, c.name AS company_name,
                  (SELECT COUNT(*) FROM applications a WHERE a.job_id = j.id) AS applicant_count
           FROM jobs j JOIN companies c ON j.company_id = c.id
           ORDER BY j.created_at DESC"""
    )
    return render_template("admin_jobs.html", jobs=jobs)


@app.route("/admin/jobs/new", methods=["GET", "POST"])
@login_required(role="admin")
def admin_job_new():
    companies = query_db("SELECT * FROM companies ORDER BY name")
    if request.method == "POST":
        query_db(
            """INSERT INTO jobs (company_id, title, description, eligibility_criteria,
               min_cgpa, package_lpa, location, job_type, deadline, posted_by)
               VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s)""",
            (request.form["company_id"], request.form["title"], request.form["description"],
             request.form["eligibility_criteria"], request.form["min_cgpa"],
             request.form["package_lpa"], request.form["location"], request.form["job_type"],
             request.form["deadline"], session["user_id"]),
            commit=True
        )
        flash("Job posted successfully.", "success")
        return redirect(url_for("admin_jobs"))
    return render_template("admin_job_form.html", companies=companies, job=None)


@app.route("/admin/jobs/<int:job_id>/edit", methods=["GET", "POST"])
@login_required(role="admin")
def admin_job_edit(job_id):
    companies = query_db("SELECT * FROM companies ORDER BY name")
    if request.method == "POST":
        query_db(
            """UPDATE jobs SET company_id=%s, title=%s, description=%s, eligibility_criteria=%s,
               min_cgpa=%s, package_lpa=%s, location=%s, job_type=%s, deadline=%s, status=%s
               WHERE id=%s""",
            (request.form["company_id"], request.form["title"], request.form["description"],
             request.form["eligibility_criteria"], request.form["min_cgpa"],
             request.form["package_lpa"], request.form["location"], request.form["job_type"],
             request.form["deadline"], request.form["status"], job_id),
            commit=True
        )
        flash("Job updated.", "success")
        return redirect(url_for("admin_jobs"))

    job = query_db("SELECT * FROM jobs WHERE id = %s", (job_id,), fetchone=True)
    return render_template("admin_job_form.html", companies=companies, job=job)


@app.route("/admin/jobs/<int:job_id>/delete", methods=["POST"])
@login_required(role="admin")
def admin_job_delete(job_id):
    query_db("DELETE FROM jobs WHERE id = %s", (job_id,), commit=True)
    flash("Job deleted.", "info")
    return redirect(url_for("admin_jobs"))


@app.route("/admin/jobs/<int:job_id>/applicants")
@login_required(role="admin")
def admin_job_applicants(job_id):
    job = query_db("SELECT * FROM jobs WHERE id = %s", (job_id,), fetchone=True)
    applicants = query_db(
        """SELECT a.id AS application_id, a.status, a.applied_at,
                  u.name, u.email, sp.roll_no, sp.branch, sp.cgpa, sp.resume_link
           FROM applications a
           JOIN users u ON a.student_id = u.id
           LEFT JOIN student_profiles sp ON sp.user_id = u.id
           WHERE a.job_id = %s ORDER BY a.applied_at""",
        (job_id,)
    )
    return render_template("admin_applicants.html", job=job, applicants=applicants)


@app.route("/admin/applications/<int:application_id>/status", methods=["POST"])
@login_required(role="admin")
def admin_update_status(application_id):
    new_status = request.form["status"]
    query_db(
        "UPDATE applications SET status = %s WHERE id = %s",
        (new_status, application_id), commit=True
    )
    if new_status == "Selected":
        app_row = query_db(
            "SELECT student_id FROM applications WHERE id = %s", (application_id,), fetchone=True
        )
        query_db(
            "UPDATE student_profiles SET is_placed = TRUE WHERE user_id = %s",
            (app_row["student_id"],), commit=True
        )
    flash("Application status updated.", "success")
    return redirect(request.referrer or url_for("admin_dashboard"))


@app.route("/admin/companies")
@login_required(role="admin")
def admin_companies():
    companies = query_db(
        """SELECT c.*, (SELECT COUNT(*) FROM jobs j WHERE j.company_id = c.id) AS job_count
           FROM companies c ORDER BY c.name"""
    )
    return render_template("admin_companies.html", companies=companies)


@app.route("/admin/companies/new", methods=["GET", "POST"])
@login_required(role="admin")
def admin_company_new():
    if request.method == "POST":
        query_db(
            "INSERT INTO companies (name, website, description) VALUES (%s,%s,%s)",
            (request.form["name"], request.form["website"], request.form["description"]),
            commit=True
        )
        flash("Company added.", "success")
        return redirect(url_for("admin_companies"))
    return render_template("admin_company_form.html")


@app.route("/admin/students")
@login_required(role="admin")
def admin_students():
    students = query_db(
        """SELECT u.id, u.name, u.email, sp.roll_no, sp.branch, sp.cgpa, sp.is_placed
           FROM users u JOIN student_profiles sp ON u.id = sp.user_id
           WHERE u.role='student' ORDER BY u.name"""
    )
    return render_template("admin_students.html", students=students)


if __name__ == "__main__":
    app.run(debug=True)
