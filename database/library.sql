CREATE DATABASE IF NOT EXISTS library_db;
USE library_db;

-- Books Table
CREATE TABLE books (
    book_id INT AUTO_INCREMENT PRIMARY KEY,
    title VARCHAR(150) NOT NULL,
    author VARCHAR(100) NOT NULL,
    genre VARCHAR(50),
    isbn VARCHAR(20),
    total_copies INT DEFAULT 1,
    available_copies INT DEFAULT 1
);

-- Members Table
CREATE TABLE members (
    member_id INT AUTO_INCREMENT PRIMARY KEY,
    name VARCHAR(100) NOT NULL,
    email VARCHAR(100) UNIQUE NOT NULL,
    phone VARCHAR(15),
    address VARCHAR(200),
    join_date DATE DEFAULT (CURRENT_DATE)
);

-- Staff/Admin Table (for login)
CREATE TABLE staff (
    staff_id INT AUTO_INCREMENT PRIMARY KEY,
    name VARCHAR(100),
    username VARCHAR(50) UNIQUE NOT NULL,
    password VARCHAR(255) NOT NULL
);

-- Issue Records Table
CREATE TABLE issue_records (
    issue_id INT AUTO_INCREMENT PRIMARY KEY,
    book_id INT,
    member_id INT,
    issue_date DATE DEFAULT (CURRENT_DATE),
    due_date DATE,
    return_date DATE,
    fine DECIMAL(10,2) DEFAULT 0,
    status VARCHAR(20) DEFAULT 'Issued',
    FOREIGN KEY (book_id) REFERENCES books(book_id) ON DELETE CASCADE,
    FOREIGN KEY (member_id) REFERENCES members(member_id) ON DELETE CASCADE
);

-- Insert default admin (username: admin, password: admin123)
INSERT INTO staff (name, username, password) VALUES ('Administrator', 'admin', 'admin123');

-- Sample Books
INSERT INTO books (title, author, genre, isbn, total_copies, available_copies) VALUES
('The Alchemist', 'Paulo Coelho', 'Fiction', '9780061122415', 5, 5),
('Clean Code', 'Robert C. Martin', 'Programming', '9780132350884', 3, 3),
('Atomic Habits', 'James Clear', 'Self-Help', '9780735211292', 4, 4),
('Database System Concepts', 'Silberschatz', 'Education', '9780078022159', 2, 2);

-- Sample Members
INSERT INTO members (name, email, phone, address) VALUES
('Rahul Sharma', 'rahul@example.com', '9876543210', 'Delhi'),
('Priya Singh', 'priya@example.com', '9123456780', 'Mumbai');

-- Trigger: Auto-calculate fine on return (₹5/day late)
DELIMITER //
CREATE TRIGGER calculate_fine BEFORE UPDATE ON issue_records
FOR EACH ROW
BEGIN
    IF NEW.return_date IS NOT NULL AND NEW.return_date > NEW.due_date THEN
        SET NEW.fine = DATEDIFF(NEW.return_date, NEW.due_date) * 5;
    END IF;
END//
DELIMITER ;