
from flask import (
    Flask, render_template, request, redirect,
    url_for, flash, session, send_from_directory,
    abort, jsonify
)
from werkzeug.security import generate_password_hash, check_password_hash
from dotenv import load_dotenv
import os
import uuid
import mysql.connector

load_dotenv()

app = Flask(__name__)
SECRET_KEY = os.getenv("FLASK_SECRET_KEY")

if not SECRET_KEY:
    raise RuntimeError("FLASK_SECRET_KEY is missing from environment variables.")

app.secret_key = SECRET_KEY

# Session security
app.config["SESSION_COOKIE_HTTPONLY"] = True
app.config["SESSION_COOKIE_SAMESITE"] = "Lax"
app.config["SESSION_COOKIE_SECURE"] = (
    os.getenv("APP_ENV") == "production"
)

# Upload configuration
UPLOAD_FOLDER = os.path.join(app.root_path, "uploads")
app.config["UPLOAD_FOLDER"] = UPLOAD_FOLDER
app.config["MAX_CONTENT_LENGTH"] = 5 * 1024 * 1024

os.makedirs(UPLOAD_FOLDER, exist_ok=True)

ALLOWED_EXTENSIONS = {
    "jpg": b"\xff\xd8\xff",
    "jpeg": b"\xff\xd8\xff",
    "png": b"\x89PNG\r\n\x1a\n",
    "webp": None
}

ALLOWED_STATUSES = [
    "Pending",
    "Under Review",
    "Verified",
    "Rejected"
]


def get_db_connection():
    return mysql.connector.connect(
        host=os.getenv("DB_HOST"),
        user=os.getenv("DB_USER"),
        password=os.getenv("DB_PASSWORD"),
        database=os.getenv("DB_NAME")
    )


def get_user_role(user_id):
    connection = None
    cursor = None

    try:
        connection = get_db_connection()
        cursor = connection.cursor(dictionary=True)

        cursor.execute(
            "SELECT role FROM users WHERE id = %s",
            (user_id,)
        )

        user = cursor.fetchone()
        return user["role"] if user else None

    finally:
        if cursor:
            cursor.close()

        if connection and connection.is_connected():
            connection.close()


def validate_photo(photo):
    if not photo or not photo.filename:
        return None

    filename = photo.filename.rsplit(".", 1)

    if len(filename) != 2:
        raise ValueError("Please upload a valid image file.")

    extension = filename[1].lower()

    if extension not in ALLOWED_EXTENSIONS:
        raise ValueError("Only JPG, JPEG, PNG and WEBP images are allowed.")

    header = photo.stream.read(12)
    photo.stream.seek(0)

    if extension in ("jpg", "jpeg"):
        valid = header.startswith(b"\xff\xd8\xff")

    elif extension == "png":
        valid = header.startswith(b"\x89PNG\r\n\x1a\n")

    else:
        valid = (
            header.startswith(b"RIFF")
            and header[8:12] == b"WEBP"
        )

    if not valid:
        raise ValueError("The uploaded file is not a valid image.")

    return extension


# HOME PAGE
@app.route('/')
def home():
    return render_template('index.html')


# SIGNUP
@app.route('/signup', methods=['GET', 'POST'])
def signup():
    if request.method == 'POST':

        name = request.form['name'].strip()
        email = request.form['email'].strip()
        password = request.form['password']

        hashed_password = generate_password_hash(
            password,
            method='pbkdf2:sha256'
        )

        connection = None
        cursor = None

        try:
            connection = get_db_connection()
            cursor = connection.cursor()

            cursor.execute("""
                INSERT INTO users (name, email, password)
                VALUES (%s, %s, %s)
            """, (name, email, hashed_password))

            connection.commit()

            flash("Account created successfully! Please log in.")
            return redirect(url_for('login'))

        except mysql.connector.Error as error:
            print("Signup Database Error:", error)
            flash("This email may already be registered. Please try another.")

        finally:
            if cursor:
                cursor.close()

            if connection and connection.is_connected():
                connection.close()

    return render_template('signup.html')


# LOGIN
@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':

        email = request.form['email'].strip()
        password = request.form['password']

        connection = None
        cursor = None

        try:
            connection = get_db_connection()
            cursor = connection.cursor(dictionary=True)

            cursor.execute(
                "SELECT * FROM users WHERE email = %s",
                (email,)
            )

            user = cursor.fetchone()

            if user and check_password_hash(user['password'], password):

                session.clear()
                session['user_id'] = user['id']
                session['user_name'] = user['name']

                flash("Login successful!")
                return redirect(url_for('home'))

            flash("Invalid email or password.")

        except mysql.connector.Error as error:
            print("Login Database Error:", error)
            flash("Unable to log in. Please try again.")

        finally:
            if cursor:
                cursor.close()

            if connection and connection.is_connected():
                connection.close()

    return render_template('login.html')


# SUBMIT ACCESSIBILITY REPORT
@app.route('/report', methods=['GET', 'POST'])
def report():

    if 'user_id' not in session:
        flash("Please log in to submit an accessibility report.")
        return redirect(url_for('login'))

    if request.method == 'POST':

        user_id = session['user_id']
        place_name = request.form['place_name'].strip()
        place_address = request.form['place_address'].strip()
        issue_type = request.form['issue_type']
        description = request.form['description'].strip()

        if not all([place_name, place_address, issue_type, description]):
            flash("Please complete all required fields.")
            return redirect(url_for('report'))

        photo = request.files.get('report_photo')
        saved_filename = None
        connection = None
        cursor = None

        try:
            extension = validate_photo(photo)

            if extension:
                saved_filename = f"{uuid.uuid4().hex}.{extension}"
                photo.save(os.path.join(UPLOAD_FOLDER, saved_filename))

            connection = get_db_connection()
            cursor = connection.cursor()

            cursor.execute("""
                INSERT INTO accessibility_reports
                (
                    user_id,
                    place_name,
                    place_address,
                    issue_type,
                    description,
                    photo_filename
                )
                VALUES (%s, %s, %s, %s, %s, %s)
            """, (
                user_id,
                place_name,
                place_address,
                issue_type,
                description,
                saved_filename
            ))

            connection.commit()

            flash("Your report has been submitted successfully!")
            return redirect(url_for('report'))

        except ValueError as error:
            flash(str(error))

        except mysql.connector.Error as error:
            print("Report Database Error:", error)
            flash("Unable to submit your report. Please try again.")

        except OSError as error:
            print("Photo Upload Error:", error)
            flash("Unable to save your photo. Please try again.")

        finally:
            if cursor:
                cursor.close()

            if connection and connection.is_connected():
                connection.close()

        if saved_filename:
            file_path = os.path.join(UPLOAD_FOLDER, saved_filename)

            if os.path.exists(file_path):
                os.remove(file_path)

        return redirect(url_for('report'))

    return render_template('report.html')


# VIEW UPLOADED REPORT PHOTOS
@app.route('/uploads/<filename>')
def uploaded_file(filename):

    if 'user_id' not in session:
        abort(403)

    connection = None
    cursor = None

    try:
        connection = get_db_connection()
        cursor = connection.cursor(dictionary=True)

        cursor.execute("""
            SELECT ar.user_id, current_user.role AS current_role
            FROM accessibility_reports ar
            JOIN users current_user ON current_user.id = %s
            WHERE ar.photo_filename = %s
        """, (session['user_id'], filename))

        report = cursor.fetchone()

        if not report:
            abort(404)

        is_owner = report['user_id'] == session['user_id']
        is_admin = report['current_role'] == 'admin'

        if not is_owner and not is_admin:
            abort(403)

        return send_from_directory(
            app.config["UPLOAD_FOLDER"],
            filename
        )

    finally:
        if cursor:
            cursor.close()

        if connection and connection.is_connected():
            connection.close()


# USER DASHBOARD
@app.route('/dashboard')
def dashboard():

    if 'user_id' not in session:
        flash("Please log in to access your dashboard.")
        return redirect(url_for('login'))

    connection = None
    cursor = None

    try:
        connection = get_db_connection()
        cursor = connection.cursor(dictionary=True)

        cursor.execute("""
            SELECT id, name, email, role, created_at
            FROM users
            WHERE id = %s
        """, (session['user_id'],))

        user = cursor.fetchone()

        if not user:
            session.clear()
            flash("Please log in again.")
            return redirect(url_for('login'))

        cursor.execute("""
            SELECT id, place_name, place_address, issue_type,
                   description, status, created_at, photo_filename
            FROM accessibility_reports
            WHERE user_id = %s
            ORDER BY created_at DESC
        """, (session['user_id'],))

        reports = cursor.fetchall()

        # Get this user's saved places
        cursor.execute("""
            SELECT id, place_name, place_address,
                   latitude, longitude, created_at
            FROM saved_locations
            WHERE user_id = %s
            ORDER BY created_at DESC
        """, (session['user_id'],))

        saved_places = cursor.fetchall()

        return render_template(
            'dashboard.html',
            user=user,
            reports=reports,
            saved_places=saved_places
        )

    except mysql.connector.Error as error:
        print("Dashboard Database Error:", error)
        flash("Unable to load your dashboard.")
        return redirect(url_for('home'))

    finally:
        if cursor:
            cursor.close()

        if connection and connection.is_connected():
            connection.close()


# SAVE A PLACE
@app.route('/save-place', methods=['POST'])
def save_place():

    if 'user_id' not in session:
        return jsonify({
            "success": False,
            "message": "Please log in to save places."
        }), 401

    data = request.get_json(silent=True) or request.form

    place_name = str(data.get('place_name', '')).strip()
    place_address = str(data.get('place_address', '')).strip()

    latitude = data.get('latitude')
    longitude = data.get('longitude')

    if not place_name or not place_address:
        return jsonify({
            "success": False,
            "message": "Place name and address are required."
        }), 400

    if len(place_name) > 200:
        return jsonify({
            "success": False,
            "message": "Place name is too long."
        }), 400

    try:
        latitude = float(latitude) if latitude not in (None, '') else None
        longitude = float(longitude) if longitude not in (None, '') else None

        if latitude is not None and not -90 <= latitude <= 90:
            raise ValueError()

        if longitude is not None and not -180 <= longitude <= 180:
            raise ValueError()

    except (TypeError, ValueError):
        return jsonify({
            "success": False,
            "message": "Invalid location coordinates."
        }), 400

    connection = None
    cursor = None

    try:
        connection = get_db_connection()
        cursor = connection.cursor()

        cursor.execute("""
            INSERT INTO saved_locations
            (user_id, place_name, place_address, latitude, longitude)
            VALUES (%s, %s, %s, %s, %s)
        """, (
            session['user_id'],
            place_name,
            place_address,
            latitude,
            longitude
        ))

        connection.commit()

        return jsonify({
            "success": True,
            "message": "Place saved successfully!"
        })

    except mysql.connector.IntegrityError as error:
        if error.errno == 1062:
            return jsonify({
                "success": False,
                "message": "You have already saved this place."
            }), 409

        print("Save Place Database Error:", error)

        return jsonify({
            "success": False,
            "message": "Unable to save this place. Please try again."
        }), 500

    except mysql.connector.Error as error:
        print("Save Place Database Error:", error)

        return jsonify({
            "success": False,
            "message": "Unable to save this place. Please try again."
        }), 500

    finally:
        if cursor:
            cursor.close()

        if connection and connection.is_connected():
            connection.close()


# REMOVE A SAVED PLACE
@app.route('/saved-places/<int:saved_id>/delete', methods=['POST'])
def delete_saved_place(saved_id):

    if 'user_id' not in session:
        flash("Please log in first.")
        return redirect(url_for('login'))

    connection = None
    cursor = None

    try:
        connection = get_db_connection()
        cursor = connection.cursor()

        # Only delete a place belonging to the logged-in user
        cursor.execute("""
            DELETE FROM saved_locations
            WHERE id = %s AND user_id = %s
        """, (saved_id, session['user_id']))

        connection.commit()

        if cursor.rowcount:
            flash("Saved place removed successfully.")
        else:
            flash("Saved place not found.")

        return redirect(url_for('dashboard'))

    except mysql.connector.Error as error:
        print("Delete Saved Place Database Error:", error)
        flash("Unable to remove the saved place.")

        return redirect(url_for('dashboard'))

    finally:
        if cursor:
            cursor.close()

        if connection and connection.is_connected():
            connection.close()


# ADMIN DASHBOARD
@app.route('/admin')
def admin_dashboard():

    if 'user_id' not in session:
        flash("Please log in to access the admin dashboard.")
        return redirect(url_for('login'))

    connection = None
    cursor = None

    try:
        connection = get_db_connection()
        cursor = connection.cursor(dictionary=True)

        cursor.execute(
            "SELECT role FROM users WHERE id = %s",
            (session['user_id'],)
        )

        user = cursor.fetchone()

        if not user:
            session.clear()
            flash("Please log in again.")
            return redirect(url_for('login'))

        if user['role'] != 'admin':
            abort(403)

        cursor.execute("""
            SELECT
                ar.id,
                ar.user_id,
                ar.place_name,
                ar.place_address,
                ar.issue_type,
                ar.description,
                ar.status,
                ar.created_at,
                ar.photo_filename,
                u.name AS reporter_name,
                u.email AS reporter_email
            FROM accessibility_reports ar
            LEFT JOIN users u ON ar.user_id = u.id
            ORDER BY ar.created_at DESC
        """)

        reports = cursor.fetchall()

        cursor.execute("""
            SELECT status, COUNT(*) AS total
            FROM accessibility_reports
            GROUP BY status
        """)

        status_rows = cursor.fetchall()

        stats = {
            "Pending": 0,
            "Under Review": 0,
            "Verified": 0,
            "Rejected": 0
        }

        for row in status_rows:
            stats[row['status']] = row['total']

        total_reports = sum(stats.values())

        return render_template(
            'admin.html',
            reports=reports,
            stats=stats,
            total_reports=total_reports,
            allowed_statuses=ALLOWED_STATUSES
        )

    except mysql.connector.Error as error:
        print("Admin Dashboard Database Error:", error)
        flash("Unable to load the admin dashboard.")
        return redirect(url_for('home'))

    finally:
        if cursor:
            cursor.close()

        if connection and connection.is_connected():
            connection.close()


# UPDATE REPORT STATUS (ADMIN ONLY)
@app.route('/admin/reports/<int:report_id>/status', methods=['POST'])
def update_report_status(report_id):

    if 'user_id' not in session:
        flash("Please log in first.")
        return redirect(url_for('login'))

    connection = None
    cursor = None

    try:
        connection = get_db_connection()
        cursor = connection.cursor(dictionary=True)

        cursor.execute(
            "SELECT role FROM users WHERE id = %s",
            (session['user_id'],)
        )

        user = cursor.fetchone()

        if not user:
            session.clear()
            flash("Please log in again.")
            return redirect(url_for('login'))

        if user['role'] != 'admin':
            abort(403)

        new_status = request.form.get('status', '')

        if new_status not in ALLOWED_STATUSES:
            flash("Invalid report status.")
            return redirect(url_for('admin_dashboard'))

        cursor.execute("""
            UPDATE accessibility_reports
            SET status = %s
            WHERE id = %s
        """, (new_status, report_id))

        connection.commit()

        if cursor.rowcount == 0:
            flash("Report not found or status was unchanged.")
        else:
            flash("Report status updated successfully.")

        return redirect(url_for('admin_dashboard'))

    except mysql.connector.Error as error:
        print("Status Update Database Error:", error)
        flash("Unable to update the report status.")
        return redirect(url_for('admin_dashboard'))

    finally:
        if cursor:
            cursor.close()

        if connection and connection.is_connected():
            connection.close()


# LOGOUT
@app.route('/logout')
def logout():
    session.clear()
    flash("You have been logged out successfully.")
    return redirect(url_for('home'))


# FILE SIZE ERROR
@app.errorhandler(413)
def file_too_large(error):
    flash("Photo is too large. Maximum allowed size is 5 MB.")
    return redirect(url_for('report'))


if __name__ == '__main__':
    app.run(debug=True, port=5001)
