
import sqlite3
db_path = 'BackFinca/instance/finca.db'
conn = sqlite3.connect(db_path)
cursor = conn.cursor()

def check_table(name):
    print(f"--- {name} ---")
    try:
        cursor.execute(f"PRAGMA table_info({name})")
        for row in cursor.fetchall():
            print(row)
    except Exception as e:
        print(f"Error: {e}")

check_table('finca')
check_table('user_finca')
check_table('animal_alert_configs')
check_table('user')

conn.close()
