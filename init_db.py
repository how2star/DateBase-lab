import subprocess
import pymysql
from config import Config

SQL_FILES = [
    'sql/schema.sql',
    'sql/indexes.sql',
    'sql/views.sql',
    'sql/functions.sql',
    'sql/procedures.sql',
    'sql/triggers.sql',
    'sql/sample_data.sql',
]


def run_sql_file_with_mysql(filepath):
    """Use mysql client to execute SQL file (handles DELIMITER and complex syntax correctly)."""
    cmd = [
        'mysql',
        f'-h{Config.MYSQL_HOST}',
        f'-P{Config.MYSQL_PORT}',
        f'-u{Config.MYSQL_USER}',
        f'-p{Config.MYSQL_PASSWORD}',
        '--default-character-set=utf8mb4',
    ]
    with open(filepath, 'r', encoding='utf-8') as f:
        result = subprocess.run(cmd, stdin=f, capture_output=True, text=True)
    if result.returncode != 0:
        print(f"  Error: {result.stderr.strip()}")
    return result.returncode == 0


def main():
    # First connect without database to create it and drop old objects
    conn = pymysql.connect(
        host=Config.MYSQL_HOST,
        port=Config.MYSQL_PORT,
        user=Config.MYSQL_USER,
        password=Config.MYSQL_PASSWORD,
        charset=Config.MYSQL_CHARSET,
    )
    cursor = conn.cursor()

    print("Creating database...")
    cursor.execute("CREATE DATABASE IF NOT EXISTS library_db DEFAULT CHARACTER SET utf8mb4")
    cursor.execute("USE library_db")
    conn.commit()

    # Drop existing tables in order (respect foreign keys)
    print("Dropping existing tables...")
    cursor.execute("SET FOREIGN_KEY_CHECKS = 0")
    for table in ['overdue_record', 'reservation', 'borrow_record', 'media_file', 'book', 'student', 'librarian']:
        cursor.execute(f"DROP TABLE IF EXISTS {table}")
    cursor.execute("SET FOREIGN_KEY_CHECKS = 1")
    conn.commit()

    # Drop existing views, functions, procedures
    print("Dropping existing objects...")
    for obj_type, names in [
        ('VIEW', ['v_borrow_detail', 'v_book_stats', 'v_student_stats', 'v_overdue_unreturned']),
        ('FUNCTION', ['fn_calc_overdue_days', 'fn_calc_fine', 'fn_get_borrow_count', 'fn_get_available_copies']),
        ('PROCEDURE', ['sp_borrow_book', 'sp_return_book']),
    ]:
        for name in names:
            try:
                cursor.execute(f"DROP {obj_type} IF EXISTS {name}")
            except Exception:
                pass
    conn.commit()

    cursor.close()
    conn.close()

    # Run each SQL file using mysql client
    for sql_file in SQL_FILES:
        print(f"Running {sql_file}...")
        ok = run_sql_file_with_mysql(sql_file)
        if not ok:
            print(f"  Failed to execute {sql_file}")

    print("Database initialization complete!")


if __name__ == '__main__':
    main()
