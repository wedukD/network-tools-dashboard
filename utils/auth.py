"""
utils/auth.py
-------------
User registration, login, and calculation CRUD backed by MySQL.
Passwords are hashed with bcrypt (cost factor 12).
"""

import json
import bcrypt
import streamlit as st
from database.connection import get_db_connection


# ─────────────────────────────────────────────
#  Registration
# ─────────────────────────────────────────────

def register_user(username: str, email: str, password: str) -> dict:
    """
    Hash password and insert new user row.

    Returns:
        {"success": True, "user_id": int}
        {"success": False, "error": str}
    """
    if not username or not email or not password:
        return {"success": False, "error": "All fields are required."}
    if len(password) < 6:
        return {"success": False, "error": "Password must be at least 6 characters."}

    pw_hash = bcrypt.hashpw(password.encode("utf-8"), bcrypt.gensalt(rounds=12))

    conn = get_db_connection()
    if conn is None:
        return {"success": False, "error": "Database unavailable."}

    try:
        cursor = conn.cursor()
        cursor.execute(
            "INSERT INTO users (username, email, password_hash) VALUES (%s, %s, %s)",
            (username.strip(), email.strip().lower(), pw_hash.decode("utf-8")),
        )
        conn.commit()
        user_id = cursor.lastrowid
        cursor.close()
        return {"success": True, "user_id": user_id}
    except Exception as e:
        conn.rollback()
        error_msg = str(e)
        if "Duplicate entry" in error_msg and "uq_username" in error_msg:
            return {"success": False, "error": "Username already taken."}
        if "Duplicate entry" in error_msg and "uq_email" in error_msg:
            return {"success": False, "error": "Email already registered."}
        return {"success": False, "error": f"Registration failed: {error_msg}"}
    finally:
        conn.close()


# ─────────────────────────────────────────────
#  Login
# ─────────────────────────────────────────────

def login_user(username: str, password: str):
    """
    Verify credentials against stored bcrypt hash.

    Returns:
        {"success": True, "user_id": int, "username": str}
        {"success": False, "error": str}
    """
    if not username or not password:
        return {"success": False, "error": "Username and password required."}

    conn = get_db_connection()
    if conn is None:
        return {"success": False, "error": "Database unavailable."}

    try:
        cursor = conn.cursor(dictionary=True)
        cursor.execute(
            "SELECT id, username, password_hash FROM users WHERE username = %s",
            (username.strip(),),
        )
        row = cursor.fetchone()
        cursor.close()

        if row is None:
            return {"success": False, "error": "Invalid username or password."}

        if bcrypt.checkpw(password.encode("utf-8"), row["password_hash"].encode("utf-8")):
            return {"success": True, "user_id": row["id"], "username": row["username"]}
        else:
            return {"success": False, "error": "Invalid username or password."}
    except Exception as e:
        return {"success": False, "error": f"Login error: {e}"}
    finally:
        conn.close()


# ─────────────────────────────────────────────
#  Calculation CRUD
# ─────────────────────────────────────────────

def save_calculation(user_id: int, tool_name: str, input_dict: dict, result_dict: dict) -> dict:
    """
    Serialize and persist a calculation result for a user.

    Returns:
        {"success": True, "calc_id": int}
        {"success": False, "error": str}
    """
    conn = get_db_connection()
    if conn is None:
        return {"success": False, "error": "Database unavailable."}

    try:
        cursor = conn.cursor()
        cursor.execute(
            """INSERT INTO user_calculations (user_id, tool_name, input_json, result_json)
               VALUES (%s, %s, %s, %s)""",
            (
                user_id,
                tool_name,
                json.dumps(input_dict),
                json.dumps(result_dict),
            ),
        )
        conn.commit()
        calc_id = cursor.lastrowid
        cursor.close()
        return {"success": True, "calc_id": calc_id}
    except Exception as e:
        conn.rollback()
        return {"success": False, "error": f"Save failed: {e}"}
    finally:
        conn.close()


def get_user_calculations(user_id: int) -> list:
    """
    Retrieve all saved calculations for a user, newest first.

    Returns list of dicts with keys:
        id, tool_name, input_json (dict), result_json (dict), created_at
    """
    conn = get_db_connection()
    if conn is None:
        return []

    try:
        cursor = conn.cursor(dictionary=True)
        cursor.execute(
            """SELECT id, tool_name, input_json, result_json, created_at
               FROM user_calculations
               WHERE user_id = %s
               ORDER BY created_at DESC""",
            (user_id,),
        )
        rows = cursor.fetchall()
        cursor.close()

        # Deserialize JSON strings → dicts
        for row in rows:
            if isinstance(row["input_json"], str):
                row["input_json"] = json.loads(row["input_json"])
            if isinstance(row["result_json"], str):
                row["result_json"] = json.loads(row["result_json"])
        return rows
    except Exception as e:
        st.error(f"Could not load calculations: {e}")
        return []
    finally:
        conn.close()


def delete_calculation(calc_id: int, user_id: int) -> dict:
    """
    Delete a calculation row only if it belongs to the requesting user.

    Returns:
        {"success": True}
        {"success": False, "error": str}
    """
    conn = get_db_connection()
    if conn is None:
        return {"success": False, "error": "Database unavailable."}

    try:
        cursor = conn.cursor()
        cursor.execute(
            "DELETE FROM user_calculations WHERE id = %s AND user_id = %s",
            (calc_id, user_id),
        )
        conn.commit()
        affected = cursor.rowcount
        cursor.close()

        if affected == 0:
            return {"success": False, "error": "Record not found or access denied."}
        return {"success": True}
    except Exception as e:
        conn.rollback()
        return {"success": False, "error": f"Delete failed: {e}"}
    finally:
        conn.close()
