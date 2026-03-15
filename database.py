import sqlite3
import pandas as pd
import shutil

DB_PATH = "WhiteDwarf.sqlite3"

def get_connection():
    conn = sqlite3.connect(DB_PATH)
    conn.execute("PRAGMA foreign_keys = ON;")
    return conn

def get_latest_issue():
    with get_connection() as conn:
        cur = conn.cursor()
        cur.execute("SELECT number, year, month FROM issues ORDER BY number DESC LIMIT 1")
        return cur.fetchone()

def get_list_of(table, column="name"):
    with get_connection() as conn:
        cur = conn.cursor()
        cur.execute(f"SELECT {column} FROM {table} ORDER BY {column} ASC")
        return [row[0] for row in cur.fetchall()]


def get_or_create_id(table, name_column, value):
    # Fängt None-Werte oder reine Leerzeichen ab
    if not value or str(value).strip() == "":
        return None

    val = str(value).strip()

    with get_connection() as conn:
        cur = conn.cursor()

        # 1. Expliziter Check, ob der Eintrag existiert (Groß-/Kleinschreibung ignorieren)
        cur.execute(f"SELECT id FROM {table} WHERE LOWER({name_column}) = LOWER(?)", (val,))
        result = cur.fetchone()

        if result:
            # Eintrag gefunden -> ID des bestehenden Eintrags zurückgeben
            return result[0]
        else:
            # 2. Nur wenn wirklich nicht gefunden, neu anlegen
            cur.execute(f"INSERT INTO {table} ({name_column}) VALUES (?)", (val,))
            conn.commit()
            return cur.lastrowid

def save_issue(number, year, month, pdf_path):
    try:
        with get_connection() as conn:
            cur = conn.cursor()
            cur.execute("INSERT INTO issues (number, year, month, pdf_path) VALUES (?,?,?,?)",
                        (number, year, month, pdf_path))
            conn.commit()
            return cur.lastrowid
    except sqlite3.IntegrityError:
        return "ERROR_DUPLICATE"

def save_article(issue_id, title, page, game_id, authors, factions, rubrics):
    try:
        with get_connection() as conn:
            cur = conn.cursor()
            cur.execute("INSERT INTO articles (issue_id, title, pdf_page, game_id) VALUES (?,?,?,?)",
                        (issue_id, title, page, game_id))
            article_id = cur.lastrowid
            for a_id in authors: cur.execute("INSERT OR IGNORE INTO article_authors VALUES (?,?)", (article_id, a_id))
            for f_id in factions: cur.execute("INSERT OR IGNORE INTO article_factions VALUES (?,?)", (article_id, f_id))
            for r_id in rubrics: cur.execute("INSERT OR IGNORE INTO article_rubrics VALUES (?,?)", (article_id, r_id))
            conn.commit()
            return True
    except sqlite3.IntegrityError:
        return False

def get_all_as_df(query, params=()):
    with get_connection() as conn:
        return pd.read_sql_query(query, conn, params=params)

def update_issue(issue_id, number, year, month, pdf_path):
    with get_connection() as conn:
        cur = conn.cursor()
        cur.execute("""UPDATE issues SET number=?, year=?, month=?, pdf_path=? WHERE id=?""",
                    (number, year, month, pdf_path, issue_id))
        conn.commit()

def update_article(article_id, title, page):
    with get_connection() as conn:
        cur = conn.cursor()
        cur.execute("""UPDATE articles SET title=?, pdf_page=? WHERE id=?""",
                    (title, page, article_id))
        conn.commit()

def delete_issue(issue_id):
    with get_connection() as conn:
        cur = conn.cursor()
        # Dank PRAGMA foreign_keys = ON werden Artikel automatisch gelöscht,
        # wenn man das in der DB so konfiguriert hat (ON DELETE CASCADE)
        cur.execute("DELETE FROM issues WHERE id = ?", (issue_id,))
        conn.commit()


def get_article_game(article_id):
    with get_connection() as conn:
        cur = conn.cursor()
        cur.execute("""
            SELECT g.name FROM games g 
            JOIN articles a ON g.id = a.game_id 
            WHERE a.id = ?
        """, (article_id,))
        res = cur.fetchone()
        return res[0] if res else ""


def get_article_relations(article_id, table, join_table, fk_column):
    with get_connection() as conn:
        cur = conn.cursor()
        cur.execute(f"""
            SELECT t.name FROM {table} t 
            JOIN {join_table} jt ON t.id = jt.{fk_column} 
            WHERE jt.article_id = ?
        """, (article_id,))
        return [row[0] for row in cur.fetchall()]


def update_article_full(article_id, title, page, game_id, authors, factions, rubrics):
    with get_connection() as conn:
        cur = conn.cursor()
        # 1. Hauptartikel aktualisieren
        cur.execute("UPDATE articles SET title=?, pdf_page=?, game_id=? WHERE id=?",
                    (title, page, game_id, article_id))

        # 2. Alte Verknüpfungen löschen (Reset)
        cur.execute("DELETE FROM article_authors WHERE article_id=?", (article_id,))
        cur.execute("DELETE FROM article_factions WHERE article_id=?", (article_id,))
        cur.execute("DELETE FROM article_rubrics WHERE article_id=?", (article_id,))

        # 3. Neue Verknüpfungen setzen
        for a_id in authors:
            cur.execute("INSERT OR IGNORE INTO article_authors VALUES (?,?)", (article_id, a_id))
        for f_id in factions:
            cur.execute("INSERT OR IGNORE INTO article_factions VALUES (?,?)", (article_id, f_id))
        for r_id in rubrics:
            cur.execute("INSERT OR IGNORE INTO article_rubrics VALUES (?,?)", (article_id, r_id))

        conn.commit()


def update_game_master_data(item_id, name, release_year, release_month, parent_game_id):
    # Fängt NaN/None Werte aus dem Dataframe für die DB ab
    r_year = int(release_year) if not pd.isna(release_year) else None
    r_month = int(release_month) if not pd.isna(release_month) else None
    p_id = int(parent_game_id) if not pd.isna(parent_game_id) else None

    with get_connection() as conn:
        cur = conn.cursor()
        cur.execute("""UPDATE games 
                       SET name=?, release_year=?, release_month=?, parent_game_id=? 
                       WHERE id=?""",
                    (name.strip(), r_year, r_month, p_id, item_id))
        conn.commit()


def update_simple_master_data(table, item_id, new_name):
    with get_connection() as conn:
        cur = conn.cursor()
        cur.execute(f"UPDATE {table} SET name=? WHERE id=?", (new_name.strip(), item_id))
        conn.commit()



def ensure_schema_updates():
    with get_connection() as conn:
        cur = conn.cursor()
        try:
            # Fügt die Spalte hinzu, falls sie fehlt. Wir fangen den Fehler ab, falls sie schon existiert.
            cur.execute("ALTER TABLE games ADD COLUMN author_id INTEGER REFERENCES authors(id)")
            conn.commit()
        except sqlite3.OperationalError:
            pass  # Spalte existiert bereits


def get_id_by_name(table, name):
    if not name or str(name).strip() == "": return None
    with get_connection() as conn:
        cur = conn.cursor()
        cur.execute(f"SELECT id FROM {table} WHERE name = ?", (str(name).strip(),))
        res = cur.fetchone()
        return res[0] if res else None


def upsert_game_master_data(item_id, name, release_year, release_month, parent_game_id, author_id):
    if not name or str(name).strip() == "": return
    r_year = int(release_year) if pd.notna(release_year) else None
    r_month = int(release_month) if pd.notna(release_month) else None

    with get_connection() as conn:
        cur = conn.cursor()
        # pd.isna() prüft, ob die ID leer ist (was bei neuen Zeilen in Streamlit der Fall ist)
        if pd.isna(item_id) or not item_id:
            cur.execute("""INSERT INTO games (name, release_year, release_month, parent_game_id, author_id)
                           VALUES (?, ?, ?, ?, ?)""",
                        (name.strip(), r_year, r_month, parent_game_id, author_id))
        else:
            cur.execute("""UPDATE games 
                           SET name=?, release_year=?, release_month=?, parent_game_id=?, author_id=? 
                           WHERE id=?""",
                        (name.strip(), r_year, r_month, parent_game_id, author_id, item_id))
        conn.commit()


def upsert_simple_master_data(table, item_id, name):
    if not name or str(name).strip() == "": return
    with get_connection() as conn:
        cur = conn.cursor()
        if pd.isna(item_id) or not item_id:
            cur.execute(f"INSERT OR IGNORE INTO {table} (name) VALUES (?)", (name.strip(),))
        else:
            cur.execute(f"UPDATE {table} SET name=? WHERE id=?", (name.strip(), item_id))
        conn.commit()

def delete_issue_full(issue_id):
    with get_connection() as conn:
        cur = conn.cursor()
        # Zuerst alle Verknüpfungen der Artikel dieser Ausgabe löschen
        cur.execute("DELETE FROM article_authors WHERE article_id IN (SELECT id FROM articles WHERE issue_id=?)", (issue_id,))
        cur.execute("DELETE FROM article_factions WHERE article_id IN (SELECT id FROM articles WHERE issue_id=?)", (issue_id,))
        cur.execute("DELETE FROM article_rubrics WHERE article_id IN (SELECT id FROM articles WHERE issue_id=?)", (issue_id,))
        # Dann die Artikel selbst
        cur.execute("DELETE FROM articles WHERE issue_id=?", (issue_id,))
        # Und zuletzt die Ausgabe
        cur.execute("DELETE FROM issues WHERE id=?", (issue_id,))
        conn.commit()

def delete_article_full(article_id):
    with get_connection() as conn:
        cur = conn.cursor()
        cur.execute("DELETE FROM article_authors WHERE article_id=?", (article_id,))
        cur.execute("DELETE FROM article_factions WHERE article_id=?", (article_id,))
        cur.execute("DELETE FROM article_rubrics WHERE article_id=?", (article_id,))
        cur.execute("DELETE FROM articles WHERE id=?", (article_id,))
        conn.commit()

def init_settings_db():
    with get_connection() as conn:
        cur = conn.cursor()
        cur.execute("CREATE TABLE IF NOT EXISTS settings (key TEXT PRIMARY KEY, value TEXT)")
        conn.commit()

def save_setting(key, value):
    with get_connection() as conn:
        cur = conn.cursor()
        cur.execute("INSERT OR REPLACE INTO settings (key, value) VALUES (?, ?)", (key, value))
        conn.commit()

def get_setting(key, default=None):
    with get_connection() as conn:
        cur = conn.cursor()
        cur.execute("SELECT value FROM settings WHERE key = ?", (key,))
        res = cur.fetchone()
        return res[0] if res else default

def get_db_path():
    return "WhiteDwarf.sqlite3"

def get_stats_summary():
    with get_connection() as conn:
        cur = conn.cursor()
        issues = cur.execute("SELECT COUNT(*) FROM issues").fetchone()[0]
        articles = cur.execute("SELECT COUNT(*) FROM articles").fetchone()[0]
        return issues, articles