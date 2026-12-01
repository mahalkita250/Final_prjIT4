from database import create_user, verify_user
import streamlit as st


def show_login():
  if st.button("← Back"):
    st.session_state["show_login_form"] = False
    st.rerun()

  st.title("☕ Coffee Shop Portal")

  tab1, tab2 = st.tabs(["Log In", "Sign Up"])

  with tab1:
    firstname = st.text_input("First Name", key="login_fname")
    password = st.text_input("Password", type="password", key="login_pass")

    if st.button("Log In"):
      user = verify_user(firstname, password)
      if user:
        st.session_state["logged_in"] = True
        st.session_state["username"] = user[1]
        st.session_state["role"] = user[2]
        st.session_state["show_login_form"] = False
        st.rerun()
      else:
        st.error("Invalid first name or password.")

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
