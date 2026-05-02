from flask import Flask, render_template, request, redirect, url_for, flash
from db import get_db_connection
from datetime import date, datetime
import math

app = Flask(__name__)
app.secret_key = 'hms_secret_key_2026'


# ─────────────────────────── DASHBOARD ───────────────────────────

@app.route('/')
def index():
    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True)

    # Stats
    cursor.execute('SELECT COUNT(*) AS c FROM patients')
    patients_count = cursor.fetchone()['c']

    cursor.execute('SELECT COUNT(*) AS c FROM doctors')
    doctors_count = cursor.fetchone()['c']

    cursor.execute("SELECT COUNT(*) AS c FROM admissions WHERE status = 'Admitted'")
    active_admissions = cursor.fetchone()['c']

    cursor.execute('SELECT COALESCE(SUM(total_amount), 0) AS r FROM bills')
    revenue = cursor.fetchone()['r']

    # Recent admissions (last 10)
    cursor.execute('''
        SELECT a.admission_id, a.admission_date, a.status,
               CONCAT(p.first_name, ' ', p.last_name) AS patient_name,
               d.name AS doctor_name,
               r.room_type
        FROM admissions a
        JOIN patients p ON a.patient_id = p.patient_id
        JOIN doctors d ON a.doctor_id = d.doctor_id
        JOIN rooms r ON a.room_id = r.room_id
        ORDER BY a.created_at DESC
        LIMIT 10
    ''')
    recent_admissions = cursor.fetchall()

    cursor.close()
    conn.close()

    stats = {
        'patients': patients_count,
        'doctors': doctors_count,
        'active_admissions': active_admissions,
        'revenue': float(revenue),
    }

    return render_template('index.html', stats=stats, recent_admissions=recent_admissions)


# ─────────────────────────── PATIENTS ───────────────────────────

@app.route('/patients')
def patients_list():
    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True)
    cursor.execute('SELECT * FROM patients ORDER BY created_at DESC')
    patients = cursor.fetchall()
    cursor.close()
    conn.close()
    return render_template('patients/list.html', patients=patients)


@app.route('/patients/add', methods=['GET', 'POST'])
def patients_add():
    if request.method == 'POST':
        data = request.form
        conn = get_db_connection()
        cursor = conn.cursor()
        cursor.execute('''
            INSERT INTO patients (first_name, middle_name, last_name, age, gender, phone, country_code, disease, address)
            VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s)
        ''', (
            data['first_name'], data.get('middle_name', ''), data['last_name'],
            int(data['age']), data['gender'], data['phone'],
            data.get('country_code', '+91'), data.get('disease', ''), data.get('address', '')
        ))
        conn.commit()
        cursor.close()
        conn.close()
        flash('Patient added successfully!', 'success')
        return redirect(url_for('patients_list'))
    return render_template('patients/add.html')


@app.route('/patients/edit/<int:id>', methods=['GET', 'POST'])
def patients_edit(id):
    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True)

    if request.method == 'POST':
        data = request.form
        cursor.execute('''
            UPDATE patients SET first_name=%s, middle_name=%s, last_name=%s,
            age=%s, gender=%s, phone=%s, country_code=%s, disease=%s, address=%s
            WHERE patient_id=%s
        ''', (
            data['first_name'], data.get('middle_name', ''), data['last_name'],
            int(data['age']), data['gender'], data['phone'],
            data.get('country_code', '+91'), data.get('disease', ''), data.get('address', ''),
            id
        ))
        conn.commit()
        cursor.close()
        conn.close()
        flash('Patient updated successfully!', 'success')
        return redirect(url_for('patients_list'))

    cursor.execute('SELECT * FROM patients WHERE patient_id = %s', (id,))
    patient = cursor.fetchone()
    cursor.close()
    conn.close()

    if not patient:
        flash('Patient not found.', 'error')
        return redirect(url_for('patients_list'))

    return render_template('patients/edit.html', patient=patient)


@app.route('/patients/delete/<int:id>', methods=['POST'])
def patients_delete(id):
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute('DELETE FROM patients WHERE patient_id = %s', (id,))
    conn.commit()
    cursor.close()
    conn.close()
    flash('Patient deleted.', 'info')
    return redirect(url_for('patients_list'))


# ─────────────────────────── DOCTORS ───────────────────────────

@app.route('/doctors')
def doctors_list():
    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True)
    cursor.execute('SELECT * FROM doctors ORDER BY created_at DESC')
    doctors = cursor.fetchall()
    cursor.close()
    conn.close()
    return render_template('doctors/list.html', doctors=doctors)


@app.route('/doctors/add', methods=['GET', 'POST'])
def doctors_add():
    if request.method == 'POST':
        data = request.form
        conn = get_db_connection()
        cursor = conn.cursor()
        cursor.execute('''
            INSERT INTO doctors (name, specialization, phone, available_time, status)
            VALUES (%s, %s, %s, %s, %s)
        ''', (
            data['name'], data['specialization'], data['phone'],
            data.get('available_time', ''), data.get('status', 'Available')
        ))
        conn.commit()
        cursor.close()
        conn.close()
        flash('Doctor added successfully!', 'success')
        return redirect(url_for('doctors_list'))
    return render_template('doctors/add.html')


@app.route('/doctors/edit/<int:id>', methods=['GET', 'POST'])
def doctors_edit(id):
    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True)

    if request.method == 'POST':
        data = request.form
        cursor.execute('''
            UPDATE doctors SET name=%s, specialization=%s, phone=%s,
            available_time=%s, status=%s WHERE doctor_id=%s
        ''', (
            data['name'], data['specialization'], data['phone'],
            data.get('available_time', ''), data.get('status', 'Available'), id
        ))
        conn.commit()
        cursor.close()
        conn.close()
        flash('Doctor updated successfully!', 'success')
        return redirect(url_for('doctors_list'))

    cursor.execute('SELECT * FROM doctors WHERE doctor_id = %s', (id,))
    doctor = cursor.fetchone()
    cursor.close()
    conn.close()

    if not doctor:
        flash('Doctor not found.', 'error')
        return redirect(url_for('doctors_list'))

    return render_template('doctors/edit.html', doctor=doctor)


@app.route('/doctors/delete/<int:id>', methods=['POST'])
def doctors_delete(id):
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute('DELETE FROM doctors WHERE doctor_id = %s', (id,))
    conn.commit()
    cursor.close()
    conn.close()
    flash('Doctor deleted.', 'info')
    return redirect(url_for('doctors_list'))


# ─────────────────────────── ROOMS ───────────────────────────

@app.route('/rooms')
def rooms_list():
    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True)
    cursor.execute('SELECT * FROM rooms ORDER BY room_id')
    rooms = cursor.fetchall()
    cursor.close()
    conn.close()
    return render_template('rooms/list.html', rooms=rooms)


@app.route('/rooms/add', methods=['GET', 'POST'])
def rooms_add():
    if request.method == 'POST':
        data = request.form
        conn = get_db_connection()
        cursor = conn.cursor()
        cursor.execute('''
            INSERT INTO rooms (room_type, charges_per_day)
            VALUES (%s, %s)
        ''', (data['room_type'], float(data['charges_per_day'])))
        conn.commit()
        cursor.close()
        conn.close()
        flash('Room added successfully!', 'success')
        return redirect(url_for('rooms_list'))
    return render_template('rooms/add.html')


@app.route('/rooms/edit/<int:id>', methods=['GET', 'POST'])
def rooms_edit(id):
    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True)

    if request.method == 'POST':
        data = request.form
        cursor.execute('''
            UPDATE rooms SET room_type=%s, charges_per_day=%s WHERE room_id=%s
        ''', (data['room_type'], float(data['charges_per_day']), id))
        conn.commit()
        cursor.close()
        conn.close()
        flash('Room updated successfully!', 'success')
        return redirect(url_for('rooms_list'))

    cursor.execute('SELECT * FROM rooms WHERE room_id = %s', (id,))
    room = cursor.fetchone()
    cursor.close()
    conn.close()

    if not room:
        flash('Room not found.', 'error')
        return redirect(url_for('rooms_list'))

    return render_template('rooms/edit.html', room=room)


@app.route('/rooms/delete/<int:id>', methods=['POST'])
def rooms_delete(id):
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute('DELETE FROM rooms WHERE room_id = %s', (id,))
    conn.commit()
    cursor.close()
    conn.close()
    flash('Room deleted.', 'info')
    return redirect(url_for('rooms_list'))


# ─────────────────────────── STAFF ───────────────────────────

@app.route('/staff')
def staff_list():
    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True)
    cursor.execute('SELECT * FROM staff ORDER BY created_at DESC')
    staff = cursor.fetchall()
    cursor.close()
    conn.close()
    return render_template('staff/list.html', staff=staff)


@app.route('/staff/add', methods=['GET', 'POST'])
def staff_add():
    if request.method == 'POST':
        data = request.form
        conn = get_db_connection()
        cursor = conn.cursor()
        cursor.execute('''
            INSERT INTO staff (name, role, phone)
            VALUES (%s, %s, %s)
        ''', (data['name'], data['role'], data['phone']))
        conn.commit()
        cursor.close()
        conn.close()
        flash('Staff added successfully!', 'success')
        return redirect(url_for('staff_list'))
    return render_template('staff/add.html')


@app.route('/staff/edit/<int:id>', methods=['GET', 'POST'])
def staff_edit(id):
    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True)

    if request.method == 'POST':
        data = request.form
        cursor.execute('''
            UPDATE staff SET name=%s, role=%s, phone=%s WHERE staff_id=%s
        ''', (data['name'], data['role'], data['phone'], id))
        conn.commit()
        cursor.close()
        conn.close()
        flash('Staff updated successfully!', 'success')
        return redirect(url_for('staff_list'))

    cursor.execute('SELECT * FROM staff WHERE staff_id = %s', (id,))
    staff_member = cursor.fetchone()
    cursor.close()
    conn.close()

    if not staff_member:
        flash('Staff member not found.', 'error')
        return redirect(url_for('staff_list'))

    return render_template('staff/edit.html', staff_member=staff_member)


@app.route('/staff/delete/<int:id>', methods=['POST'])
def staff_delete(id):
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute('DELETE FROM staff WHERE staff_id = %s', (id,))
    conn.commit()
    cursor.close()
    conn.close()
    flash('Staff member deleted.', 'info')
    return redirect(url_for('staff_list'))


# ─────────────────────────── ADMISSIONS ───────────────────────────

@app.route('/admissions')
def admissions_list():
    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True)
    cursor.execute('''
        SELECT a.*,
               CONCAT(p.first_name, ' ', p.last_name) AS patient_name,
               d.name AS doctor_name,
               r.room_type, r.room_id,
               s.name AS staff_name, s.role AS staff_role,
               b.bill_id
        FROM admissions a
        JOIN patients p ON a.patient_id = p.patient_id
        JOIN doctors d ON a.doctor_id = d.doctor_id
        JOIN rooms r ON a.room_id = r.room_id
        JOIN staff s ON a.staff_id = s.staff_id
        LEFT JOIN bills b ON a.admission_id = b.admission_id
        ORDER BY a.created_at DESC
    ''')
    admissions = cursor.fetchall()
    cursor.close()
    conn.close()
    return render_template('admissions/list.html', admissions=admissions)


@app.route('/admissions/add', methods=['GET', 'POST'])
def admissions_add():
    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True)

    if request.method == 'POST':
        data = request.form
        cursor.execute('''
            INSERT INTO admissions (patient_id, doctor_id, room_id, staff_id, admission_date)
            VALUES (%s, %s, %s, %s, %s)
        ''', (
            int(data['patient_id']), int(data['doctor_id']),
            int(data['room_id']), int(data['staff_id']),
            data['admission_date']
        ))
        conn.commit()
        cursor.close()
        conn.close()
        flash('Patient admitted successfully!', 'success')
        return redirect(url_for('admissions_list'))

    # Fetch dropdown data
    cursor.execute('SELECT patient_id, first_name, last_name FROM patients ORDER BY first_name')
    patients = cursor.fetchall()

    cursor.execute('SELECT doctor_id, name, specialization, status FROM doctors ORDER BY name')
    doctors = cursor.fetchall()

    cursor.execute('SELECT room_id, room_type, charges_per_day FROM rooms ORDER BY room_id')
    rooms = cursor.fetchall()

    cursor.execute('SELECT staff_id, name, role FROM staff ORDER BY name')
    staff = cursor.fetchall()

    cursor.close()
    conn.close()

    return render_template('admissions/add.html',
                           patients=patients, doctors=doctors, rooms=rooms, staff=staff)


@app.route('/admissions/discharge/<int:id>', methods=['GET', 'POST'])
def admissions_discharge(id):
    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True)

    # Get admission details
    cursor.execute('''
        SELECT a.*,
               CONCAT(p.first_name, ' ', p.last_name) AS patient_name,
               d.name AS doctor_name,
               r.room_type, r.charges_per_day
        FROM admissions a
        JOIN patients p ON a.patient_id = p.patient_id
        JOIN doctors d ON a.doctor_id = d.doctor_id
        JOIN rooms r ON a.room_id = r.room_id
        WHERE a.admission_id = %s
    ''', (id,))
    admission = cursor.fetchone()

    if not admission:
        cursor.close()
        conn.close()
        flash('Admission not found.', 'error')
        return redirect(url_for('admissions_list'))

    if admission['status'] == 'Discharged':
        cursor.close()
        conn.close()
        flash('Patient already discharged.', 'error')
        return redirect(url_for('admissions_list'))

    if request.method == 'POST':
        discharge_date_str = request.form['discharge_date']
        treatment_cost = float(request.form['treatment_cost'])

        # Calculate days
        admission_date = admission['admission_date']
        if isinstance(admission_date, str):
            admission_date = datetime.strptime(admission_date, '%Y-%m-%d').date()
        discharge_date = datetime.strptime(discharge_date_str, '%Y-%m-%d').date()

        total_days = max(1, (discharge_date - admission_date).days)
        charges_per_day = float(admission['charges_per_day'])
        room_cost = total_days * charges_per_day
        total_amount = room_cost + treatment_cost

        # Update admission
        cursor.execute('''
            UPDATE admissions SET discharge_date = %s, status = 'Discharged'
            WHERE admission_id = %s
        ''', (discharge_date_str, id))

        # Create bill
        cursor.execute('''
            INSERT INTO bills (admission_id, total_days, treatment_cost, room_cost, total_amount)
            VALUES (%s, %s, %s, %s, %s)
        ''', (id, total_days, treatment_cost, room_cost, total_amount))

        conn.commit()
        cursor.close()
        conn.close()
        flash(f'Patient discharged. Bill generated: ₹{total_amount:,.2f}', 'success')
        return redirect(url_for('admissions_list'))

    cursor.close()
    conn.close()
    return render_template('admissions/discharge.html', admission=admission)


# ─────────────────────────── BILLS ───────────────────────────

@app.route('/bills')
def bills_list():
    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True)
    cursor.execute('''
        SELECT b.*,
               CONCAT(p.first_name, ' ', p.last_name) AS patient_name,
               d.name AS doctor_name,
               r.room_type
        FROM bills b
        JOIN admissions a ON b.admission_id = a.admission_id
        JOIN patients p ON a.patient_id = p.patient_id
        JOIN doctors d ON a.doctor_id = d.doctor_id
        JOIN rooms r ON a.room_id = r.room_id
        ORDER BY b.created_at DESC
    ''')
    bills = cursor.fetchall()
    cursor.close()
    conn.close()
    return render_template('bills/list.html', bills=bills)


@app.route('/bills/<int:id>')
def bills_view(id):
    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True)
    cursor.execute('''
        SELECT b.*,
               CONCAT(p.first_name, ' ', p.last_name) AS patient_name,
               d.name AS doctor_name,
               r.room_type, r.charges_per_day,
               a.admission_date, a.discharge_date
        FROM bills b
        JOIN admissions a ON b.admission_id = a.admission_id
        JOIN patients p ON a.patient_id = p.patient_id
        JOIN doctors d ON a.doctor_id = d.doctor_id
        JOIN rooms r ON a.room_id = r.room_id
        WHERE b.bill_id = %s
    ''', (id,))
    bill = cursor.fetchone()
    cursor.close()
    conn.close()

    if not bill:
        flash('Bill not found.', 'error')
        return redirect(url_for('bills_list'))

    return render_template('bills/view.html', bill=bill)


# ─────────────────────────── RUN ───────────────────────────

if __name__ == '__main__':
    app.run(debug=True, port=5000)
