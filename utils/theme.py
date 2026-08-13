import streamlit as st
import streamlit.components.v1 as components

PAGES = [
    ("app", "Home", "app.py"),
    ("Dashboard", "Dashboard", "pages/Dashboard.py"),
    ("Analytics", "Analytics", "pages/Analytics.py"),
    ("Contacts", "Contacts", "pages/Contacts.py"),
    ("Create_campaign", "Create Campaign", "pages/Create_campaign.py"),
    ("Campaign_History", "Campaign History", "pages/Campaign_History.py"),
]

DARK_VARS = {
    "--bg": "#0B1120",
    "--surface": "#131B2E",
    "--surface-alt": "#1B2438",
    "--border": "#263048",
    "--text": "#E6EAF2",
    "--text-muted": "#8B96AC",
    "--accent": "#6366F1",
    "--accent-2": "#8B5CF6",
    "--accent-contrast": "#FFFFFF",
    "--success": "#22C55E",
    "--warning": "#F59E0B",
    "--danger": "#EF4444",
    "--shadow": "0 8px 24px rgba(0,0,0,0.35)",
    "--overlay": "rgba(4,7,15,0.6)",
}

LIGHT_VARS = {
    "--bg": "#F5F7FB",
    "--surface": "#FFFFFF",
    "--surface-alt": "#F0F2F8",
    "--border": "#E3E7F0",
    "--text": "#151A2B",
    "--text-muted": "#5B6478",
    "--accent": "#4F46E5",
    "--accent-2": "#7C3AED",
    "--accent-contrast": "#FFFFFF",
    "--success": "#16A34A",
    "--warning": "#D97706",
    "--danger": "#DC2626",
    "--shadow": "0 8px 24px rgba(15,23,42,0.08)",
    "--overlay": "rgba(15,23,42,0.35)",
}


def init_theme():
    if "theme" not in st.session_state:
        st.session_state.theme = st.query_params.get("theme", "dark")


def toggle_theme():
    new_theme = "light" if st.session_state.theme == "dark" else "dark"
    st.session_state.theme = new_theme
    st.query_params["theme"] = new_theme
    components.html(
        f"<script>localStorage.setItem('novamail_theme', '{new_theme}');</script>",
        height=0,
    )
    st.rerun()


def sync_theme_from_storage():
    components.html(
        """
        <script>
        const params = new URLSearchParams(window.parent.location.search);
        const stored = localStorage.getItem('novamail_theme');
        if (stored && params.get('theme') !== stored) {
            params.set('theme', stored);
            window.parent.location.search = params.toString();
        }
        </script>
        """,
        height=0,
    )


def _vars_block(vars_dict):
    return "\n".join(f"{k}: {v};" for k, v in vars_dict.items())


def render_theme_css():
    theme = st.session_state.get("theme", "dark")
    vars_dict = DARK_VARS if theme == "dark" else LIGHT_VARS

    st.markdown(
        f"""
        <style>
        :root {{
            {_vars_block(vars_dict)}
        }}

        #MainMenu, footer, header {{ visibility: hidden; }}
        section[data-testid="stSidebar"] {{ display: none; }}

        .stApp {{
            background-color: var(--bg);
            color: var(--text);
        }}

        .block-container {{
            padding-top: 5.5rem;
            max-width: 1180px;
        }}

        h1, h2, h3, h4, h5, h6, p, span, label, .stMarkdown, .stCaption {{
            color: var(--text);
        }}

        ::selection {{ background: var(--accent); color: var(--accent-contrast); }}

        /* ---------- Top bar ---------- */
        .nm-topbar {{
            position: fixed;
            top: 0; left: 0; right: 0;
            height: 64px;
            display: flex;
            align-items: center;
            justify-content: space-between;
            padding: 0 24px;
            background: var(--surface);
            border-bottom: 1px solid var(--border);
            z-index: 999998;
        }}

        .nm-topbar-left {{
            display: flex;
            align-items: center;
            gap: 16px;
        }}

        .nm-brand {{
            font-size: 1.05rem;
            font-weight: 800;
            letter-spacing: 0.3px;
            color: var(--text);
        }}

        .nm-hamburger-label {{
            display: flex;
            flex-direction: column;
            justify-content: center;
            gap: 4px;
            width: 34px;
            height: 34px;
            border-radius: 8px;
            cursor: pointer;
            transition: background 0.15s ease;
        }}

        .nm-hamburger-label:hover {{
            background: var(--surface-alt);
        }}

        .nm-hamburger-label span {{
            display: block;
            height: 2px;
            width: 20px;
            margin: 0 auto;
            background: var(--text);
            border-radius: 2px;
            transition: transform 0.2s ease, opacity 0.2s ease;
        }}

        #nm-nav-toggle {{ display: none; }}

        #nm-nav-toggle:checked ~ .nm-drawer-backdrop {{
            opacity: 1;
            pointer-events: auto;
        }}

        #nm-nav-toggle:checked ~ .nm-drawer {{
            transform: translateX(0);
        }}

        #nm-nav-toggle:checked ~ .nm-topbar .nm-hamburger-label span:nth-child(1) {{
            transform: translateY(6px) rotate(45deg);
        }}
        #nm-nav-toggle:checked ~ .nm-topbar .nm-hamburger-label span:nth-child(2) {{
            opacity: 0;
        }}
        #nm-nav-toggle:checked ~ .nm-topbar .nm-hamburger-label span:nth-child(3) {{
            transform: translateY(-6px) rotate(-45deg);
        }}

        .nm-drawer-backdrop {{
            position: fixed;
            inset: 0;
            background: var(--overlay);
            opacity: 0;
            pointer-events: none;
            transition: opacity 0.2s ease;
            z-index: 999996;
        }}

        .nm-drawer {{
            position: fixed;
            top: 0; left: 0; bottom: 0;
            width: 270px;
            background: var(--surface);
            border-right: 1px solid var(--border);
            transform: translateX(-100%);
            transition: transform 0.25s ease;
            z-index: 999997;
            padding: 20px 0;
            display: flex;
            flex-direction: column;
        }}

        .nm-drawer-title {{
            font-size: 0.75rem;
            font-weight: 700;
            text-transform: uppercase;
            letter-spacing: 0.6px;
            color: var(--text-muted);
            padding: 0 22px 12px 22px;
        }}

        .nm-drawer a {{
            display: block;
            padding: 12px 22px;
            color: var(--text);
            text-decoration: none;
            font-weight: 600;
            font-size: 0.95rem;
            border-left: 3px solid transparent;
            transition: background 0.15s ease, border-color 0.15s ease;
        }}

        .nm-drawer a:hover {{
            background: var(--surface-alt);
            border-left-color: var(--accent);
        }}

        .nm-drawer a.active {{
            background: var(--surface-alt);
            border-left-color: var(--accent);
            color: var(--accent);
        }}

        /* ---------- Theme toggle ---------- */
        .stButton > button[kind="secondary"].nm-theme-btn,
        div[data-testid="stButton"] button {{
            background: linear-gradient(135deg, var(--accent) 0%, var(--accent-2) 100%);
            color: var(--accent-contrast);
            border: none;
            border-radius: 10px;
            font-weight: 700;
            padding: 0.5rem 1.1rem;
            transition: opacity 0.15s ease, transform 0.1s ease;
        }}

        div[data-testid="stButton"] button:hover {{
            opacity: 0.9;
        }}

        div[data-testid="stButton"] button:active {{
            transform: scale(0.98);
        }}

        /* ---------- Hero ---------- */
        .hero-card {{
            background: linear-gradient(135deg, var(--accent) 0%, var(--accent-2) 100%);
            border-radius: 18px;
            padding: 30px 34px;
            margin-bottom: 22px;
            box-shadow: var(--shadow);
        }}

        .hero-title {{
            font-size: 1.9rem;
            font-weight: 800;
            color: #ffffff;
            margin-bottom: 6px;
            line-height: 1.2;
        }}

        .hero-sub {{
            font-size: 0.95rem;
            color: rgba(255,255,255,0.9);
            max-width: 720px;
            line-height: 1.55;
        }}

        /* ---------- Cards ---------- */
        .metric-card, .card {{
            background: var(--surface);
            border: 1px solid var(--border);
            border-radius: 14px;
            padding: 18px 20px;
            box-shadow: var(--shadow);
        }}

        .metric-card {{ height: 100%; }}

        .metric-title {{
            font-size: 0.75rem;
            font-weight: 700;
            text-transform: uppercase;
            letter-spacing: 0.5px;
            color: var(--text-muted);
            margin-bottom: 8px;
        }}

        .metric-value {{
            font-size: 1.6rem;
            font-weight: 800;
            color: var(--text);
            line-height: 1.2;
        }}

        .metric-growth {{
            font-size: 0.78rem;
            color: var(--success);
            margin-top: 6px;
            font-weight: 600;
        }}

        .card {{ margin-bottom: 16px; }}
        .card h3 {{ margin-top: 0; font-size: 1.05rem; font-weight: 700; }}
        .card hr {{ border-color: var(--border); margin: 10px 0; }}

        /* ---------- Inputs ---------- */
        .stTextInput input,
        .stTextArea textarea,
        .stSelectbox div[data-baseweb="select"] > div,
        .stNumberInput input {{
            background-color: var(--surface-alt) !important;
            color: var(--text) !important;
            border-radius: 10px !important;
            border: 1px solid var(--border) !important;
        }}

        .stSlider [data-baseweb="slider"] {{ color: var(--accent); }}

        /* ---------- DataFrames ---------- */
        [data-testid="stDataFrame"] {{
            border: 1px solid var(--border);
            border-radius: 12px;
            overflow: hidden;
        }}

        #nm-theme-anchor {{
            display: none;
        }}

        div[data-testid="element-container"]:has(#nm-theme-anchor) + div[data-testid="element-container"] {{
            position: fixed;
            top: 12px;
            right: 20px;
            z-index: 999999;
            width: auto;
        }}

        div[data-testid="element-container"]:has(#nm-theme-anchor) + div[data-testid="element-container"] button {{
            white-space: nowrap;
            padding: 0.4rem 1rem;
            font-size: 0.85rem;
        }}

        @media (max-width: 640px) {{
            .block-container {{ padding-left: 1rem; padding-right: 1rem; }}
            .hero-title {{ font-size: 1.5rem; }}
            .nm-drawer {{ width: 82vw; }}
        }}
        </style>
        """,
        unsafe_allow_html=True,
    )


def render_header(active_slug):
    links = "\n".join(
        f'<a href="/{slug if slug != "app" else ""}" target="_self" class="{"active" if slug == active_slug else ""}">{label}</a>'
        for slug, label, _ in PAGES
    )

    st.markdown(
        f"""
        <input type="checkbox" id="nm-nav-toggle">
        <label class="nm-drawer-backdrop" for="nm-nav-toggle"></label>
        <nav class="nm-drawer">
            <div class="nm-drawer-title">Navigate</div>
            {links}
        </nav>
        <div class="nm-topbar">
            <div class="nm-topbar-left">
                <label class="nm-hamburger-label" for="nm-nav-toggle">
                    <span></span><span></span><span></span>
                </label>
                <div class="nm-brand">NovaMail</div>
            </div>
        </div>
        <div id="nm-theme-anchor"></div>
        """,
        unsafe_allow_html=True,
    )

    label = "Light mode" if st.session_state.theme == "dark" else "Dark mode"
    if st.button(label, key=f"theme_toggle_{active_slug}"):
        toggle_theme()


def apply_theme(active_slug):
    init_theme()
    sync_theme_from_storage()
    render_theme_css()
    render_header(active_slug)