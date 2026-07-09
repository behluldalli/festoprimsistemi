"""MySQL veritabanı işlemleri."""

from __future__ import annotations

from contextlib import contextmanager
from typing import Any, Generator

import pymysql
from pymysql.cursors import DictCursor

from auth import hash_password, verify_password
from config import MYSQL_DATABASE, MYSQL_HOST, MYSQL_PASSWORD, MYSQL_PORT, MYSQL_USER
from constants import (
    DEFAULT_ADMIN_PASSWORD,
    DEFAULT_ADMIN_USERNAME,
    ROLE_ADMIN,
    ROLE_EMPLOYEE,
)

Row = dict[str, Any]

_EMPLOYEE_COLUMNS = "id, full_name, department, position"
_BONUS_RESULT_COLUMNS = """
    br.id,
    br.employee_id,
    e.full_name,
    br.period,
    br.period_code,
    br.target_no,
    br.target_name,
    br.target_bonus,
    br.achievement_rate,
    br.bonus_type,
    br.earned_bonus,
    br.created_at
"""
_USER_COLUMNS = "id, username, password_hash, role, employee_id, is_active"

_SCHEMA_STATEMENTS = (
    """
    CREATE TABLE IF NOT EXISTS employees (
        id INT AUTO_INCREMENT PRIMARY KEY,
        full_name VARCHAR(255) NOT NULL,
        department VARCHAR(255),
        position VARCHAR(255),
        is_active TINYINT(1) NOT NULL DEFAULT 1,
        created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP
    ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4
    """,
    """
    CREATE TABLE IF NOT EXISTS users (
        id INT AUTO_INCREMENT PRIMARY KEY,
        username VARCHAR(100) NOT NULL UNIQUE,
        password_hash VARCHAR(255) NOT NULL,
        role ENUM('admin', 'employee') NOT NULL,
        employee_id INT NULL,
        is_active TINYINT(1) NOT NULL DEFAULT 1,
        created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
        FOREIGN KEY (employee_id) REFERENCES employees(id)
    ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4
    """,
    """
    CREATE TABLE IF NOT EXISTS bonus_results (
        id INT AUTO_INCREMENT PRIMARY KEY,
        employee_id INT NOT NULL,
        period VARCHAR(50) NOT NULL,
        period_code VARCHAR(10) NULL,
        target_no INT NULL,
        target_name VARCHAR(255) NOT NULL,
        target_bonus DOUBLE NOT NULL,
        achievement_rate DOUBLE NOT NULL,
        bonus_type VARCHAR(100) NOT NULL,
        earned_bonus DOUBLE NOT NULL,
        created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
        FOREIGN KEY (employee_id) REFERENCES employees(id)
    ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4
    """,
    """
    CREATE TABLE IF NOT EXISTS topics (
        id INT AUTO_INCREMENT PRIMARY KEY,
        name VARCHAR(255) NOT NULL UNIQUE,
        is_active TINYINT(1) NOT NULL DEFAULT 1,
        created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP
    ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4
    """,
    """
    CREATE TABLE IF NOT EXISTS employee_bonus_profiles (
        employee_id INT PRIMARY KEY,
        total_bonus DOUBLE NOT NULL DEFAULT 0,
        FOREIGN KEY (employee_id) REFERENCES employees(id)
    ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4
    """,
    """
    CREATE TABLE IF NOT EXISTS employee_bonus_targets (
        id INT AUTO_INCREMENT PRIMARY KEY,
        employee_id INT NOT NULL,
        period_code VARCHAR(10) NOT NULL,
        target_no INT NOT NULL,
        topic_id INT NULL,
        target_name VARCHAR(255) NOT NULL,
        payment_period VARCHAR(50) NOT NULL,
        target_amount DOUBLE NOT NULL DEFAULT 0,
        bonus_type VARCHAR(100) NOT NULL DEFAULT '90-100-130 Linear',
        UNIQUE KEY uq_employee_period_target (employee_id, period_code, target_no),
        FOREIGN KEY (employee_id) REFERENCES employees(id),
        FOREIGN KEY (topic_id) REFERENCES topics(id)
    ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4
    """,
    """
    CREATE TABLE IF NOT EXISTS achievement_entries (
        id INT AUTO_INCREMENT PRIMARY KEY,
        employee_id INT NOT NULL,
        period_code VARCHAR(10) NOT NULL,
        target_no INT NOT NULL,
        achievement_rate DOUBLE NOT NULL,
        earned_bonus DOUBLE NOT NULL,
        updated_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
        UNIQUE KEY uq_achievement (employee_id, period_code, target_no),
        FOREIGN KEY (employee_id) REFERENCES employees(id)
    ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4
    """,
)


# ---------------------------------------------------------------------------
# Bağlantı
# ---------------------------------------------------------------------------


def _connect(*, database: str | None = MYSQL_DATABASE) -> pymysql.connections.Connection:
    kwargs: dict[str, Any] = {
        "host": MYSQL_HOST,
        "port": MYSQL_PORT,
        "user": MYSQL_USER,
        "password": MYSQL_PASSWORD,
        "charset": "utf8mb4",
        "cursorclass": DictCursor,
        "autocommit": False,
    }
    if database is not None:
        kwargs["database"] = database
    try:
        return pymysql.connect(**kwargs)
    except pymysql.err.OperationalError as exc:
        raise ConnectionError(
            "MySQL bağlantısı kurulamadı. MySQL sunucusunun çalıştığından ve "
            ".env dosyasındaki MYSQL_HOST, MYSQL_USER, MYSQL_PASSWORD, "
            "MYSQL_DATABASE ayarlarının doğru olduğundan emin olun."
        ) from exc


@contextmanager
def get_connection() -> Generator[pymysql.connections.Connection, None, None]:
    conn = _connect()
    try:
        yield conn
    finally:
        conn.close()


def _fetchone(conn: pymysql.connections.Connection, query: str, params: tuple = ()) -> Row | None:
    with conn.cursor() as cursor:
        cursor.execute(query, params)
        return cursor.fetchone()


def _fetchall(conn: pymysql.connections.Connection, query: str, params: tuple = ()) -> list[Row]:
    with conn.cursor() as cursor:
        cursor.execute(query, params)
        return list(cursor.fetchall())


def _execute(conn: pymysql.connections.Connection, query: str, params: tuple = ()) -> int:
    with conn.cursor() as cursor:
        cursor.execute(query, params)
        return int(cursor.lastrowid)


def _ensure_database() -> None:
    conn = _connect(database=None)
    try:
        with conn.cursor() as cursor:
            cursor.execute(
                f"CREATE DATABASE IF NOT EXISTS `{MYSQL_DATABASE}` "
                "CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci"
            )
        conn.commit()
    finally:
        conn.close()


# ---------------------------------------------------------------------------
# Şema
# ---------------------------------------------------------------------------


def init_db() -> None:
    _ensure_database()

    with get_connection() as conn:
        with conn.cursor() as cursor:
            for statement in _SCHEMA_STATEMENTS:
                cursor.execute(statement)
        _run_migrations(conn)
        conn.commit()

    _seed_default_admin()


def _table_exists(conn: pymysql.connections.Connection, table: str) -> bool:
    row = _fetchone(
        conn,
        """
        SELECT 1 AS found
        FROM information_schema.tables
        WHERE table_schema = %s AND table_name = %s
        LIMIT 1
        """,
        (MYSQL_DATABASE, table),
    )
    return row is not None


def _column_exists(conn: pymysql.connections.Connection, table: str, column: str) -> bool:
    row = _fetchone(
        conn,
        """
        SELECT 1 AS found
        FROM information_schema.columns
        WHERE table_schema = %s AND table_name = %s AND column_name = %s
        LIMIT 1
        """,
        (MYSQL_DATABASE, table, column),
    )
    return row is not None


def _index_exists(conn: pymysql.connections.Connection, table: str, index_name: str) -> bool:
    row = _fetchone(
        conn,
        """
        SELECT 1 AS found
        FROM information_schema.statistics
        WHERE table_schema = %s AND table_name = %s AND index_name = %s
        LIMIT 1
        """,
        (MYSQL_DATABASE, table, index_name),
    )
    return row is not None


def _run_migrations(conn: pymysql.connections.Connection) -> None:
    with conn.cursor() as cursor:
        if not _column_exists(conn, "bonus_results", "period_code"):
            cursor.execute("ALTER TABLE bonus_results ADD COLUMN period_code VARCHAR(10) NULL")
        if not _column_exists(conn, "bonus_results", "target_no"):
            cursor.execute("ALTER TABLE bonus_results ADD COLUMN target_no INT NULL")
        if not _index_exists(conn, "bonus_results", "uq_bonus_result"):
            cursor.execute(
                """
                ALTER TABLE bonus_results
                ADD UNIQUE KEY uq_bonus_result (employee_id, period_code, target_no)
                """
            )

        if _table_exists(conn, "achievement_entries") and _column_exists(
            conn, "achievement_entries", "slot_code"
        ):
            cursor.execute("DROP TABLE achievement_entries")
            cursor.execute(
                """
                CREATE TABLE achievement_entries (
                    id INT AUTO_INCREMENT PRIMARY KEY,
                    employee_id INT NOT NULL,
                    period_code VARCHAR(10) NOT NULL,
                    target_no INT NOT NULL,
                    achievement_rate DOUBLE NOT NULL,
                    earned_bonus DOUBLE NOT NULL,
                    updated_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP
                        ON UPDATE CURRENT_TIMESTAMP,
                    UNIQUE KEY uq_achievement (employee_id, period_code, target_no),
                    FOREIGN KEY (employee_id) REFERENCES employees(id)
                ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4
                """
            )

        if _table_exists(conn, "employee_bonus_slots"):
            target_count = _fetchone(conn, "SELECT COUNT(*) AS cnt FROM employee_bonus_targets")
            slot_count = _fetchone(conn, "SELECT COUNT(*) AS cnt FROM employee_bonus_slots")
            if (
                target_count
                and slot_count
                and int(target_count["cnt"]) == 0
                and int(slot_count["cnt"]) > 0
            ):
                _migrate_slots_to_targets(conn)

        _release_stale_inactive_usernames(conn)
        _migrate_targets_topic_id(conn)


def _migrate_targets_topic_id(conn: pymysql.connections.Connection) -> None:
    if not _table_exists(conn, "employee_bonus_targets"):
        return

    if not _column_exists(conn, "employee_bonus_targets", "topic_id"):
        with conn.cursor() as cursor:
            cursor.execute(
                "ALTER TABLE employee_bonus_targets ADD COLUMN topic_id INT NULL AFTER target_no"
            )

    rows = _fetchall(
        conn,
        """
        SELECT ebt.id, ebt.target_name
        FROM employee_bonus_targets ebt
        WHERE ebt.topic_id IS NULL AND ebt.target_name <> ''
        """,
    )
    for row in rows:
        topic = _fetchone(
            conn,
            "SELECT id FROM topics WHERE name = %s AND is_active = 1",
            (row["target_name"],),
        )
        if topic:
            _execute(
                conn,
                "UPDATE employee_bonus_targets SET topic_id = %s WHERE id = %s",
                (topic["id"], row["id"]),
            )


def _release_stale_inactive_usernames(conn: pymysql.connections.Connection) -> None:
    """Eski pasifleştirmelerde kalan kullanıcı adlarını serbest bırakır."""
    rows = _fetchall(
        conn,
        """
        SELECT id, username
        FROM users
        WHERE is_active = 0 AND username NOT LIKE '%%__inactive__%%'
        """,
    )
    for user in rows:
        freed = f"{user['username']}__inactive__{user['id']}"
        _execute(conn, "UPDATE users SET username = %s WHERE id = %s", (freed, user["id"]))


def _seed_default_admin() -> None:
    with get_connection() as conn:
        admin_exists = _fetchone(
            conn,
            "SELECT 1 AS found FROM users WHERE role = %s AND is_active = 1 LIMIT 1",
            (ROLE_ADMIN,),
        )
        if admin_exists:
            return

        _execute(
            conn,
            """
            INSERT INTO users (username, password_hash, role, employee_id)
            VALUES (%s, %s, %s, NULL)
            """,
            (DEFAULT_ADMIN_USERNAME, hash_password(DEFAULT_ADMIN_PASSWORD), ROLE_ADMIN),
        )
        conn.commit()


# ---------------------------------------------------------------------------
# Kimlik doğrulama
# ---------------------------------------------------------------------------


def authenticate_user(username: str, password: str) -> Row | None:
    username = username.strip()
    if not username or not password:
        return None

    with get_connection() as conn:
        user = _fetchone(
            conn,
            f"""
            SELECT {_USER_COLUMNS}
            FROM users
            WHERE username = %s AND is_active = 1
            """,
            (username,),
        )

    if user is None or not verify_password(password, user["password_hash"]):
        return None

    return user


def get_employee_by_id(employee_id: int) -> Row | None:
    with get_connection() as conn:
        return _fetchone(
            conn,
            f"""
            SELECT {_EMPLOYEE_COLUMNS}
            FROM employees
            WHERE id = %s AND is_active = 1
            """,
            (employee_id,),
        )


# ---------------------------------------------------------------------------
# Çalışanlar
# ---------------------------------------------------------------------------


def add_employee_with_user(
    full_name: str,
    department: str,
    position: str,
    username: str,
    password: str,
) -> int:
    full_name = full_name.strip()
    username = username.strip().lower()
    password = password.strip()

    if not full_name:
        raise ValueError("Çalışan adı boş olamaz.")
    if not username:
        raise ValueError("Kullanıcı adı boş olamaz.")
    if len(password) < 4:
        raise ValueError("Şifre en az 4 karakter olmalıdır.")

    with get_connection() as conn:
        active_user = _fetchone(
            conn,
            "SELECT id FROM users WHERE username = %s AND is_active = 1",
            (username,),
        )
        if active_user:
            raise ValueError("Bu kullanıcı adı zaten kullanılıyor.")

        _release_inactive_username(conn, username)

        try:
            employee_id = _execute(
                conn,
                "INSERT INTO employees (full_name, department, position) VALUES (%s, %s, %s)",
                (full_name, department.strip(), position.strip()),
            )
            _execute(
                conn,
                """
                INSERT INTO users (username, password_hash, role, employee_id)
                VALUES (%s, %s, %s, %s)
                """,
                (username, hash_password(password), ROLE_EMPLOYEE, employee_id),
            )
            conn.commit()
            return employee_id
        except Exception:
            conn.rollback()
            raise


def _release_inactive_username(conn: pymysql.connections.Connection, username: str) -> None:
    """Pasif kullanıcıların kullanıcı adını serbest bırakır (UNIQUE çakışmasını önler)."""
    inactive_users = _fetchall(
        conn,
        "SELECT id, username FROM users WHERE username = %s AND is_active = 0",
        (username,),
    )
    for user in inactive_users:
        freed = f"{user['username']}__inactive__{user['id']}"
        _execute(conn, "UPDATE users SET username = %s WHERE id = %s", (freed, user["id"]))


def deactivate_employee(employee_id: int) -> None:
    with get_connection() as conn:
        employee = _fetchone(
            conn,
            "SELECT id FROM employees WHERE id = %s AND is_active = 1",
            (employee_id,),
        )
        if employee is None:
            raise ValueError("Çalışan bulunamadı.")

        user = _fetchone(
            conn,
            "SELECT id, username FROM users WHERE employee_id = %s AND is_active = 1",
            (employee_id,),
        )

        with conn.cursor() as cursor:
            cursor.execute("UPDATE employees SET is_active = 0 WHERE id = %s", (employee_id,))
            if user:
                freed_username = f"{user['username']}__inactive__{user['id']}"
                cursor.execute(
                    "UPDATE users SET username = %s, is_active = 0 WHERE id = %s",
                    (freed_username, user["id"]),
                )
            else:
                cursor.execute(
                    "UPDATE users SET is_active = 0 WHERE employee_id = %s",
                    (employee_id,),
                )
        conn.commit()


def list_employees() -> list[Row]:
    with get_connection() as conn:
        return _fetchall(
            conn,
            """
            SELECT
                e.id,
                e.full_name,
                e.department,
                e.position,
                u.username
            FROM employees e
            LEFT JOIN users u ON u.employee_id = e.id AND u.is_active = 1
            WHERE e.is_active = 1
            ORDER BY e.full_name
            """,
        )


# ---------------------------------------------------------------------------
# Prim sonuçları
# ---------------------------------------------------------------------------


def save_bonus_result(
    employee_id: int,
    period: str,
    target_name: str,
    target_bonus: float,
    achievement_rate: float,
    bonus_type: str,
    earned_bonus: float,
    *,
    period_code: str | None = None,
    target_no: int | None = None,
) -> int:
    return upsert_bonus_result(
        employee_id,
        period,
        target_name,
        target_bonus,
        achievement_rate,
        bonus_type,
        earned_bonus,
        period_code=period_code,
        target_no=target_no,
    )


def upsert_bonus_result(
    employee_id: int,
    period: str,
    target_name: str,
    target_bonus: float,
    achievement_rate: float,
    bonus_type: str,
    earned_bonus: float,
    *,
    period_code: str | None = None,
    target_no: int | None = None,
) -> int:
    with get_connection() as conn:
        if period_code is not None and target_no is not None:
            _execute(
                conn,
                """
                INSERT INTO bonus_results (
                    employee_id, period, period_code, target_no, target_name,
                    target_bonus, achievement_rate, bonus_type, earned_bonus
                )
                VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s)
                ON DUPLICATE KEY UPDATE
                    period = VALUES(period),
                    target_name = VALUES(target_name),
                    target_bonus = VALUES(target_bonus),
                    achievement_rate = VALUES(achievement_rate),
                    bonus_type = VALUES(bonus_type),
                    earned_bonus = VALUES(earned_bonus)
                """,
                (
                    employee_id,
                    period,
                    period_code,
                    target_no,
                    target_name,
                    target_bonus,
                    achievement_rate,
                    bonus_type,
                    earned_bonus,
                ),
            )
            row = _fetchone(
                conn,
                """
                SELECT id FROM bonus_results
                WHERE employee_id = %s AND period_code = %s AND target_no = %s
                """,
                (employee_id, period_code, target_no),
            )
            conn.commit()
            assert row is not None
            return int(row["id"])

        result_id = _execute(
            conn,
            """
            INSERT INTO bonus_results (
                employee_id, period, period_code, target_no, target_name,
                target_bonus, achievement_rate, bonus_type, earned_bonus
            )
            VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s)
            """,
            (
                employee_id,
                period,
                period_code,
                target_no,
                target_name,
                target_bonus,
                achievement_rate,
                bonus_type,
                earned_bonus,
            ),
        )
        conn.commit()
        return result_id


def list_bonus_results() -> list[Row]:
    with get_connection() as conn:
        return _fetchall(
            conn,
            f"""
            SELECT {_BONUS_RESULT_COLUMNS}
            FROM bonus_results br
            JOIN employees e ON e.id = br.employee_id
            ORDER BY br.created_at DESC, br.id DESC
            """,
        )


def list_bonus_results_for_employee(employee_id: int) -> list[Row]:
    with get_connection() as conn:
        return _fetchall(
            conn,
            f"""
            SELECT {_BONUS_RESULT_COLUMNS}
            FROM bonus_results br
            JOIN employees e ON e.id = br.employee_id
            WHERE br.employee_id = %s
            ORDER BY br.created_at DESC, br.id DESC
            """,
            (employee_id,),
        )


def get_employee_bonus_summary(employee_id: int) -> dict[str, Any]:
    with get_connection() as conn:
        row = _fetchone(
            conn,
            """
            SELECT
                COUNT(*) AS record_count,
                COALESCE(SUM(earned_bonus), 0) AS total_earned
            FROM bonus_results
            WHERE employee_id = %s
            """,
            (employee_id,),
        )

    assert row is not None
    return {
        "record_count": int(row["record_count"]),
        "total_earned": float(row["total_earned"]),
    }


# ---------------------------------------------------------------------------
# Konular
# ---------------------------------------------------------------------------


def add_topic(name: str) -> int:
    name = name.strip()
    if not name:
        raise ValueError("Konu adı boş olamaz.")

    with get_connection() as conn:
        existing = _fetchone(conn, "SELECT 1 AS found FROM topics WHERE name = %s", (name,))
        if existing:
            raise ValueError("Bu konu zaten kayıtlı.")

        topic_id = _execute(conn, "INSERT INTO topics (name) VALUES (%s)", (name,))
        conn.commit()
        return topic_id


def list_topics() -> list[Row]:
    with get_connection() as conn:
        return _fetchall(
            conn,
            """
            SELECT id, name, is_active, created_at
            FROM topics
            WHERE is_active = 1
            ORDER BY name
            """,
        )


def deactivate_topic(topic_id: int) -> None:
    with get_connection() as conn:
        _execute(conn, "UPDATE topics SET is_active = 0 WHERE id = %s", (topic_id,))
        conn.commit()


def get_or_create_topic(name: str) -> int:
    """Konu adına göre ID döner; yoksa oluşturur."""
    name = name.strip()
    if not name:
        raise ValueError("Konu adı boş olamaz.")

    with get_connection() as conn:
        row = _fetchone(
            conn,
            "SELECT id FROM topics WHERE name = %s AND is_active = 1",
            (name,),
        )
        if row:
            return int(row["id"])

    return add_topic(name)


# ---------------------------------------------------------------------------
# Prim planı (çoklu hedef)
# ---------------------------------------------------------------------------


def _migrate_slots_to_targets(conn: pymysql.connections.Connection) -> None:
    from constants import ACHIEVEMENT_PERIODS, PERIOD_QUARTER, PERIOD_YEAR_END

    slot_period_map = {
        "Q1": "Q1",
        "Q2": "Q2",
        "Q3": "Q3",
        "Q4": "Q4",
        "YS1": "Q4",
        "YS2": "Q4",
    }
    slot_payment_map = {
        "Q1": PERIOD_QUARTER,
        "Q2": PERIOD_QUARTER,
        "Q3": PERIOD_QUARTER,
        "Q4": PERIOD_QUARTER,
        "YS1": PERIOD_YEAR_END,
        "YS2": PERIOD_YEAR_END,
    }
    ys_counter: dict[str, int] = {p: 8 for p in ACHIEVEMENT_PERIODS}

    rows = _fetchall(
        conn,
        """
        SELECT s.employee_id, s.slot_code, s.target_amount, s.bonus_type, t.name AS topic_name
        FROM employee_bonus_slots s
        LEFT JOIN topics t ON t.id = s.topic_id
        """,
    )
    for row in rows:
        if not row.get("topic_name") and float(row.get("target_amount") or 0) <= 0:
            continue

        period_code = slot_period_map.get(row["slot_code"])
        if not period_code:
            continue

        if row["slot_code"].startswith("YS"):
            target_no = ys_counter[period_code]
            ys_counter[period_code] += 1
            target_name = row["topic_name"] or f"Hedef {target_no}"
        else:
            target_no = int(row["slot_code"][1])
            target_name = row["topic_name"] or f"Hedef {target_no}"

        _execute(
            conn,
            """
            INSERT INTO employee_bonus_targets (
                employee_id, period_code, target_no, target_name,
                payment_period, target_amount, bonus_type
            )
            VALUES (%s, %s, %s, %s, %s, %s, %s)
            ON DUPLICATE KEY UPDATE
                target_name = VALUES(target_name),
                payment_period = VALUES(payment_period),
                target_amount = VALUES(target_amount),
                bonus_type = VALUES(bonus_type)
            """,
            (
                row["employee_id"],
                period_code,
                target_no,
                target_name,
                slot_payment_map[row["slot_code"]],
                float(row.get("target_amount") or 0),
                row.get("bonus_type") or "90-100-130 Linear",
            ),
        )


def get_employee_bonus_profile(employee_id: int) -> Row | None:
    with get_connection() as conn:
        return _fetchone(
            conn,
            "SELECT employee_id, total_bonus FROM employee_bonus_profiles WHERE employee_id = %s",
            (employee_id,),
        )


def get_employee_bonus_targets(employee_id: int, period_code: str | None = None) -> list[Row]:
    base_sql = """
        SELECT
            ebt.id,
            ebt.employee_id,
            ebt.period_code,
            ebt.target_no,
            ebt.topic_id,
            COALESCE(t.name, ebt.target_name) AS target_name,
            ebt.payment_period,
            ebt.target_amount,
            ebt.bonus_type
        FROM employee_bonus_targets ebt
        LEFT JOIN topics t ON t.id = ebt.topic_id
        WHERE ebt.employee_id = %s
    """
    with get_connection() as conn:
        if period_code:
            return _fetchall(
                conn,
                base_sql + " AND ebt.period_code = %s ORDER BY ebt.target_no",
                (employee_id, period_code),
            )
        return _fetchall(
            conn,
            base_sql + " ORDER BY ebt.period_code, ebt.target_no",
            (employee_id,),
        )


def list_bonus_plan_rows() -> list[Row]:
    from constants import ACHIEVEMENT_PERIODS

    employees = list_employees()
    plans: list[Row] = []
    for employee in employees:
        profile = get_employee_bonus_profile(employee["id"])
        all_targets = get_employee_bonus_targets(employee["id"])
        period_targets: dict[str, list[Row]] = {p: [] for p in ACHIEVEMENT_PERIODS}
        for target in all_targets:
            if target["period_code"] in period_targets:
                period_targets[target["period_code"]].append(target)

        plans.append(
            {
                "employee_id": employee["id"],
                "full_name": employee["full_name"],
                "department": employee["department"],
                "position": employee["position"],
                "total_bonus": float(profile["total_bonus"]) if profile else 0.0,
                "period_targets": period_targets,
            }
        )
    return plans


def save_employee_bonus_plan(
    employee_id: int,
    total_bonus: float,
    period_targets: dict[str, list[dict[str, Any]]],
) -> None:
    with get_connection() as conn:
        _execute(
            conn,
            """
            INSERT INTO employee_bonus_profiles (employee_id, total_bonus)
            VALUES (%s, %s)
            ON DUPLICATE KEY UPDATE total_bonus = VALUES(total_bonus)
            """,
            (employee_id, total_bonus),
        )

        for period_code, targets in period_targets.items():
            with conn.cursor() as cursor:
                cursor.execute(
                    "DELETE FROM employee_bonus_targets WHERE employee_id = %s AND period_code = %s",
                    (employee_id, period_code),
                )

            for index, target in enumerate(targets, start=1):
                target_amount = float(target.get("target_amount") or 0)
                if target_amount <= 0:
                    continue

                topic_id = target.get("topic_id")
                target_name = (target.get("target_name") or f"Hedef {index}").strip()
                if not target_name:
                    target_name = f"Hedef {index}"

                if topic_id:
                    topic = _fetchone(
                        conn,
                        "SELECT name FROM topics WHERE id = %s AND is_active = 1",
                        (topic_id,),
                    )
                    if topic:
                        topic_name = topic["name"]
                        if not target_name or target_name.startswith("Hedef "):
                            target_name = topic_name
                        elif target_name == topic_name:
                            target_name = topic_name
                        # Aksi halde özel ad korunur (örn. "Satış Hedefi #2")
                    else:
                        topic_id = None

                _execute(
                    conn,
                    """
                    INSERT INTO employee_bonus_targets (
                        employee_id, period_code, target_no, topic_id, target_name,
                        payment_period, target_amount, bonus_type
                    )
                    VALUES (%s, %s, %s, %s, %s, %s, %s, %s)
                    """,
                    (
                        employee_id,
                        period_code,
                        int(target.get("target_no") or index),
                        int(topic_id) if topic_id else None,
                        target_name,
                        target.get("payment_period") or "Çeyrek",
                        target_amount,
                        target.get("bonus_type") or "90-100-130 Linear",
                    ),
                )
        conn.commit()


def find_employee_by_name(full_name: str) -> Row | None:
    full_name = full_name.strip()
    if not full_name:
        return None
    with get_connection() as conn:
        return _fetchone(
            conn,
            """
            SELECT id, full_name, department, position
            FROM employees
            WHERE is_active = 1 AND full_name = %s
            LIMIT 1
            """,
            (full_name,),
        )


# ---------------------------------------------------------------------------
# Gerçekleşme girişi
# ---------------------------------------------------------------------------


def list_achievement_rows(employee_id: int, period_code: str) -> list[Row]:
    targets = get_employee_bonus_targets(employee_id, period_code)
    achievements = _get_achievement_map(employee_id, period_code)

    rows: list[Row] = []
    for target in targets:
        if float(target.get("target_amount") or 0) <= 0:
            continue
        achievement = achievements.get(int(target["target_no"]), {})
        rows.append(
            {
                "period_code": period_code,
                "target_no": int(target["target_no"]),
                "topic_id": target.get("topic_id"),
                "target_name": target["target_name"],
                "payment_period": target["payment_period"],
                "target_amount": float(target["target_amount"] or 0),
                "bonus_type": target["bonus_type"],
                "achievement_rate": achievement.get("achievement_rate"),
                "earned_bonus": achievement.get("earned_bonus"),
            }
        )
    return rows


def list_all_achievement_rows(employee_id: int) -> list[Row]:
    """Çalışanın Q1–Q4 tüm hedeflerini gerçekleşme verileriyle döner."""
    from constants import ACHIEVEMENT_PERIODS

    rows: list[Row] = []
    for period_code in ACHIEVEMENT_PERIODS:
        rows.extend(list_achievement_rows(employee_id, period_code))
    return rows


def _get_achievement_map(employee_id: int, period_code: str) -> dict[int, Row]:
    with get_connection() as conn:
        rows = _fetchall(
            conn,
            """
            SELECT period_code, target_no, achievement_rate, earned_bonus
            FROM achievement_entries
            WHERE employee_id = %s AND period_code = %s
            """,
            (employee_id, period_code),
        )

    return {int(row["target_no"]): row for row in rows}


def save_achievement_entry(
    employee_id: int,
    period_code: str,
    target_no: int,
    achievement_rate: float,
    earned_bonus: float,
) -> None:
    with get_connection() as conn:
        _execute(
            conn,
            """
            INSERT INTO achievement_entries (
                employee_id, period_code, target_no, achievement_rate, earned_bonus
            )
            VALUES (%s, %s, %s, %s, %s)
            ON DUPLICATE KEY UPDATE
                achievement_rate = VALUES(achievement_rate),
                earned_bonus = VALUES(earned_bonus)
            """,
            (employee_id, period_code, target_no, achievement_rate, earned_bonus),
        )
        conn.commit()


def save_bonus_result_from_achievement(
    employee_id: int,
    period_code: str,
    target_no: int,
    target_name: str,
    payment_period: str,
    target_bonus: float,
    achievement_rate: float,
    bonus_type: str,
    earned_bonus: float,
) -> None:
    save_achievement_entry(employee_id, period_code, target_no, achievement_rate, earned_bonus)
    upsert_bonus_result(
        employee_id,
        payment_period,
        target_name,
        target_bonus,
        achievement_rate,
        bonus_type,
        earned_bonus,
        period_code=period_code,
        target_no=target_no,
    )
