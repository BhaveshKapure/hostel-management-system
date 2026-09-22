from flask import Flask, render_template, request, redirect, session, url_for, flash, Response
from flask_mysqldb import MySQL
import MySQLdb.cursors
from fpdf import FPDF
import os
from werkzeug.utils import secure_filename

app = Flask(__name__)
app.secret_key = 'secret_key_123'



UPLOAD_FOLDER = 'static/uploads/profiles'
app.config['UPLOAD_FOLDER'] = UPLOAD_FOLDER
ALLOWED_EXTENSIONS = {'png', 'jpg', 'jpeg', 'gif'}

# Create folder if it doesn't exist
if not os.path.exists(UPLOAD_FOLDER):
    os.makedirs(UPLOAD_FOLDER)

def allowed_file(filename):
    return '.' in filename and filename.rsplit('.', 1)[1].lower() in ALLOWED_EXTENSIONS





# MySQL Config
app.config['MYSQL_HOST'] = 'localhost'
app.config['MYSQL_USER'] = 'XXXXXX'   # <--- UPDATE THIS
app.config['MYSQL_PASSWORD'] = 'XXXXXXX' # <--- UPDATE THIS
app.config['MYSQL_DB'] = 'hostel_db'

mysql = MySQL(app)

# ================= AUTHENTICATION =================
@app.route('/')
def home():
    if 'loggedin' in session:
        return redirect(url_for('admin_dashboard') if session['role'] == 'admin' else url_for('student_dashboard'))
    return redirect(url_for('login'))

@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        username = request.form['username']
        password = request.form['password']
        cursor = mysql.connection.cursor(MySQLdb.cursors.DictCursor)
        cursor.execute('SELECT * FROM users WHERE username = %s AND password = %s', (username, password))
        account = cursor.fetchone()
        
        if account:
            session['loggedin'] = True
            session['id'] = account['id']
            session['role'] = account['role']
            session['username'] = account['username']
            return redirect(url_for('admin_dashboard') if account['role'] == 'admin' else url_for('student_dashboard'))
        else:
            flash('Invalid Login Credentials', 'danger')
    return render_template('login.html')

@app.route('/logout')
def logout():
    session.clear()
    return redirect(url_for('login'))

# ================= STUDENT ROUTES =================
# ================= STUDENT ROUTES =================
@app.route('/student/dashboard')
def student_dashboard():
    if session.get('role') == 'student':
        cursor = mysql.connection.cursor(MySQLdb.cursors.DictCursor)
        
        # Fetch Student Profile
        cursor.execute("SELECT * FROM students WHERE user_id = %s", (session['id'],))
        student = cursor.fetchone()
        
        if not student:
            return redirect(url_for('logout'))

        # Fetch stats for the bar graphs
        cursor.execute("SELECT COUNT(*) as count FROM leave_requests WHERE student_id = %s AND status='Approved'", (student['id'],))
        gp_approved = cursor.fetchone()['count']
        
        cursor.execute("SELECT COUNT(*) as count FROM complaints WHERE student_id = %s AND status='Pending'", (student['id'],))
        comp_pending = cursor.fetchone()['count']

        # Calculate percentages for progress bars
        gp_percent = min((gp_approved / 10) * 100, 100)
        comp_percent = min((comp_pending / 10) * 100, 100)
            
        return render_template('student/dashboard.html', 
                               student=student, 
                               gp_approved=gp_approved, 
                               comp_pending=comp_pending,
                               gp_percent=gp_percent,
                               comp_percent=comp_percent)
    return redirect(url_for('login'))

@app.route('/student/my_room')
def my_room():
    if session.get('role') == 'student':
        cursor = mysql.connection.cursor(MySQLdb.cursors.DictCursor)
        # Ensure this query fetches the updated columns: parent_phone and profile_photo
        cursor.execute("SELECT * FROM students WHERE user_id = %s", (session['id'],))
        me = cursor.fetchone()
        
        if not me:
            return redirect(url_for('logout'))
            
        roommates = []
        if me['room_no'] != 'Unallocated':
            cursor.execute("SELECT * FROM students WHERE room_no = %s AND id != %s", (me['room_no'], me['id']))
            roommates = cursor.fetchall()
            
        return render_template('student/my_room.html', me=me, roommates=roommates)
    return redirect(url_for('login'))

@app.route('/student/mess_menu')
def mess_menu():
    if session.get('role') == 'student':
        cursor = mysql.connection.cursor(MySQLdb.cursors.DictCursor)
        cursor.execute("SELECT * FROM mess_menu")
        menu = cursor.fetchall()
        return render_template('student/mess_menu.html', menu=menu)
    return redirect(url_for('login'))

@app.route('/student/download_menu_pdf')
def download_menu():
    cursor = mysql.connection.cursor(MySQLdb.cursors.DictCursor)
    cursor.execute("SELECT * FROM mess_menu")
    menu = cursor.fetchall()
    
    pdf = FPDF()
    pdf.add_page()
    pdf.set_font("Arial", size=12)
    pdf.cell(200, 10, txt="Weekly Mess Menu", ln=True, align='C')
    pdf.ln(10)
    pdf.set_font("Arial", 'B', 10)
    pdf.cell(30, 10, 'Day', 1); pdf.cell(50, 10, 'Breakfast', 1); pdf.cell(50, 10, 'Lunch', 1); pdf.cell(50, 10, 'Dinner', 1); pdf.ln()
    pdf.set_font("Arial", size=10)
    for row in menu:
        pdf.cell(30, 10, row['day_name'], 1); pdf.cell(50, 10, row['breakfast'], 1); pdf.cell(50, 10, row['lunch'], 1); pdf.cell(50, 10, row['dinner'], 1); pdf.ln()
    return Response(pdf.output(dest='S').encode('latin-1'), mimetype='application/pdf', headers={'Content-Disposition':'attachment;filename=mess_menu.pdf'})

@app.route('/student/complaints', methods=['GET', 'POST'])
def complaints():
    if session.get('role') == 'student':
        cursor = mysql.connection.cursor(MySQLdb.cursors.DictCursor)
        cursor.execute("SELECT id FROM students WHERE user_id = %s", (session['id'],))
        student = cursor.fetchone()
        
        # SAFETY CHECK (Fixes the crash)
        if not student:
            flash('Error: Student profile missing. Contact Admin.', 'danger')
            return redirect(url_for('logout'))

        if request.method == 'POST':
            cursor.execute("INSERT INTO complaints (student_id, category, description) VALUES (%s, %s, %s)", 
                           (student['id'], request.form['category'], request.form['description']))
            mysql.connection.commit()
            flash('Complaint Submitted!', 'success')
            return redirect(url_for('complaints')) # Prevent re-submit on refresh
            
        cursor.execute("SELECT * FROM complaints WHERE student_id = %s ORDER BY id DESC", (student['id'],))
        history = cursor.fetchall()
        return render_template('student/complaints.html', history=history)
    return redirect(url_for('login'))

@app.route('/student/gate_pass', methods=['GET', 'POST'])
def gate_pass():
    if session.get('role') == 'student':
        cursor = mysql.connection.cursor(MySQLdb.cursors.DictCursor)
        cursor.execute("SELECT id FROM students WHERE user_id = %s", (session['id'],))
        student = cursor.fetchone()
        
        # SAFETY CHECK
        if not student:
            return redirect(url_for('logout'))

        if request.method == 'POST':
            cursor.execute("INSERT INTO leave_requests (student_id, leave_type, start_date, reason) VALUES (%s, %s, %s, %s)", 
                           (student['id'], request.form['type'], request.form['start_date'], request.form['reason']))
            mysql.connection.commit()
            flash('Request Sent!', 'success')
            return redirect(url_for('gate_pass'))
            
        cursor.execute("SELECT * FROM leave_requests WHERE student_id = %s ORDER BY id DESC", (student['id'],))
        history = cursor.fetchall()
        return render_template('student/gate_pass.html', history=history)
    return redirect(url_for('login'))

# ================= ADMIN ROUTES =================
@app.route('/admin/dashboard')
def admin_dashboard():
    if session.get('role') == 'admin':
        cursor = mysql.connection.cursor(MySQLdb.cursors.DictCursor)
        cursor.execute("SELECT COUNT(*) as count FROM students")
        total = cursor.fetchone()['count']
        cursor.execute("SELECT COUNT(*) as count FROM leave_requests WHERE status='Approved'")
        gp_approved = cursor.fetchone()['count']
        cursor.execute("SELECT COUNT(*) as count FROM leave_requests WHERE status='Pending'")
        gp_pending = cursor.fetchone()['count']
        cursor.execute("SELECT COUNT(*) as count FROM complaints WHERE status='Resolved'")
        cmp_resolved = cursor.fetchone()['count']
        cursor.execute("SELECT COUNT(*) as count FROM complaints WHERE status='Pending'")
        cmp_pending = cursor.fetchone()['count']
        return render_template('admin/dashboard.html', total_students=total, gp_approved=gp_approved, gp_pending=gp_pending, comp_resolved=cmp_resolved, comp_pending=cmp_pending)
    return redirect(url_for('login'))

@app.route('/admin/manage_students')
def admin_manage_students():
    if session.get('role') == 'admin':
        cursor = mysql.connection.cursor(MySQLdb.cursors.DictCursor)
        cursor.execute("SELECT * FROM students ORDER BY name")
        students = cursor.fetchall()
        return render_template('admin/manage_students.html', students=students)
    return redirect(url_for('login'))

@app.route('/admin/delete_student/<int:user_id>', methods=['POST'])
def delete_student(user_id):
    if session.get('role') == 'admin':
        cursor = mysql.connection.cursor()
        try:
            cursor.execute("DELETE FROM users WHERE id = %s", (user_id,))
            mysql.connection.commit()
            flash('Student deleted successfully.', 'success')
        except:
            mysql.connection.rollback()
            flash('Error deleting student.', 'danger')
        return redirect(url_for('admin_manage_students'))
    return redirect(url_for('login'))

@app.route('/admin/add_student', methods=['GET', 'POST'])
def admin_add_student():
    if session.get('role') == 'admin':
        if request.method == 'POST':
            try:
                username = request.form['username']
                password = request.form['password']
                name = request.form['name']
                course = request.form['course']
                phone = request.form['phone']
                parent_phone = request.form['parent_phone']
                
                # Handle File Upload
                file = request.files['profile_photo']
                filename = 'default.png'
                if file and allowed_file(file.filename):
                    filename = secure_filename(f"{username}_{file.filename}")
                    file.save(os.path.join(app.config['UPLOAD_FOLDER'], filename))

                cursor = mysql.connection.cursor()
                # Insert into users
                cursor.execute("INSERT INTO users (username, password, role) VALUES (%s, %s, 'student')", 
                               (username, password))
                uid = cursor.lastrowid
                
                # Insert into students with new fields
                cursor.execute("""
                    INSERT INTO students (user_id, name, room_no, course, phone, parent_phone, profile_photo) 
                    VALUES (%s, %s, 'Unallocated', %s, %s, %s, %s)
                """, (uid, name, course, phone, parent_phone, filename))
                
                mysql.connection.commit()
                flash('Student Added Successfully!', 'success')
            except Exception as e:
                flash(f'Error: {str(e)}', 'danger')
            return redirect(url_for('admin_manage_students'))
        return render_template('admin/add_student.html')
    return redirect(url_for('login'))

@app.route('/admin/allocate_room', methods=['GET', 'POST'])
def admin_allocate_room():
    if session.get('role') == 'admin':
        cursor = mysql.connection.cursor(MySQLdb.cursors.DictCursor)
        if request.method == 'POST':
            room = request.form['room_no']
            student_id = request.form['student_id']
            cursor.execute("SELECT COUNT(*) as count FROM students WHERE room_no = %s", (room,))
            if cursor.fetchone()['count'] >= 4:
                flash(f'Error: Room {room} is full (Max 4).', 'danger')
            else:
                cursor.execute("UPDATE students SET room_no = %s WHERE id = %s", (room, student_id))
                mysql.connection.commit()
                flash(f'Room {room} Allocated!', 'success')
        cursor.execute("SELECT * FROM students ORDER BY room_no")
        students = cursor.fetchall()
        return render_template('admin/allocate_room.html', students=students)
    return redirect(url_for('login'))


@app.route('/admin/search_student', methods=['GET', 'POST'])
def admin_search_student():
    if session.get('role') == 'admin':
        student_data = None
        search_query = ""
        
        if request.method == 'POST':
            search_query = request.form.get('student_name')
            cursor = mysql.connection.cursor(MySQLdb.cursors.DictCursor)
            # Searching by name with partial match
            query = "SELECT * FROM students WHERE name LIKE %s"
            cursor.execute(query, ('%' + search_query + '%',))
            student_data = cursor.fetchall()
            
        return render_template('admin/search_student.html', students=student_data, query=search_query)
    return redirect(url_for('login'))



@app.route('/admin/complaints', methods=['GET', 'POST'])
def admin_complaints():
    if session.get('role') == 'admin':
        cursor = mysql.connection.cursor(MySQLdb.cursors.DictCursor)
        if request.method == 'POST':
            cursor.execute("UPDATE complaints SET status = %s WHERE id = %s", (request.form['status'], request.form['complaint_id']))
            mysql.connection.commit()
            flash('Complaint Updated', 'info')
        cursor.execute("SELECT complaints.*, students.name, students.room_no FROM complaints JOIN students ON complaints.student_id = students.id ORDER BY status DESC")
        complaints = cursor.fetchall()
        return render_template('admin/complaints.html', complaints=complaints)
    return redirect(url_for('login'))

@app.route('/admin/gate_pass', methods=['GET', 'POST'])
def admin_gate_pass():
    if session.get('role') == 'admin':
        cursor = mysql.connection.cursor(MySQLdb.cursors.DictCursor)
        if request.method == 'POST':
            cursor.execute("UPDATE leave_requests SET status = %s WHERE id = %s", (request.form['action'], request.form['req_id']))
            mysql.connection.commit()
            flash('Status Updated', 'success')
        cursor.execute("SELECT leave_requests.*, students.name, students.room_no FROM leave_requests JOIN students ON leave_requests.student_id = students.id ORDER BY id DESC")
        requests = cursor.fetchall()
        return render_template('admin/gate_pass.html', requests=requests)
    return redirect(url_for('login'))

if __name__ == '__main__':
    app.run(debug=True)
