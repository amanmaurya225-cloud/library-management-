CREATE TABLE books (
    book_id INT AUTO_INCREMENT PRIMARY KEY,
    title VARCHAR(150) NOT NULL,
    author VARCHAR(100) NOT NULL,
    genre VARCHAR(50),
    isbn VARCHAR(20),
    total_copies INT DEFAULT 1,
    available_copies INT DEFAULT 1
);

CREATE TABLE members (
    member_id INT AUTO_INCREMENT PRIMARY KEY,
    name VARCHAR(100) NOT NULL,
    email VARCHAR(100) UNIQUE NOT NULL,
    phone VARCHAR(15),
    address VARCHAR(200),
    join_date DATE DEFAULT (CURRENT_DATE)
);

CREATE TABLE staff (
    staff_id INT AUTO_INCREMENT PRIMARY KEY,
    name VARCHAR(100),
    username VARCHAR(50) UNIQUE NOT NULL,
    password VARCHAR(255) NOT NULL
);

CREATE TABLE issue_records (
    issue_id INT AUTO_INCREMENT PRIMARY KEY,
    book_id INT,
    member_id INT,
    issue_date DATE DEFAULT (CURRENT_DATE),
    due_date DATE,
    return_date DATE,
    fine DECIMAL(10,2) DEFAULT 0,
    status VARCHAR(20) DEFAULT 'Issued',
    fine_status VARCHAR(20) DEFAULT 'Unpaid',
    FOREIGN KEY (book_id) REFERENCES books(book_id) ON DELETE CASCADE,
    FOREIGN KEY (member_id) REFERENCES members(member_id) ON DELETE CASCADE
);

INSERT INTO staff (name, username, password)
VALUES ('Administrator', 'admin', 'admin123');

INSERT INTO books (title, author, genre, isbn, total_copies, available_copies) VALUES
('The Alchemist', 'Paulo Coelho', 'Fiction', '9780061122415', 5, 5),
('Clean Code', 'Robert C. Martin', 'Programming', '9780132350884', 3, 3),
('Atomic Habits', 'James Clear', 'Self-Help', '9780735211292', 4, 4),
('Database System Concepts', 'Silberschatz', 'Education', '9780078022159', 2, 2);

-- Trigger last: if the free plan refuses it, nothing else is affected
DELIMITER //
CREATE TRIGGER calculate_fine BEFORE UPDATE ON issue_records
FOR EACH ROW
BEGIN
    IF NEW.fine_status = 'Paid' THEN
        SET NEW.fine = 0;
    ELSEIF NEW.return_date IS NOT NULL AND NEW.return_date > NEW.due_date THEN
        SET NEW.fine = DATEDIFF(NEW.return_date, NEW.due_date) * 5;
    END IF;
END//
DELIMITER ;