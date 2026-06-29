# Vulnerable SQLi fixture (safe local demo; do not deploy).
def find_user(db, user_id):
    # VULNERABLE: string-concatenated SQL.
    return db.execute("SELECT * FROM users WHERE id = " + user_id)
