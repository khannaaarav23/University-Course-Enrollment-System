-- ============================================================
-- SRM ENROLLMENT SYSTEM — COMPLETE DATABASE SETUP
-- ============================================================

-- 🔴 CLEAN START
DROP DATABASE IF EXISTS srm_enrollment;
CREATE DATABASE srm_enrollment CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
USE srm_enrollment;

-- ============================================================
-- TABLE 1: STUDENTS
-- ============================================================
CREATE TABLE students (
student_id   INT AUTO_INCREMENT PRIMARY KEY,
name         VARCHAR(100) NOT NULL,
email        VARCHAR(100) UNIQUE NOT NULL,
phone        VARCHAR(15),
password     VARCHAR(255) NOT NULL,
father_name  VARCHAR(100),
mother_name  VARCHAR(100),
parent_phone VARCHAR(15),
tenth        FLOAT,
twelfth      FLOAT,
jee_rank     INT,
exam_date    DATE,
exam_time    VARCHAR(20),
hostel       VARCHAR(100),
transport    VARCHAR(150),
created_at   TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- ============================================================
-- TABLE 2: RESULTS
-- ============================================================
CREATE TABLE results (
result_id    INT AUTO_INCREMENT PRIMARY KEY,
student_id   INT NOT NULL,
exam_score   INT DEFAULT 0,
branch       VARCHAR(100),
rank_pos     INT DEFAULT NULL,
exam_date    DATE,
exam_time    VARCHAR(20),
submitted_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
FOREIGN KEY (student_id) REFERENCES students(student_id)
ON DELETE CASCADE ON UPDATE CASCADE
);

-- ============================================================
-- TABLE 3: ADMIN
-- ============================================================
CREATE TABLE admin (
admin_id   INT AUTO_INCREMENT PRIMARY KEY,
username   VARCHAR(50) UNIQUE NOT NULL,
password   VARCHAR(255) NOT NULL,
created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- ============================================================
-- TABLE 4: QUESTIONS
-- ============================================================
CREATE TABLE questions (
id       INT AUTO_INCREMENT PRIMARY KEY,
question TEXT NOT NULL,
option1  VARCHAR(250),
option2  VARCHAR(250),
option3  VARCHAR(250),
option4  VARCHAR(250),
answer   VARCHAR(150) NOT NULL,
type     ENUM('mcq','math') NOT NULL
);

-- ============================================================
-- TABLE 5: HELPDESK
-- ============================================================
CREATE TABLE helpdesk_queries (
id         INT AUTO_INCREMENT PRIMARY KEY,
name       VARCHAR(100),
email      VARCHAR(100),
subject    VARCHAR(200) DEFAULT 'General Query',
query      TEXT,
status     ENUM('Pending','Resolved') DEFAULT 'Pending',
created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- No default admin or student accounts are created.
-- Configure the admin login through ADMIN_USERNAME and ADMIN_PASSWORD_HASH in .env.

-- ============================================================
-- QUESTIONS (MCQ)
-- ============================================================
INSERT INTO questions (id, question, option1, option2, option3, option4, answer, type) VALUES

(1, 'Time complexity of Binary Search?', 'O(n)', 'O(log n)', 'O(n²)', 'O(1)', 'O(log n)', 'mcq'),
(2, 'Which uses LIFO?', 'Queue', 'Stack', 'Tree', 'Graph', 'Stack', 'mcq'),
(3, '2^8 = ?', '128', '256', '512', '64', '256', 'mcq'),
(4, 'SQL command to fetch data?', 'INSERT', 'UPDATE', 'SELECT', 'DELETE', 'SELECT', 'mcq'),
(5, 'CPU stands for?', 'Central Processing Unit', 'Computer Processing Unit', 'Central Program Unit', 'None', 'Central Processing Unit', 'mcq'),
(6, 'Styling language?', 'HTML', 'CSS', 'Python', 'Java', 'CSS', 'mcq'),
(7, '5 % 3 = ?', '1', '2', '0', '5', '2', 'mcq'),
(8, 'Father of computers?', 'Alan Turing', 'Charles Babbage', 'Bill Gates', 'Dennis Ritchie', 'Charles Babbage', 'mcq'),
(9, 'NOT an OS?', 'Linux', 'Windows', 'Oracle', 'macOS', 'Oracle', 'mcq'),
(10, 'RAM full form?', 'Random Access Memory', 'Read Access Memory', 'None', 'Memory Unit', 'Random Access Memory', 'mcq'),
(11, 'Derivative of x²?', 'x', '2x', 'x²', '1', '2x', 'mcq'),
(12, 'IP stands for?', 'Internet Protocol', 'Internal Process', 'None', 'Interface', 'Internet Protocol', 'mcq'),
(13, 'O(n log n) sort?', 'Bubble', 'Selection', 'Merge', 'Insertion', 'Merge', 'mcq'),
(14, 'Speed of light?', '3×10⁶', '3×10⁸', '3×10¹⁰', '3×10⁴', '3×10⁸', 'mcq'),
(15, 'Python class keyword?', 'def', 'class', 'struct', 'object', 'class', 'mcq'),

(16, '2x + 3 = 7', NULL, NULL, NULL, NULL, '2', 'math'),
(17, '√144 = ?', NULL, NULL, NULL, NULL, '12', 'math'),
(18, '5x = 20', NULL, NULL, NULL, NULL, '4', 'math'),
(19, '15 + 27', NULL, NULL, NULL, NULL, '42', 'math'),
(20, '9 × 9', NULL, NULL, NULL, NULL, '81', 'math');
-- ============================================================
-- VERIFY
-- ============================================================
SELECT 'SETUP COMPLETE ✅' AS status;
SELECT COUNT(*) AS students FROM students;
SELECT COUNT(*) AS results FROM results;
SHOW TABLES;
