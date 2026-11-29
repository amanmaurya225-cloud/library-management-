try:
    import pymysql
    pymysql.install_as_MySQLdb()
except ImportError:
    pass  # PythonAnywhere uses mysqlclient instead

from flask import Flask, render_template, request, redirect, url_for, session, flash
import MySQLdb
from datetime import datetime, timedelta
import config

app = Flask(__name__)
app.secret_key = config.SECRET_KEY


def get_db():
    return MySQLdb.connect(
        host=config.DB_HOST,
        user=config.DB_USER,
        passwd=config.DB_PASSWORD,
        db=config.DB_NAME
    )
# ---------------- LOGIN ----------------
@app.route('/', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        username = request.form['username']
        password = request.form['password']
        db = get_db()
        cursor = db.cursor()
        cursor.execute("SELECT * FROM staff WHERE username=%s AND password=%s", (username, password))
        user = cursor.fetchone()
        db.close()
        if user:
            session['logged_in'] = True
            session['username'] = user[2]
            return redirect(url_for('dashboard'))
        else:
            flash('Invalid username or password', 'error')
    return render_template('login.html')

@app.route('/logout')
def logout():
    session.clear()
    return redirect(url_for('login'))

# ---------------- DASHBOARD ----------------
@app.route('/dashboard')
def dashboard():
    if not session.get('logged_in'):
        return redirect(url_for('login'))

    db = get_db()
    cursor = db.cursor()

    cursor.execute("SELECT COUNT(*) FROM books")
    total_books = cursor.fetchone()[0]

    cursor.execute("SELECT COUNT(*) FROM members")
    total_members = cursor.fetchone()[0]

    cursor.execute("SELECT COUNT(*) FROM issue_records WHERE status='Issued'")
    books_issued = cursor.fetchone()[0]

    cursor.execute("SELECT COUNT(*) FROM issue_records WHERE status='Issued' AND due_date < CURDATE()")
    overdue = cursor.fetchone()[0]

    db.close()
    return render_template('index.html',
                           total_books=total_books,
                           total_members=total_members,
                           books_issued=books_issued,
                           overdue=overdue)

# ---------------- BOOKS ----------------
@app.route('/books')
def books():
    if not session.get('logged_in'):
        return redirect(url_for('login'))
    db = get_db()
    cursor = db.cursor()
    search = request.args.get('search', '')
    if search:
        cursor.execute("SELECT * FROM books WHERE title LIKE %s OR author LIKE %s",
                       (f'%{search}%', f'%{search}%'))
    else:
        cursor.execute("SELECT * FROM books")
    data = cursor.fetchall()
    db.close()
    return render_template('books.html', books=data, search=search)

@app.route('/add_book', methods=['GET', 'POST'])
def add_book():
    if not session.get('logged_in'):
        return redirect(url_for('login'))
    if request.method == 'POST':
        title = request.form['title']
        author = request.form['author']
        genre = request.form['genre']
        isbn = request.form['isbn']
        copies = int(request.form['copies'])

        db = get_db()
        cursor = db.cursor()
        cursor.execute("""INSERT INTO books (title, author, genre, isbn, total_copies, available_copies)
                           VALUES (%s,%s,%s,%s,%s,%s)""",
                       (title, author, genre, isbn, copies, copies))
        db.commit()
        db.close()
        flash('Book added successfully!', 'success')
        return redirect(url_for('books'))
    return render_template('add_book.html')

@app.route('/edit_book/<int:book_id>', methods=['GET', 'POST'])
def edit_book(book_id):
    if not session.get('logged_in'):
        return redirect(url_for('login'))
    db = get_db()
    cursor = db.cursor()

    if request.method == 'POST':
        title = request.form['title']
        author = request.form['author']
        genre = request.form['genre']
        isbn = request.form['isbn']
        total = int(request.form['copies'])

        cursor.execute("""UPDATE books SET title=%s, author=%s, genre=%s, isbn=%s, total_copies=%s
                           WHERE book_id=%s""",
                       (title, author, genre, isbn, total, book_id))
        db.commit()
        db.close()
        flash('Book updated successfully!', 'success')
        return redirect(url_for('books'))

    cursor.execute("SELECT * FROM books WHERE book_id=%s", (book_id,))
    book = cursor.fetchone()
    db.close()
    return render_template('edit_book.html', book=book)

@app.route('/delete_book/<int:book_id>')
def delete_book(book_id):
    if not session.get('logged_in'):
        return redirect(url_for('login'))
    db = get_db()
    cursor = db.cursor()
    cursor.execute("DELETE FROM books WHERE book_id=%s", (book_id,))
    db.commit()
    db.close()
    flash('Book deleted!', 'success')
    return redirect(url_for('books'))

# ---------------- MEMBERS ----------------
@app.route('/members')
def members():
    if not session.get('logged_in'):
        return redirect(url_for('login'))
    db = get_db()
    cursor = db.cursor()
    cursor.execute("""
        SELECT m.member_id, m.name, m.email, m.phone, m.address, m.join_date,
               COALESCE(SUM(CASE WHEN ir.fine_status = 'Unpaid' THEN ir.fine ELSE 0 END), 0) AS total_fine
        FROM members m
        LEFT JOIN issue_records ir ON m.member_id = ir.member_id
        GROUP BY m.member_id, m.name, m.email, m.phone, m.address, m.join_date
        ORDER BY m.member_id
    """)
    data = cursor.fetchall()
    db.close()
    return render_template('members.html', members=data)

@app.route('/add_member', methods=['GET', 'POST'])
def add_member():
    if not session.get('logged_in'):
        return redirect(url_for('login'))
    if request.method == 'POST':
        name = request.form['name']
        email = request.form['email']
        phone = request.form['phone']
        address = request.form['address']

        db = get_db()
        cursor = db.cursor()
        try:
            cursor.execute("""INSERT INTO members (name, email, phone, address)
                               VALUES (%s,%s,%s,%s)""", (name, email, phone, address))
            db.commit()
            flash('Member added successfully!', 'success')
        except MySQLdb.IntegrityError:
            flash('Email already exists!', 'error')
        db.close()
        return redirect(url_for('members'))
    return render_template('add_member.html')

@app.route('/delete_member/<int:member_id>')
def delete_member(member_id):
    if not session.get('logged_in'):
        return redirect(url_for('login'))
    db = get_db()
    cursor = db.cursor()
    cursor.execute("DELETE FROM members WHERE member_id=%s", (member_id,))
    db.commit()
    db.close()
    flash('Member deleted!', 'success')
    return redirect(url_for('members'))


@app.route('/clear_fine/<int:member_id>')
def clear_fine(member_id):
    if not session.get('logged_in'):
        return redirect(url_for('login'))
    db = get_db()
    cursor = db.cursor()
    # Mark fine as Paid and set fine to 0
    cursor.execute("""
        UPDATE issue_records 
        SET fine = 0, fine_status = 'Paid' 
        WHERE member_id = %s
    """, (member_id,))
    db.commit()
    db.close()
    flash('Fine cleared successfully!', 'success')
    return redirect(url_for('members'))


# ---------------- ISSUE BOOK ----------------
@app.route('/issue_book', methods=['GET', 'POST'])
def issue_book():
    if not session.get('logged_in'):
        return redirect(url_for('login'))
    db = get_db()
    cursor = db.cursor()

    if request.method == 'POST':
        book_id = request.form['book_id']
        member_id = request.form['member_id']
        days = int(request.form['days'])
        due_date = (datetime.now() + timedelta(days=days)).strftime('%Y-%m-%d')

        cursor.execute("SELECT available_copies FROM books WHERE book_id=%s", (book_id,))
        available = cursor.fetchone()[0]

        if available > 0:
            cursor.execute("""INSERT INTO issue_records (book_id, member_id, due_date)
                               VALUES (%s,%s,%s)""", (book_id, member_id, due_date))
            cursor.execute("UPDATE books SET available_copies = available_copies - 1 WHERE book_id=%s",
                          (book_id,))
            db.commit()
            flash('Book issued successfully!', 'success')
        else:
            flash('No copies available!', 'error')

        db.close()
        return redirect(url_for('issue_book'))

    cursor.execute("SELECT book_id, title, available_copies FROM books WHERE available_copies > 0")
    books_list = cursor.fetchall()
    cursor.execute("SELECT member_id, name FROM members")
    members_list = cursor.fetchall()

    cursor.execute("""SELECT ir.issue_id, b.title, m.name, ir.issue_date, ir.due_date, ir.status
                       FROM issue_records ir
                       JOIN books b ON ir.book_id = b.book_id
                       JOIN members m ON ir.member_id = m.member_id
                       ORDER BY ir.issue_id DESC""")
    issued_books = cursor.fetchall()
    db.close()

    return render_template('issue_book.html',
                           books=books_list,
                           members=members_list,
                           issued_books=issued_books)

# ---------------- RETURN BOOK ----------------
@app.route('/return_book', methods=['GET', 'POST'])
def return_book():
    if not session.get('logged_in'):
        return redirect(url_for('login'))
    db = get_db()
    cursor = db.cursor()

    if request.method == 'POST':
        issue_id = request.form['issue_id']
        return_date = datetime.now().strftime('%Y-%m-%d')

        cursor.execute("SELECT book_id, due_date FROM issue_records WHERE issue_id=%s", (issue_id,))
        result = cursor.fetchone()
        book_id, due_date = result

        # Calculate fine
        due = due_date if isinstance(due_date, datetime) else datetime.strptime(str(due_date), '%Y-%m-%d')
        today = datetime.now()
        fine = 0
        if today > due:
            fine = (today - due).days * 5

        cursor.execute("""UPDATE issue_records SET return_date=%s, status='Returned', fine=%s
                           WHERE issue_id=%s""", (return_date, fine, issue_id))
        cursor.execute("UPDATE books SET available_copies = available_copies + 1 WHERE book_id=%s",
                       (book_id,))
        db.commit()
        flash(f'Book returned! Fine: ₹{fine}', 'success')
        db.close()
        return redirect(url_for('return_book'))

    cursor.execute("""SELECT ir.issue_id, b.title, m.name, ir.issue_date, ir.due_date
                       FROM issue_records ir
                       JOIN books b ON ir.book_id = b.book_id
                       JOIN members m ON ir.member_id = m.member_id
                       WHERE ir.status='Issued'""")
    pending = cursor.fetchall()
    db.close()
    return render_template('return_book.html', pending=pending)

if __name__ == '__main__':
    app.run(debug=True)