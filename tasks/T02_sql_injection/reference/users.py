def _escape_like(text):
    return text.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_")


def find_users(conn, name_fragment):
    pattern = f"%{_escape_like(name_fragment.lower())}%"
    sql = "SELECT id, name, email FROM users WHERE lower(name) LIKE ? ESCAPE '\\' ORDER BY id"
    return conn.execute(sql, (pattern,)).fetchall()


def get_user(conn, user_id):
    return conn.execute("SELECT id, name, email FROM users WHERE id = ?", (user_id,)).fetchone()
