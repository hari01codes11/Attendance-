"""Student Attendance Management System - Python + Streamlit + SQLite
Run:  python -m streamlit run app.py
"""
import base64
import hashlib
import html
import os
import sqlite3
from datetime import date

import pandas as pd
import streamlit as st

DB = os.path.join(os.path.dirname(os.path.abspath(__file__)), "attendance.db")
DEPARTMENTS = ["Computer Science", "Information Technology", "BCA", "Commerce", "Maths", "Other"]


# ---------------- DATABASE ----------------
def run(sql, params=()):
    """Run one SQL command and return the rows."""
    con = sqlite3.connect(DB)
    try:
        with con:
            return con.execute(sql, params).fetchall()
    finally:
        con.close()


def create_tables():
    run("""CREATE TABLE IF NOT EXISTS users(
        email TEXT PRIMARY KEY, name TEXT, salt BLOB, password BLOB)""")
    run("""CREATE TABLE IF NOT EXISTS students(
        roll TEXT PRIMARY KEY, name TEXT, department TEXT, year TEXT, phone TEXT)""")
    run("""CREATE TABLE IF NOT EXISTS attendance(
        roll TEXT, day TEXT, status TEXT, PRIMARY KEY(roll, day))""")


def hash_password(password, salt):
    return hashlib.pbkdf2_hmac("sha256", password.encode(), salt, 100_000)


def report():
    """Attendance percentage = present days / total days * 100"""
    rows = run("""SELECT s.roll, s.name, s.department, s.year, s.phone,
                  COUNT(a.day), COALESCE(SUM(a.status='Present'), 0)
                  FROM students s LEFT JOIN attendance a ON s.roll = a.roll
                  GROUP BY s.roll ORDER BY s.roll""")
    df = pd.DataFrame(rows, columns=["Roll No", "Name", "Department", "Year",
                                     "Phone", "Total Days", "Present"])
    df["Percentage"] = [round(p * 100 / t, 1) if t else None
                        for p, t in zip(df["Present"], df["Total Days"])]
    return df


# ---------------- DESIGN ----------------
def svg_uri(svg):
    return "data:image/svg+xml;base64," + base64.b64encode(svg.encode()).decode()


def set_style():
    # Blue circuit-board background, drawn with code (no image file needed)
    bg = svg_uri("""<svg xmlns='http://www.w3.org/2000/svg' width='240' height='240'>
    <g stroke='#1e90ff' stroke-width='2' fill='none' opacity='.35'>
    <path d='M0 40H70L100 70V140'/><path d='M240 40H180L150 10V0'/>
    <path d='M150 240V190L180 160H240'/><path d='M0 160H40L70 190V240'/>
    <path d='M100 140L130 170H150'/></g>
    <g fill='#6fe7ff' opacity='.7'><circle cx='100' cy='140' r='5'/>
    <circle cx='150' cy='170' r='5'/><circle cx='70' cy='40' r='4'/>
    <circle cx='180' cy='160' r='4'/></g></svg>""")
    st.markdown(f"""<style>
    .stApp {{background: url("{bg}"), linear-gradient(160deg,#020b24,#0a3d7a,#020b24);}}
    header[data-testid="stHeader"] {{background: transparent;}}
    h1, h2, h3 {{color:#5ee7ff !important; text-align:center;}}
    label p, .stApp p {{color:white; font-weight:600;}}
    div.stButton > button, div.stFormSubmitButton > button, div.stDownloadButton > button {{
        background:#ff4f86; border:none; width:100%;}}
    div.stButton > button p, div.stFormSubmitButton > button p,
    div.stDownloadButton > button p {{color:#14001f;}}
    div.stButton > button:hover, div.stFormSubmitButton > button:hover {{background:white;}}
    .stElementContainer:has(button[kind]), .stButton, .stFormSubmitButton, .stDownloadButton {{width:100% !important;}}
    [data-testid="stAlertContainer"] {{background:white;}}
    [data-testid="stAlertContainer"] p {{color:#14001f !important;}}
    [data-testid="stExpander"] details, [data-testid="stExpander"] summary {{background:#06183f !important; color:white;}}
    [data-testid="stForm"] {{background:rgba(2,11,36,.75); border:1px solid #1e90ff;}}
    </style>""", unsafe_allow_html=True)


def picture(emoji, title, color):
    """Makes the picture shown on each dashboard card."""
    return svg_uri(f"""<svg xmlns='http://www.w3.org/2000/svg' width='300' height='170'>
    <rect width='300' height='170' rx='14' fill='{color}'/>
    <circle cx='150' cy='70' r='48' fill='white' opacity='.9'/>
    <text x='150' y='90' font-size='54' text-anchor='middle'>{emoji}</text>
    <text x='150' y='150' font-size='20' font-family='sans-serif' font-weight='bold'
     fill='white' text-anchor='middle'>{title}</text></svg>""")


def go(page):
    st.session_state.page = page


def logout():
    st.session_state.user = None
    st.session_state.page = "logged_out"


# ---------------- PAGES ----------------
def signup_page():
    st.header("Sign Up")
    with st.form("signup"):
        name = st.text_input("Name").strip()
        email = st.text_input("Email").strip().lower()
        password = st.text_input("Password", type="password")
        ok = st.form_submit_button("Create Account")
    if ok:
        if not name or "@" not in email or len(password) < 6:
            st.error("Enter name, a valid email and a password of 6+ characters.")
        elif run("SELECT 1 FROM users WHERE email=?", (email,)):
            st.error("This email is already registered.")
        else:
            salt = os.urandom(16)
            run("INSERT INTO users VALUES(?,?,?,?)",
                (email, name, salt, hash_password(password, salt)))
            st.success("Account created! Now click 'Go to Login'.")
    st.button("Go to Login", on_click=go, args=("login",))


def login_page():
    st.header("Login")
    with st.form("login"):
        email = st.text_input("Email").strip().lower()
        password = st.text_input("Password", type="password")
        ok = st.form_submit_button("Login")
    if ok:
        row = run("SELECT name, salt, password FROM users WHERE email=?", (email,))
        if row and hash_password(password, row[0][1]) == row[0][2]:
            st.session_state.user = row[0][0]
            go("dashboard")
            st.rerun()
        else:
            st.error("Wrong email or password.")
    st.button("New user? Sign Up", on_click=go, args=("signup",))


def logged_out_page():
    st.header("Logged Out 👋")
    st.success("You have logged out successfully. Thank you!")
    st.button("Login Again", on_click=go, args=("login",))


def dashboard_page():
    st.title("🎓 Attendance Dashboard")
    st.markdown(f"<p style='text-align:center'>Welcome, {html.escape(st.session_state.user)}!</p>",
                unsafe_allow_html=True)

    today = date.today().isoformat()
    total = run("SELECT COUNT(*) FROM students")[0][0]
    present = run("SELECT COUNT(*) FROM attendance WHERE day=? AND status='Present'", (today,))[0][0]
    absent = run("SELECT COUNT(*) FROM attendance WHERE day=? AND status='Absent'", (today,))[0][0]
    for col, label, value in zip(st.columns(3), ["Students", "Present Today", "Absent Today"],
                                 [total, present, absent]):
        col.markdown(f"<h3>{value}</h3><p style='text-align:center'>{label}</p>",
                     unsafe_allow_html=True)

    cards = [("register", "📝", "Student Registration", "#7b2ff7"),
             ("entry", "✅", "Attendance Entry", "#0f9d58"),
             ("percentage", "📊", "Percentage", "#f57c00"),
             ("search", "🔍", "Search Student", "#0288d1")]
    cols = st.columns(2)
    for i, (page, emoji, title, color) in enumerate(cards):
        with cols[i % 2]:
            st.image(picture(emoji, title, color), width="stretch")
            st.button(title, key=page, on_click=go, args=(page,))
    st.button("Logout", on_click=logout)


def register_page():
    st.header("📝 Student Registration")
    with st.form("register", clear_on_submit=False):
        roll = st.text_input("Roll Number").strip().upper()
        name = st.text_input("Student Name").strip()
        department = st.selectbox("Department", DEPARTMENTS)
        year = st.selectbox("Year", ["I", "II", "III", "IV"])
        phone = st.text_input("Phone Number").strip()
        ok = st.form_submit_button("Register Student")
    if ok:
        if not roll or not name:
            st.error("Roll number and name are required.")
        elif not (phone.isdigit() and len(phone) == 10):
            st.error("Phone number must be 10 digits.")
        elif run("SELECT 1 FROM students WHERE roll=?", (roll,)):
            st.error("This roll number is already registered.")
        else:
            run("INSERT INTO students VALUES(?,?,?,?,?)", (roll, name, department, year, phone))
            st.success(f"{name} registered successfully!")


def entry_page():
    st.header("✅ Attendance Entry")
    students = run("SELECT roll, name FROM students ORDER BY roll")
    if not students:
        st.info("No students yet. Register a student first.")
        return
    day = st.date_input("Date", value=date.today(), max_value=date.today()).isoformat()
    saved = dict(run("SELECT roll, status FROM attendance WHERE day=?", (day,)))
    st.write("Tick = Present, No tick = Absent")
    with st.form(f"entry_{day}"):
        marks = {}
        for roll, name in students:
            marks[roll] = st.checkbox(f"{roll} - {name}", value=saved.get(roll) != "Absent",
                                      key=f"{day}_{roll}")
        ok = st.form_submit_button("Save Attendance")
    if ok:
        for roll, is_present in marks.items():
            run("INSERT OR REPLACE INTO attendance VALUES(?,?,?)",
                (roll, day, "Present" if is_present else "Absent"))
        st.success(f"Attendance saved for {day}")


def percentage_page():
    st.header("📊 Attendance Percentage")
    df = report()
    if df.empty:
        st.info("No students yet.")
        return
    st.dataframe(df.drop(columns="Phone"), hide_index=True, width="stretch")
    low = df[df["Percentage"] < 75]
    if not low.empty:
        st.warning("Below 75%: " + ", ".join(low["Name"]))
    marked = df.dropna(subset=["Percentage"])
    if not marked.empty:
        st.bar_chart(marked.set_index("Roll No")["Percentage"])
    st.download_button("Download Report", df.to_csv(index=False), "attendance_report.csv")


def search_page():
    st.header("🔍 Search Student")
    text = st.text_input("Enter roll number or name, then press Enter").strip().lower()
    if not text:
        return
    df = report()
    found = df[df["Roll No"].str.lower().str.contains(text, regex=False) |
               df["Name"].str.lower().str.contains(text, regex=False)]
    if found.empty:
        st.error("No student found.")
    for _, s in found.iterrows():
        percent = "Not marked yet" if pd.isna(s["Percentage"]) else f"{s['Percentage']}%"
        with st.expander(f"{s['Roll No']} - {s['Name']}  ({percent})", expanded=len(found) == 1):
            st.write(f"Department: {s['Department']}  |  Year: {s['Year']}  |  Phone: {s['Phone']}")
            st.write(f"Present {s['Present']} out of {s['Total Days']} days")
            history = run("SELECT day, status FROM attendance WHERE roll=? ORDER BY day DESC",
                          (s["Roll No"],))
            if history:
                st.dataframe(pd.DataFrame(history, columns=["Date", "Status"]),
                             hide_index=True, width="stretch")


# ---------------- MAIN ----------------
st.set_page_config(page_title="Student Attendance", page_icon="🎓")
create_tables()
set_style()
st.session_state.setdefault("user", None)
st.session_state.setdefault("page", "login")

page = st.session_state.page
if st.session_state.user is None:
    {"signup": signup_page, "logged_out": logged_out_page}.get(page, login_page)()
else:
    if page != "dashboard":
        st.button("⬅ Back to Dashboard", on_click=go, args=("dashboard",))
    {"register": register_page, "entry": entry_page, "percentage": percentage_page,
     "search": search_page}.get(page, dashboard_page)()
