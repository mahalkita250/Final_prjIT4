from database import create_user, verify_user
import streamlit as st


def show_login():
  # --- BACK BUTTON ---
  if st.button("← Back to Home"):
    st.session_state["show_login_form"] = False
    st.rerun()

  st.title("☕ Coffee Shop Portal")

  tab1, tab2 = st.tabs(["Log In", "Sign Up"])

  # --- TAB 1: LOG IN ---
  with tab1:
    firstname = st.text_input("First Name", key="login_fname")
    password = st.text_input("Password", type="password", key="login_pass")

    if st.button("Log In"):
      user = verify_user(firstname, password)
      if user:
        st.session_state["logged_in"] = True
        st.session_state["username"] = user[1]  # firstname
        st.session_state["role"] = user[2]  # 'admin' or 'staff'
        st.session_state["show_login_form"] = False  # closes login screen
        st.rerun()
      else:
        st.error("Invalid first name or password.")

  # --- TAB 2: SIGN UP ---
  with tab2:
    new_fname = st.text_input("First Name", key="signup_fname")
    new_lname = st.text_input("Last Name", key="signup_lname")
    new_pass = st.text_input("Password", type="password", key="signup_pass")
    role = st.selectbox("Role", ["staff", "admin"], key="signup_role")

    if st.button("Create Account"):
      if not new_fname or not new_lname or not new_pass:
        st.warning("Please fill in all fields.")
      elif create_user(new_fname, new_lname, new_pass, role):
        st.success("Account created! Switch to the Log In tab.")
      else:
        st.error("Could not create account.")
from database import init_db
from login import show_login
import streamlit as st

st.set_page_config(page_title="Coffee Shop", layout="wide")
init_db()

if "logged_in" not in st.session_state:
  st.session_state["logged_in"] = False
if "show_login_form" not in st.session_state:
  st.session_state["show_login_form"] = False

col1, col2, col3 = st.columns([4, 3, 1])
with col1:
  st.image("static/loggo.jpg", width=80)
with col3:
  if not st.session_state["logged_in"]:
    if st.button("Member Log In"):
      st.session_state["show_login_form"] = not st.session_state[
          "show_login_form"
      ]
  else:
    st.write(f"Hi, **{st.session_state['username']}**")
    if st.button("Log Out"):
      st.session_state["logged_in"] = False
      st.session_state["show_login_form"] = False
      st.rerun()

st.divider()

if st.session_state["show_login_form"] and not st.session_state["logged_in"]:
  show_login()
  st.stop()

st.title("☕ Welcome to Our Coffee Shop")
st.write("Browse our menu and store info below. Anyone can view this page.")

st.subheader("Our Menu")
st.write("- Iced Caramel Macchiato — ₱150")
st.write("- Matcha Latte — ₱160")

if st.session_state["logged_in"]:
  st.divider()
  st.subheader("🔒 Member / Admin Dashboard (Edit Mode)")
  st.success(
      f"Logged in as {st.session_state['role'].upper()} — You can edit"
      " content."
  )

  if st.session_state.get("role") == "admin":
    new_item = st.text_input("Add New Drink to Menu")
    if st.button("Save Changes"):
      st.success(f"Added '{new_item}'!")
  else:
    st.info("Staff view: You can view orders, but only Admins can edit the menu.")
