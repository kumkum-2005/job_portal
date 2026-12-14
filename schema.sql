-- ==========================================================
-- Job & Placement Management Portal - Database Schema (MySQL)
-- ==========================================================

DROP DATABASE IF EXISTS placement_portal;
CREATE DATABASE placement_portal;
USE placement_portal;

-- ----------------------------------------------------------
-- USERS: both students and placement-admins live here,
-- distinguished by `role`. Keeps auth logic in one place.
-- ----------------------------------------------------------
CREATE TABLE users (
    id INT AUTO_INCREMENT PRIMARY KEY,
    name VARCHAR(100) NOT NULL,
    email VARCHAR(150) NOT NULL UNIQUE,
    password_hash VARCHAR(255) NOT NULL,
    role ENUM('student', 'admin') NOT NULL DEFAULT 'student',
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
) ENGINE=InnoDB;

-- ----------------------------------------------------------
-- STUDENT PROFILES: extra academic/placement info,
-- one-to-one with a 'student' user.
-- ----------------------------------------------------------
CREATE TABLE student_profiles (
    user_id INT PRIMARY KEY,
    roll_no VARCHAR(30) UNIQUE,
    branch VARCHAR(100),
    batch_year YEAR,
    cgpa DECIMAL(4,2),
    phone VARCHAR(15),
    skills TEXT,
    resume_link VARCHAR(255),
    is_placed BOOLEAN DEFAULT FALSE,
    FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
) ENGINE=InnoDB;

-- ----------------------------------------------------------
-- COMPANIES: recruiters visiting campus
-- ----------------------------------------------------------
CREATE TABLE companies (
    id INT AUTO_INCREMENT PRIMARY KEY,
    name VARCHAR(150) NOT NULL,
    website VARCHAR(255),
    description TEXT,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
) ENGINE=InnoDB;

-- ----------------------------------------------------------
-- JOBS: postings created by admin/placement-officer
-- ----------------------------------------------------------
CREATE TABLE jobs (
    id INT AUTO_INCREMENT PRIMARY KEY,
    company_id INT NOT NULL,
    title VARCHAR(150) NOT NULL,
    description TEXT,
    eligibility_criteria TEXT,
    min_cgpa DECIMAL(4,2) DEFAULT 0,
    package_lpa DECIMAL(6,2),
    location VARCHAR(100),
    job_type ENUM('Full-Time','Internship','Internship+PPO') DEFAULT 'Full-Time',
    deadline DATE,
    posted_by INT,
    status ENUM('open','closed') DEFAULT 'open',
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (company_id) REFERENCES companies(id) ON DELETE CASCADE,
    FOREIGN KEY (posted_by) REFERENCES users(id) ON DELETE SET NULL
) ENGINE=InnoDB;

-- ----------------------------------------------------------
-- APPLICATIONS: a student applying to a job
-- ----------------------------------------------------------
CREATE TABLE applications (
    id INT AUTO_INCREMENT PRIMARY KEY,
    job_id INT NOT NULL,
    student_id INT NOT NULL,
    status ENUM('Applied','Shortlisted','Interview','Selected','Rejected') DEFAULT 'Applied',
    applied_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    UNIQUE KEY unique_application (job_id, student_id),
    FOREIGN KEY (job_id) REFERENCES jobs(id) ON DELETE CASCADE,
    FOREIGN KEY (student_id) REFERENCES users(id) ON DELETE CASCADE
) ENGINE=InnoDB;

-- ----------------------------------------------------------
-- Seed data
-- ----------------------------------------------------------

-- Default admin login -> email: admin@college.edu  password: admin123
INSERT INTO users (name, email, password_hash, role) VALUES
('Placement Officer', 'admin@college.edu',
 'scrypt:32768:8:1$8vXG9IYQ1z3q6Kjp$0f9b6b1e6c6f6b1a6b1a6b1a6b1a6b1a6b1a6b1a6b1a6b1a6b1a6b1a6b1a6b1a', -- placeholder, see note below
 'admin');

INSERT INTO companies (name, website, description) VALUES
('TechNova Pvt Ltd', 'https://technova.example.com', 'Product company building SaaS tools for retail.'),
('DataSphere Analytics', 'https://datasphere.example.com', 'Data engineering & analytics consulting firm.'),
('CloudEdge Systems', 'https://cloudedge.example.com', 'Cloud infrastructure and DevOps services.');

INSERT INTO jobs (company_id, title, description, eligibility_criteria, min_cgpa, package_lpa, location, job_type, deadline, posted_by) VALUES
(1, 'Software Engineer Trainee', 'Work on full-stack web applications using React and Node.js.', 'CSE/IT branches only, no active backlogs.', 6.5, 8.50, 'Bengaluru', 'Full-Time', '2026-12-15', 1),
(2, 'Data Analyst Intern', 'Analyze business data and build dashboards using Python & SQL.', 'Any branch, basic SQL/Python knowledge.', 6.0, 4.20, 'Remote', 'Internship+PPO', '2026-12-01', 1),
(3, 'DevOps Engineer', 'Manage CI/CD pipelines and cloud infrastructure on AWS.', 'CSE/IT/ECE, CGPA 7+.', 7.0, 10.00, 'Hyderabad', 'Full-Time', '2026-12-20', 1);

-- NOTE: The password hash above is a placeholder and will NOT validate.
-- Run `python seed_admin.py` (included) after setup to create a real
-- working admin account with a properly hashed password.
