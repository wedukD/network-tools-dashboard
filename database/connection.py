"""
database/connection.py
----------------------
Provides get_db_connection() with automatic secrets fallback:
  1. Tries st.secrets["db"]  (Streamlit Cloud deployment)
  2. Falls back to .env      (local development)
"""

import os
import streamlit as st
import mysql.connector
from mysql.connector import Error
from dotenv import load_dotenv

load_dotenv()  # no-op if .env doesn't exist


def _get_config() -> dict:
    """
    Return DB config dict from st.secrets if available,
    otherwise from environment variables loaded from .env.
    """
    try:
        # Streamlit Cloud: secrets.toml [db] section
        cfg = st.secrets["db"]
        return {
            "host":     cfg["host"],
            "user":     cfg["user"],
            "password": cfg["password"],
            "database": cfg["database"],
            "port":     int(cfg.get("port", 3306)),
        }
    except (KeyError, FileNotFoundError):
        # Local development: .env file
        return {
            "host":     os.getenv("DB_HOST",     "localhost"),
            "user":     os.getenv("DB_USER",     "app_user"),
            "password": os.getenv("DB_PASSWORD", ""),
            "database": os.getenv("DB_NAME",     "network_tools_db"),
            "port":     int(os.getenv("DB_PORT", 3306)),
        }


def get_db_connection():
    """
    Return an open mysql.connector connection.

    Usage:
        conn = get_db_connection()
        if conn:
            cursor = conn.cursor(dictionary=True)
            ...
            cursor.close()
            conn.close()

    Returns None and shows st.error on failure.
    """
    config = _get_config()
    try:
        conn = mysql.connector.connect(
            host=config["host"],
            user=config["user"],
            password=config["password"],
            database=config["database"],
            port=config["port"],
            connection_timeout=10,
            autocommit=False,
        )
        if conn.is_connected():
            return conn
    except Error as e:
        st.error(f"❌ Database connection failed: {e}")
        return None
