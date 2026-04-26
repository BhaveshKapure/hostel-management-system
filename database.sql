DROP DATABASE IF EXISTS hostel_db;
CREATE DATABASE hostel_db;
USE hostel_db;

-- 1. Users Table
CREATE TABLE users (
    id INT AUTO_INCREMENT PRIMARY KEY,
    username VARCHAR(50) UNIQUE NOT NULL,
    password VARCHAR(255) NOT NULL,
    role ENUM('admin', 'student') NOT NULL
);

-- 2. Students Table
CREATE TABLE students (
    id INT AUTO_INCREMENT PRIMARY KEY,
    user_id INT,
    name VARCHAR(100) NOT NULL,
    room_no VARCHAR(50) DEFAULT 'Unallocated',
    course VARCHAR(100),
    phone VARCHAR(20),
    FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
);

-- 3. Mess Menu
CREATE TABLE mess_menu (
    id INT AUTO_INCREMENT PRIMARY KEY,
    day_name VARCHAR(15),
    breakfast VARCHAR(100),
    lunch VARCHAR(100),
    dinner VARCHAR(100)
);

-- 4. Complaints
CREATE TABLE complaints (
    id INT AUTO_INCREMENT PRIMARY KEY,
    student_id INT,
    category VARCHAR(50),
    description TEXT,
    status VARCHAR(50) DEFAULT 'Pending',
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (student_id) REFERENCES students(id) ON DELETE CASCADE
);

-- 5. Gate Pass
CREATE TABLE leave_requests (
    id INT AUTO_INCREMENT PRIMARY KEY,
    student_id INT,
    leave_type VARCHAR(50),
    start_date DATE,
    reason TEXT,
    status ENUM('Pending', 'Approved', 'Rejected') DEFAULT 'Pending',
    FOREIGN KEY (student_id) REFERENCES students(id) ON DELETE CASCADE
);

-- --- SEED DATA ---
INSERT INTO users (username, password, role) VALUES ('admin', 'admin123', 'admin');
INSERT INTO users (username, password, role) VALUES ('student1', 'pass123', 'student');

INSERT INTO students (user_id, name, room_no, course, phone) 
VALUES (2, 'Rahul Sharma', '101', 'BE Computer', '9876543210');

INSERT INTO mess_menu (day_name, breakfast, lunch, dinner) VALUES 
('Monday', 'Poha', 'Paneer', 'Dal Rice'),
('Tuesday', 'Idli', 'Mix Veg', 'Egg Curry'),
('Wednesday', 'Upma', 'Biryani', 'Chole'),
('Thursday', 'Dosa', 'Aloo Gobi', 'Chicken'),
('Friday', 'Misal', 'Rajma', 'Fried Rice'),
('Saturday', 'Paratha', 'Kadhi', 'Soyabean'),
('Sunday', 'Maggi', 'Feast', 'Khichdi');

USE hostel_db;

-- Delete any existing admin to avoid duplicates
DELETE FROM users WHERE username = 'admin';

-- Re-insert the Admin user
INSERT INTO users (username, password, role) VALUES ('admin', 'admin123', 'admin');

-- Re-insert the Student user (just in case)
-- INSERT INTO users (username, password, role) VALUES ('student1', 'pass123', 'student');

ALTER TABLE students 
ADD COLUMN parent_phone VARCHAR(20),
ADD COLUMN profile_photo VARCHAR(255) DEFAULT 'default.png';