import psycopg2
from psycopg2 import sql
from pathlib import Path

DB_HOST = "localhost"
DB_PORT = 5432
DB_USER = "postgres"
DB_PASSWORD = "randpasswd"

DB_NAME = "github_analytics_test"

SQL_FILES = [
    "schema.sql",
    "seed.sql",
    "test1.sql",
    "test2.sql",
    "check.sql"
]


BASE_DIR = Path(__file__).resolve().parent


def recreate_database():
    print("СТВОРЕННЯ НОВОЇ БАЗИ ДАНИХ")

    conn = psycopg2.connect(
        host=DB_HOST,
        port=DB_PORT,
        user=DB_USER,
        password=DB_PASSWORD,
        dbname="postgres"
    )

    conn.autocommit = True

    try:
        with conn.cursor() as cursor:

            cursor.execute(
                """
                SELECT pg_terminate_backend(pid)
                FROM pg_stat_activity
                WHERE datname = %s
                AND pid <> pg_backend_pid();
                """,
                (DB_NAME,)
            )

            cursor.fetchall()

            cursor.execute(
                sql.SQL("DROP DATABASE IF EXISTS {}").format(
                    sql.Identifier(DB_NAME)
                )
            )

            print(f"[OK] Стару БД {DB_NAME} видалено (якщо існувала).")

            cursor.execute(
                sql.SQL("CREATE DATABASE {}").format(
                    sql.Identifier(DB_NAME)
                )
            )

            print(f"[OK] Нову БД {DB_NAME} створено.")

    finally:
        conn.close()



def run_sql_file(conn, filename):

    file_path = BASE_DIR / filename

    print(f"Виконання файлу: {filename}")

    sql_text = file_path.read_text(encoding="utf-8")

    try:
        with conn.cursor() as cursor:

            cursor.execute(sql_text)

            if cursor.description:

                columns = [
                    description[0]
                    for description in cursor.description
                ]

                rows = cursor.fetchall()

                print("\nРезультат запиту:")

                print(" | ".join(columns))

                print("-" * 60)

                for row in rows:
                    print(" | ".join(str(value) for value in row))

        conn.commit()

        print(f"\n[OK] {filename} виконано успішно.")

        for notice in conn.notices:
            print(notice.rstrip())

        conn.notices.clear()

    except Exception as error:

        conn.rollback()

        print(f"\n[ERROR] Помилка у файлі {filename}:")
        print(error)

        raise



def main():
    print("ПОЧАТОК ТЕСТУВАННЯ БАЗИ ДАНИХ")

    if DB_NAME.lower() in ("postgres", "template0", "template1"):
        raise ValueError("Не можна використовувати службову БД")

    for filename in SQL_FILES:

        if not (BASE_DIR / filename).is_file():
            raise FileNotFoundError(
                f"Не знайдено SQL-файл: {filename}"
            )

    recreate_database()

    conn = psycopg2.connect(
        host=DB_HOST,
        port=DB_PORT,
        user=DB_USER,
        password=DB_PASSWORD,
        dbname=DB_NAME
    )

    try:
        for filename in SQL_FILES:
            run_sql_file(conn, filename)

    finally:
        conn.close()

    print("ТЕСТУВАННЯ ЗАВЕРШЕНО")

if __name__ == "__main__":
    main()
