import streamlit as st
from database import create_user, verify_user, get_login_status

THEME = {
    "page_bg": "#ffe4c4",
    "card_bg_url": "https://i.pinimg.com/1200x/2c/74/bd/2c74bde9bbea6d84d5ee1aab1cf1d066.jpg",
    "card_overlay": "rgba(25, 14, 8, 0.48)",
    "pattern_size": "380px auto",
    "inner_bg": "#FFFDF9",
    "input_bg": "#F5EBE0",
    "btn_bg": "#8B4513",
    "btn_hover": "#6E360E",
}


def show_login():
    card_bg_css = (
        f'linear-gradient({THEME["card_overlay"]}, {THEME["card_overlay"]}), '
        f'url("{THEME["card_bg_url"]}")'
    )

    st.markdown(f"""
    <style>
    /* Full-screen #ffe4c4 background */
    .stApp, [data-testid="stAppViewContainer"] {{
      background: {THEME["page_bg"]} !important;
      background-color: {THEME["page_bg"]} !important;
    }}

    /* Outer Split Card with Coffee Doodle Pattern Background */
    .st-key-outer_card {{
      background: {card_bg_css} !important;
      background-size: {THEME["pattern_size"]} !important;
      background-repeat: repeat !important;
      background-position: center !important;
      border: none !important;
      border-radius: 24px !important;
      box-shadow: 0 22px 50px rgba(44, 30, 22, 0.35) !important;
      padding: 36px 40px !important;
      max-width: 900px;
      margin: 1.5rem auto;
    }}

    /* Left Welcome Panel */
    .split-left {{
      color: #fff;
      padding: 16px;
      min-height: 330px;
      display: flex;
      flex-direction: column;
      justify-content: center;
    }}
    .split-left h1 {{
      color: #fff !important;
      font-size: 36px;
      font-weight: 800;
      line-height: 1.15;
      margin: 14px 0 8px 0;
      text-shadow: 0 2px 10px rgba(0, 0, 0, 0.7);
    }}
    .split-left p {{
      color: #FFE4C4 !important;
      font-size: 14px;
      text-shadow: 0 1px 6px rgba(0, 0, 0, 0.7);
    }}
    .split-badge {{
      background: rgba(139, 69, 19, 0.9);
      color: #FFE4C4;
      padding: 6px 14px;
      border-radius: 20px;
      width: fit-content;
      font-size: 11px;
      font-weight: 700;
      letter-spacing: 1.2px;
    }}

    /* Right Floating Ivory Card */
    .st-key-inner_card {{
      background: {THEME["inner_bg"]} !important;
      border: 1px solid #E6CCB2 !important;
      border-radius: 18px !important;
      box-shadow: 0 12px 30px rgba(0, 0, 0, 0.35) !important;
      padding: 26px !important;
    }}
    .card-title {{
      text-align: center;
      font-weight: 800;
      font-size: 20px;
      color: #2C1E16 !important;
      margin-bottom: 10px;
      letter-spacing: 0.8px;
    }}

    /* Fix Input Boxes, Labels & Tabs inside the White Card */
    .st-key-inner_card label p,
    .st-key-inner_card [role="tab"] p {{
      color: #4A3222 !important;
      font-weight: 600 !important;
    }}
    .st-key-inner_card [data-testid="stTextInputRootElement"],
    .st-key-inner_card [data-baseweb="input"],
    .st-key-inner_card [data-baseweb="base-input"] {{
      background-color: {THEME["input_bg"]} !important;
      border-radius: 999px !important;
      border: 1px solid #D4A373 !important;
      padding-left: 10px !important;
    }}
    .st-key-inner_card input {{
      color: #2C1E16 !important;
      -webkit-text-fill-color: #2C1E16 !important;
      background-color: transparent !important;
    }}
    .st-key-inner_card input::placeholder {{
      color: #8C735B !important;
      -webkit-text-fill-color: #8C735B !important;
    }}

    /* Pill-Shaped Submit Button */
    .st-key-inner_card button[kind="primary"] {{
      background: {THEME["btn_bg"]} !important;
      color: white !important;
      border-radius: 30px !important;
      border: 0 !important;
      font-weight: 700 !important;
      padding: 10px 18px !important;
      margin-top: 8px !important;
    }}
    .st-key-inner_card button[kind="primary"]:hover {{
      background: {THEME["btn_hover"]} !important;
    }}
    .st-key-inner_card button[kind="primary"] p {{
      color: white !important;
    }}
    </style>
    """, unsafe_allow_html=True)

    with st.container(border=True, key="outer_card"):
        left, right = st.columns([1.1, 1], vertical_alignment="center")

        with left:
            st.markdown("""
            <div class="split-left">
              <div class="split-badge">☕ SPECIALTY COFFEE & POS</div>
              <h1>WELCOME<br><span style="font-size:24px; font-weight:600;">to</span><br>CALM BREW</h1>
              <p>Crafted for coffee lovers and creative minds. Sign in to manage orders and menu items.</p>
            </div>""", unsafe_allow_html=True)

        with right:
            with st.container(border=True, key="inner_card"):
                st.markdown('<div class="card-title">CALM BREW</div>', unsafe_allow_html=True)
                login_tab, signup_tab = st.tabs(["Log In", "Sign Up"])

                with login_tab:
                    fname = st.text_input("First Name", key="login_fname", placeholder="Enter your first name")
                    pwd = st.text_input("Password", type="password", key="login_pass", placeholder="Enter your password")
                    if st.button("Log In", type="primary", use_container_width=True):
                        if not fname.strip() or not pwd:
                            st.warning("Please enter your first name and password.")
                        else:
                            user = verify_user(fname, pwd)
                            if user:
                                st.session_state.update(
                                    logged_in=True,
                                    user_id=user[0],
                                    username=user[1],
                                    role=user[2],
                                    page="DASHBOARD",
                                    cart={},
                                )
                                st.rerun()
                            elif get_login_status(fname) == "pending":
                                st.warning("Your account is waiting for admin approval. Please try again later.")
                            else:
                                st.error("We couldn't log you in. Check your name and password.")

                with signup_tab:
                    c1, c2 = st.columns(2)
                    first = c1.text_input("First Name", key="signup_fname", placeholder="First name")
                    last = c2.text_input("Last Name", key="signup_lname", placeholder="Last name")
                    new_pass = st.text_input(
                        "Password",
                        type="password",
                        key="signup_pass",
                        placeholder="At least 8 characters",
                        help="Use at least 8 characters.",
                    )
                    confirm = st.text_input("Confirm Password", type="password", key="signup_confirm", placeholder="Repeat password")
                    if st.button("Create Staff Account", type="primary", use_container_width=True):
                        if not first.strip() or not last.strip() or not new_pass:
                            st.warning("Please complete all fields.")
                        elif len(new_pass) < 8:
                            st.warning("Password must contain at least 8 characters.")
                        elif new_pass != confirm:
                            st.error("Passwords do not match.")
                        elif create_user(first, last, new_pass):
                            st.success("Account created. An administrator must approve it before you can log in.")
                        else:
                            st.error("Could not create account. Please check the details and try again.")
