# Job & Placement Management Portal

A full-stack placement management system built with **Flask**, **MySQL**,
and vanilla **HTML/CSS/JavaScript** — ideal as a final-year academic project.

## Features

**Students**
- Register / login with a secure, hashed password
- Browse and search open job postings
- View full job details and eligibility criteria (CGPA cut-off)
- Apply to jobs in one click
- Track application status (Applied → Shortlisted → Interview → Selected/Rejected)
- Maintain a personal profile (branch, CGPA, skills, resume link)

**Placement Officer (Admin)**
- Dashboard with live stats (open jobs, students, applications, placements)
- Post, edit, close, and delete job listings
- Add recruiting companies
- View applicants per job and update their status
- View all registered students and their placement status

## Tech Stack
| Layer     | Technology                     |
|-----------|---------------------------------|
| Frontend  | HTML5, CSS3, JavaScript (vanilla) |
| Backend   | Python Flask                   |
| Database  | MySQL                          |
| Auth      | Flask sessions + Werkzeug password hashing |

## Project Structure
```
job_portal/
├── app.py                  # All Flask routes & logic
├── config.py                # DB / app configuration
├── schema.sql                # MySQL schema + seed data
├── seed_admin.py             # Sets a working admin password
├── requirements.txt
├── static/
│   ├── css/style.css
│   └── js/script.js
└── templates/                # Jinja2 HTML templates
    ├── base.html
    ├── index.html
    ├── login.html / register.html
    ├── jobs.html / job_detail.html
    ├── student_*.html
    └── admin_*.html
```

## Setup Instructions

### 1. Install MySQL and create the database
```bash
mysql -u root -p < schema.sql
```
This creates the `placement_portal` database, all tables, and seeds a few
sample companies and job postings.

### 2. Set up Python environment
```bash
cd job_portal
python -m venv venv
source venv/bin/activate        # Windows: venv\Scripts\activate
pip install -r requirements.txt
```

### 3. Configure database credentials
Either edit `config.py` directly, or set environment variables:
```bash
export MYSQL_HOST=localhost
export MYSQL_USER=root
export MYSQL_PASSWORD=yourpassword
export MYSQL_DB=placement_portal
```

### 4. Create a working admin login
`schema.sql` inserts a placeholder admin row that won't log in by itself.
Run this once to set a real hashed password:
```bash
python seed_admin.py
```
Then log in with:
- **Email:** admin@college.edu
- **Password:** admin123

### 5. Run the app
```bash
python app.py
```
Visit **http://127.0.0.1:5000**

## Demo Accounts
| Role    | Email              | Password |
|---------|--------------------|---------|
| Admin   | admin@college.edu  | admin123 |
| Student | (register your own via the Register page) |

## Possible Extensions
- Resume file upload instead of a link
- Email notifications on status change
- Export shortlisted candidates to Excel/PDF
- Company-side portal for recruiters to post jobs directly
- Analytics charts (placement rate by branch, package trends)

## Notes for Presentation / Viva
- Passwords are never stored in plain text — `werkzeug.security` hashing is used.
- All SQL queries use parameterized placeholders (`%s`) to prevent SQL injection.
- Role-based access control is enforced via a `login_required(role=...)` decorator.
- The `applications` table has a `UNIQUE(job_id, student_id)` constraint so a
  student cannot apply twice to the same job.
