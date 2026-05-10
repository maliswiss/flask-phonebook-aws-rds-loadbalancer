"""
Phonebook Application — Flask + MySQL (AWS RDS)

A CRUD phonebook web application. Search, add, update, and delete contacts.
Data is stored in a MySQL database (AWS RDS in production).

Deployed on AWS behind an Application Load Balancer with an Auto Scaling Group
of EC2 instances. The RDS endpoint is read from a file written by the
CloudFormation bootstrap.

Run locally (with a local MySQL):
    pip install -r requirements.txt
    export DB_HOST=localhost DB_USER=root DB_PASS=secret DB_NAME=phonebook
    python app.py

Author: MALI GIBB Informatik HF
"""
import os
from flask import Flask, request, render_template
from flaskext.mysql import MySQL

app = Flask(__name__)


# ---------- Database configuration ----------
# In production on AWS, the RDS endpoint is written to this file by the
# CloudFormation UserData bootstrap. Locally, fall back to env vars.

def get_db_host():
    endpoint_file = "/home/ec2-user/dbserver.endpoint"
    if os.path.exists(endpoint_file):
        with open(endpoint_file, "r", encoding="UTF-8") as f:
            return f.readline().strip()
    return os.getenv("DB_HOST", "localhost")


app.config["MYSQL_DATABASE_HOST"] = get_db_host()
app.config["MYSQL_DATABASE_USER"] = os.getenv("DB_USER", "admin")
app.config["MYSQL_DATABASE_PASSWORD"] = os.getenv("DB_PASS", "")
app.config["MYSQL_DATABASE_DB"] = os.getenv("DB_NAME", "phonebook")
app.config["MYSQL_DATABASE_PORT"] = int(os.getenv("DB_PORT", "3306"))

mysql = MySQL()
mysql.init_app(app)


# ---------- Database helpers ----------

def init_phonebook_db():
    """Create the phonebook table if it doesn't exist."""
    connection = mysql.connect()
    cursor = connection.cursor()
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS phonebook (
            id     INT NOT NULL AUTO_INCREMENT,
            name   VARCHAR(100) NOT NULL,
            number VARCHAR(100) NOT NULL,
            PRIMARY KEY (id)
        ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;
    """)
    connection.commit()
    cursor.close()
    connection.close()


def find_persons(keyword):
    """Find people whose name contains the keyword. Returns list of dicts."""
    connection = mysql.connect()
    cursor = connection.cursor()
    # Parameterized query — prevents SQL injection
    cursor.execute(
        "SELECT id, name, number FROM phonebook WHERE name LIKE %s",
        ("%" + keyword.strip().lower() + "%",),
    )
    rows = cursor.fetchall()
    cursor.close()
    connection.close()

    persons = [
        {"id": row[0], "name": row[1].strip().title(), "number": row[2]}
        for row in rows
    ]
    if not persons:
        persons = [{"name": "No Result", "number": "No Result"}]
    return persons


def insert_person(name, number):
    """Insert a new person. Returns a status message."""
    connection = mysql.connect()
    cursor = connection.cursor()

    cursor.execute(
        "SELECT * FROM phonebook WHERE name LIKE %s",
        (name.strip().lower(),),
    )
    if cursor.fetchone() is not None:
        cursor.close()
        connection.close()
        return f"Person with name {name.strip().title()} already exists."

    cursor.execute(
        "INSERT INTO phonebook (name, number) VALUES (%s, %s)",
        (name.strip().lower(), number),
    )
    connection.commit()
    cursor.close()
    connection.close()
    return f"Person {name.strip().title()} added to phonebook successfully."


def update_person(name, number):
    """Update an existing person's number. Returns a status message."""
    connection = mysql.connect()
    cursor = connection.cursor()

    cursor.execute(
        "SELECT id FROM phonebook WHERE name LIKE %s",
        (name.strip().lower(),),
    )
    row = cursor.fetchone()
    if row is None:
        cursor.close()
        connection.close()
        return f"Person with name {name.strip().title()} does not exist."

    cursor.execute(
        "UPDATE phonebook SET number = %s WHERE id = %s",
        (number, row[0]),
    )
    connection.commit()
    cursor.close()
    connection.close()
    return f"Phone record of {name.strip().title()} updated successfully."


def delete_person(name):
    """Delete a person by name. Returns a status message."""
    connection = mysql.connect()
    cursor = connection.cursor()

    cursor.execute(
        "SELECT id FROM phonebook WHERE name LIKE %s",
        (name.strip().lower(),),
    )
    row = cursor.fetchone()
    if row is None:
        cursor.close()
        connection.close()
        return f"Person {name.strip().title()} does not exist, nothing to delete."

    cursor.execute("DELETE FROM phonebook WHERE id = %s", (row[0],))
    connection.commit()
    cursor.close()
    connection.close()
    return f"Phone record of {name.strip().title()} deleted successfully."


# ---------- Routes ----------

@app.route("/", methods=["GET", "POST"])
def find_records():
    if request.method == "POST":
        keyword = request.form["username"]
        persons = find_persons(keyword)
        return render_template("index.html", persons_html=persons, keyword=keyword, show_result=True)
    return render_template("index.html", show_result=False)


@app.route("/add", methods=["GET", "POST"])
def add_record():
    if request.method == "POST":
        name = request.form["username"]
        number = request.form["phonenumber"]

        if not name or name.strip() == "":
            return render_template("add-update.html", not_valid=True, message="Name cannot be empty.", show_result=False, action_name="save")
        if name.isdecimal():
            return render_template("add-update.html", not_valid=True, message="Name should be text.", show_result=False, action_name="save")
        if not number or number.strip() == "":
            return render_template("add-update.html", not_valid=True, message="Phone number cannot be empty.", show_result=False, action_name="save")
        if not number.isdecimal():
            return render_template("add-update.html", not_valid=True, message="Phone number should be numeric.", show_result=False, action_name="save")

        result = insert_person(name, number)
        return render_template("add-update.html", show_result=True, result_html=result, not_valid=False, action_name="save")
    return render_template("add-update.html", show_result=False, not_valid=False, action_name="save")


@app.route("/update", methods=["GET", "POST"])
def update_record():
    if request.method == "POST":
        name = request.form["username"]
        number = request.form["phonenumber"]

        if not name or name.strip() == "":
            return render_template("add-update.html", not_valid=True, message="Name cannot be empty.", show_result=False, action_name="update")
        if not number or number.strip() == "":
            return render_template("add-update.html", not_valid=True, message="Phone number cannot be empty.", show_result=False, action_name="update")
        if not number.isdecimal():
            return render_template("add-update.html", not_valid=True, message="Phone number should be numeric.", show_result=False, action_name="update")

        result = update_person(name, number)
        return render_template("add-update.html", show_result=True, result_html=result, not_valid=False, action_name="update")
    return render_template("add-update.html", show_result=False, not_valid=False, action_name="update")


@app.route("/delete", methods=["GET", "POST"])
def delete_record():
    if request.method == "POST":
        name = request.form["username"]
        if not name or name.strip() == "":
            return render_template("delete.html", not_valid=True, message="Name cannot be empty.", show_result=False)
        result = delete_person(name)
        return render_template("delete.html", show_result=True, result_html=result, not_valid=False)
    return render_template("delete.html", show_result=False, not_valid=False)


@app.route("/health")
def health():
    """Health check endpoint for the load balancer."""
    return {"status": "ok"}, 200


if __name__ == "__main__":
    init_phonebook_db()
    app.run(host="0.0.0.0", port=80)
