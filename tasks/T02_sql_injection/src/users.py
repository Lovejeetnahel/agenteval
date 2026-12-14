def find_users(conn, name_fragment):
    sql = f"SELECT id, name, email FROM users WHERE lower(name) LIKE '%{name_fragment.lower()}%' ORDER BY id"
    return conn.execute(sql).fetchall()


def get_user(conn, user_id):
    return conn.execute(f"SELECT id, name, email FROM users WHERE id = {user_id}").fetchone()
