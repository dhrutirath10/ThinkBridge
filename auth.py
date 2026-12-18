
import bcrypt
import sqlite3
import streamlit as st

from database import get_connection


def register_user(username, password, role):
    password_hash = bcrypt.hashpw(
        password.encode(),
        bcrypt.gensalt()
    ).decode()

    conn = get_connection()

    try:
        conn.execute("""
            INSERT INTO users
            (username, password_hash, role)
            VALUES (?, ?, ?)
        """, (username, password_hash, role))

        conn.commit()
        return True

    except sqlite3.IntegrityError:
        return False

    finally:
        conn.close()


def login_user(username, password):
    conn = get_connection()

    user = conn.execute("""
        SELECT * FROM users
        WHERE username = ?
    """, (username,)).fetchone()

    conn.close()

    if user and bcrypt.checkpw(
        password.encode(),
        user["password_hash"].encode()
    ):
        return {
            "id": user["id"],
            "username": user["username"],
            "role": user["role"]
        }

    return None


def auth_page():

    st.title("ThinkBridge")
    st.caption("Think deeper. Grow independently.")

    login_tab, signup_tab = st.tabs([
        "Sign In",
        "Create Account"
    ])

    with login_tab:

        with st.form("login_form"):

            username = st.text_input("Username")
            password = st.text_input(
                "Password", type="password"
            )

            submit = st.form_submit_button(
                "Sign In", type="primary"
            )

            if submit:

                user = login_user(
                    username.strip().lower(),
                    password
                )

                if user:
                    st.session_state["user"] = user
                    st.rerun()

                else:
                    st.error("Invalid username or password.")

    with signup_tab:

        with st.form("signup_form"):

            username = st.text_input("Choose a username")

            password = st.text_input(
                "Choose a password", type="password"
            )

            confirm = st.text_input(
                "Confirm password", type="password"
            )

            role = st.selectbox(
                "I want to join as",
                ["Learner", "Coach"]
            )

            submit = st.form_submit_button(
                "Create Account", type="primary"
            )

            if submit:

                if len(username.strip()) < 3:
                    st.warning("Username is too short.")

                elif len(password) < 8:
                    st.warning(
                        "Use at least 8 characters."
                    )

                elif len(password.encode()) > 72:
                    st.warning("Password is too long.")

                elif password != confirm:
                    st.warning("Passwords do not match.")

                elif register_user(
                    username.strip().lower(),
                    password,
                    role
                ):
                    st.success(
                        "Account created! You can now sign in."
                    )

                else:
                    st.error("Username already exists.")
