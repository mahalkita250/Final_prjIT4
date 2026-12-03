from database import create_user, verify_user
import streamlit as st


def show_login():
  # Preserve your warm cream (#F3E9DC) & espresso (#5E3023) card design
  st.markdown(
      """
        <style>
        div[data-testid="stVerticalBlockBorderWrapper"] {
            background-color: #F3E9DC !important;
            border-radius: 22px !important;
            padding: 32px !important;
            max-width: 480px !important;
            min-height: 460px !important;
            margin: 30px auto !important;
            border: 1px solid rgba(94, 48, 35, 0.25) !important;
            box-shadow: 0 12px 30px rgba(0, 0, 0, 0.35) !important;
        }

        /* Ensure text labels & tabs inside the cream card stay crisp espresso brown */
        div[data-testid="stVerticalBlockBorderWrapper"] label p,
        div[data-testid="stVerticalBlockBorderWrapper"] button[role="tab"] p {
            color: #5E3023 !important;
            font-weight: 600 !important;
        }

        /* Style primary action buttons inside the card to match #5E3023 */
        div[data-testid="stVerticalBlockBorderWrapper"] div.stButton > button {
            background-color: #5E3023 !important;
            color: #F3E9DC !important;
            border: none !important;
            border-radius: 10px !important;
            padding: 10px 16px !important;
            font-weight: 600 !important;
            margin-top: 8px !important;
        }
        div[data-testid="stVerticalBlockBorderWrapper"] div.stButton > button:hover {
            background-color: #7A4131 !important;
            color: #FFFFFF !important;
        }
        </style>
    """,
      unsafe_allow_html=True,
  )

  # Center column holds the rounded square card
  _, center_col, _ = st.columns([1, 2, 1])

  with center_col:
    with st.container(border=True):
      # Title pinned at the very top of the rounded square
      st.markdown(
          "<h2 style='text-align: center; color: #5E3023; margin-top: 0;"
          " margin-bottom: 10px;'>☕ Calm Brew Portal</h2>",
          unsafe_allow_html=True,
      )

      tab1, tab2 = st.tabs(["Log In", "Sign up"])

      # --- TAB 1: ADMIN & STAFF LOG IN ---
      with tab1:
        firstname = st.text_input("First Name", key="login_fname")
        password = st.text_input("Password", type="password", key="login_pass")

        if st.button("Log In", use_container_width=True):
          if not firstname or not password:
            st.warning("Please enter both your first name and password.")
          else:
            user = verify_user(firstname, password)
            if user:
              st.session_state["logged_in"] = True
              st.session_state["user_id"] = user[0]
              st.session_state["username"] = user[1]
              st.session_state["role"] = user[2]
              st.session_state["show_login_form"] = False
              st.session_state["page"] = "DASHBOARD"
              st.rerun()
            else:
              st.error("Invalid first name or password.")

      # --- TAB 2: CREATE STAFF ACCOUNT ---
      with tab2:
        new_fname = st.text_input("First Name", key="signup_fname")
        new_lname = st.text_input("Last Name", key="signup_lname")
        new_pass = st.text_input("Password", type="password", key="signup_pass")
        confirm_pass = st.text_input(
            "Confirm Password", type="password", key="signup_confirm"
        )

        if st.button("Create Staff Account", use_container_width=True):
          if not new_fname or not new_lname or not new_pass:
            st.warning("Please fill in all fields.")
          elif new_pass != confirm_pass:
            st.error("Passwords do not match.")
          elif create_user(new_fname, new_lname, new_pass, role="staff"):
            st.success("Staff account created! Switch to the Log In tab.")
          else:
            st.error("Could not create staff account.")
