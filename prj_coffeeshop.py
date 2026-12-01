from flask import Flask, redirect, url_for, flash
from backup import backup_database

app = Flask(__name__)
app.secret_key = "change-this-to-a-secure-secret"

@app.route("/")
def home():
    return "Coffee Shop System"

#================================
@app.route("/admin/backup", methods=["POST"])
def create_backup():
    # TODO: Add admin login and role verification here.
    success, result = backup_database()

    if success:
        flash("Backup created successfully: " + result)
    else:
        flash("Backup failed: " + result)

    return redirect(url_for("home"))

if __name__ == "__main__":
    app.run(debug=True)



