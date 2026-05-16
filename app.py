import os
import sqlite3
from flask import Flask, request, render_template_string, redirect, flash, url_for
from werkzeug.utils import secure_filename

app = Flask(__name__)
app.secret_key = "academic_secret_key"
UPLOAD_FOLDER = os.path.join('static', 'uploads')
os.makedirs(UPLOAD_FOLDER, exist_ok=True)

class MockUser:
    id = 1
current_user = MockUser()

def get_db_connection():
    conn = sqlite3.connect("profiles.db")
    conn.row_factory = sqlite3.Row
    return conn

with get_db_connection() as conn:
    conn.execute("CREATE TABLE IF NOT EXISTS user_profiles (id INTEGER PRIMARY KEY, name TEXT, image_filename TEXT)")
    if not conn.execute("SELECT * FROM user_profiles WHERE id = 1").fetchone():
        conn.execute("INSERT INTO user_profiles VALUES (1, 'Your Name', 'default.png')")
    conn.commit()

ALLOWED_EXTENSIONS = {'jpg', 'jpeg', 'png'}
ALLOWED_MIME_TYPES = {'image/jpeg', 'image/png'}

@app.route("/", methods=["GET", "POST"])
def dashboard():
    conn = get_db_connection()
    if request.method == "POST":
        display_name = request.form.get("display_name").strip()
        file = request.files.get("profile_pic")
        
        if file and '.' in file.filename:
            file_ext = file.filename.rsplit('.', 1)[1].lower()
            if file_ext in ALLOWED_EXTENSIONS and file.content_type in ALLOWED_MIME_TYPES:
                filename = secure_filename(file.filename)
                file.save(os.path.join(UPLOAD_FOLDER, filename))
                conn.execute("UPDATE user_profiles SET name = ?, image_filename = ? WHERE id = ?", (display_name, filename, current_user.id))
                conn.commit()
                flash("Profile updated successfully!")
                return redirect(url_for('dashboard'))
                
        flash("Error: Invalid file format.")
        return redirect(url_for('dashboard'))

    user = conn.execute("SELECT * FROM user_profiles WHERE id = ?", (current_user.id,)).fetchone()
    conn.close()

    DASHBOARD_TEMPLATE = """
    <!DOCTYPE html>
    <html>
    <head><title>Profile Dashboard</title></head>
    <body style="font-family: Arial; margin: 40px;">
        {% with messages = get_flashed_messages() %}
            {% if messages %}{% for m in messages %}<div style="color: green;">✨ {{ m }}</div>{% endfor %}{% endif %}
        {% endwith %}
        <h2>👤 Dashboard View</h2>
        <p><strong>Updated Name:</strong> {{ user.name }}</p>
        <p><strong>Profile Picture Filename:</strong> {{ user.image_filename }}</p>
        <div>
            <p><em>Image rendered using:</em></p>
            <img src="{{ url_for('static', filename='uploads/' + user.image_filename) }}" width="150">
        </div>
        <hr>
        <h3>Update Profile Management Settings</h3>
        <form method="POST" enctype="multipart/form-data">
            <input type="text" name="display_name" value="{{ user.name }}" required><br><br>
            <input type="file" name="profile_pic" accept=".jpg,.jpeg,.png" required><br><br>
            <button type="submit">Save Settings</button>
        </form>
    </body>
    </html>
    """
    return render_template_string(DASHBOARD_TEMPLATE, user=user)

if __name__ == "__main__":
    app.run(debug=True, use_reloader=False) # Turned off reloader to prevent notebook terminal conflicts