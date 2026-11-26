"""Visual theme and reusable UI pieces for the GeoDoc / BioVision AI dashboard.

Usage in app.py (add near the top, after the Streamlit import):
    from theme import inject_theme, hero_card, metric_tile, empty_state
    inject_theme()
"""

import html

import streamlit as st

PALETTE = {
    "bg": "#0f1210",
    "card": "#161b17",
    "line": "rgba(236, 230, 214, 0.08)",
    "text": "#ece6d6",
    "muted": "#8f9a8c",
    "sage": "#9cc49a",
    "amber": "#d9a441",
    "clay": "#d9735b",
    "water": "#8fb8c9",
}

STATUS_STYLE = {
    "Healthy": ("Good", PALETTE["sage"]),
    "Attention Needed": ("Needs attention", PALETTE["amber"]),
    "Critical Condition": ("Critical", PALETTE["clay"]),
}

_CSS = """
<style>
@import url('https://fonts.googleapis.com/css2?family=Fraunces:opsz,wght@9..144,400;9..144,500&family=Inter:wght@400;500;600&display=swap');

.stApp { background: #0f1210; color: #ece6d6; font-family: 'Inter', sans-serif; }
[data-testid="stHeader"] { background: transparent; }
#MainMenu, footer, .stDeployButton { visibility: hidden; }
.block-container { padding-top: 2rem; padding-bottom: 3rem; max-width: 1180px; }

[data-testid="stSidebar"] { background: #0b0e0c; border-right: 1px solid rgba(236,230,214,0.08); }
[data-testid="stSidebar"] .stRadio label { font-size: 15px; padding: 6px 4px; }

h1, h2, h3 { font-family: 'Fraunces', serif; font-weight: 400; letter-spacing: -0.01em; }

.gd-brand { display: flex; align-items: center; gap: 12px; margin-bottom: 4px; }
.gd-logo {
    width: 40px; height: 40px; border-radius: 12px; background: #9cc49a;
    display: grid; place-items: center; color: #0f1210; font-size: 20px;
}
.gd-brand-name { font-family: 'Fraunces', serif; font-size: 22px; color: #ece6d6; }
.gd-tagline { color: #8f9a8c; font-size: 14px; margin: 0 0 28px 52px; }

.gd-card {
    background: #161b17; border: 1px solid rgba(236,230,214,0.08);
    border-radius: 16px; padding: 24px; margin-bottom: 16px;
}
.gd-hero { display: flex; gap: 28px; align-items: center; flex-wrap: wrap; }
.gd-hero-main { flex: 1; min-width: 220px; }
.gd-kicker { color: #8f9a8c; font-size: 13px; margin-bottom: 6px; }
.gd-status { font-family: 'Fraunces', serif; font-size: 44px; line-height: 1.05; }
.gd-summary { color: #cfd5c8; font-size: 15px; margin-top: 10px; }

.gd-ring {
    width: 116px; height: 116px; border-radius: 50%;
    background: conic-gradient(var(--c) calc(var(--p) * 1%), rgba(236,230,214,0.08) 0);
    display: grid; place-items: center;
}
.gd-ring-inner {
    width: 90px; height: 90px; border-radius: 50%; background: #161b17;
    display: grid; place-items: center; font-family: 'Fraunces', serif; font-size: 22px;
}
.gd-ring-label { color: #8f9a8c; font-size: 13px; text-align: center; margin-top: 8px; }

.gd-pill {
    display: inline-block; padding: 4px 12px; border-radius: 999px; font-size: 13px;
    color: #cfd5c8; border: 1px solid rgba(236,230,214,0.12); margin: 0 8px 8px 0;
}

.gd-tile { background: #161b17; border: 1px solid rgba(236,230,214,0.08); border-radius: 14px; padding: 16px 18px; }
.gd-tile-label { color: #8f9a8c; font-size: 13px; }
.gd-tile-value {
    font-family: 'Fraunces', serif; font-size: 30px; color: #ece6d6;
    font-variant-numeric: tabular-nums; line-height: 1.2;
}
.gd-tile-value small { font-size: 14px; color: #8f9a8c; font-family: 'Inter', sans-serif; }

.gd-empty { text-align: left; padding: 22px 24px; }
.gd-empty h3 { margin: 0 0 6px 0; font-size: 22px; }
.gd-empty p { color: #8f9a8c; margin: 0; font-size: 15px; }

.stButton > button {
    background: #9cc49a; color: #0f1210; border: none; border-radius: 10px;
    font-weight: 500; padding: 10px 18px; box-shadow: none;
}
.stButton > button:hover { background: #b3d6b0; color: #0f1210; border: none; }
.stButton > button:disabled { background: #2a3328; color: #6b7666; }

[data-testid="stCaptionContainer"] { color: #8f9a8c; }
</style>
"""


def inject_theme():
    """Call once near the top of app.py, before any other st.* output."""
    st.markdown(_CSS, unsafe_allow_html=True)


def brand_header(name="GeoDoc", tagline="Plant health and soil monitoring"):
    st.markdown(
        f'<div class="gd-brand"><div class="gd-logo">&#127807;</div>'
        f'<div class="gd-brand-name">{html.escape(name)}</div></div>'
        f'<div class="gd-tagline">{html.escape(tagline)}</div>',
        unsafe_allow_html=True,
    )


def hero_card(health_status, vitality=None, moisture_pct=None, summary=None):
    """Big status card. health_status is one of the diagnosis statuses or None."""
    word, color = STATUS_STYLE.get(health_status, ("No scan yet", "#8f9a8c"))
    vitality_text = f"{vitality}%" if vitality is not None else "--"
    moisture_text = f"{moisture_pct}%" if moisture_pct is not None else "--"
    vitality_pct = vitality or 0
    moisture_pct_val = moisture_pct or 0
    summary = summary or (
        "Run a scan to see plant health." if vitality is None
        else "Latest scan result."
    )
    st.markdown(
        f'<div class="gd-card gd-hero">'
        f'<div class="gd-hero-main">'
        f'<div class="gd-kicker">Crop health status</div>'
        f'<div class="gd-status" style="color:{color}">{html.escape(word)}</div>'
        f'<div class="gd-summary">{html.escape(summary)}</div>'
        f'</div>'
        f'<div><div class="gd-ring" style="--p:{vitality_pct};--c:{color}">'
        f'<div class="gd-ring-inner">{vitality_text}</div></div>'
        f'<div class="gd-ring-label">Visual vitality</div></div>'
        f'<div><div class="gd-ring" style="--p:{moisture_pct_val};--c:{PALETTE["water"]}">'
        f'<div class="gd-ring-inner">{moisture_text}</div></div>'
        f'<div class="gd-ring-label">Soil moisture</div></div>'
        f'</div>',
        unsafe_allow_html=True,
    )


def metric_tile(label, value, unit=""):
    unit_html = f" <small>{html.escape(unit)}</small>" if unit else ""
    st.markdown(
        f'<div class="gd-tile"><div class="gd-tile-label">{html.escape(label)}</div>'
        f'<div class="gd-tile-value">{html.escape(str(value))}{unit_html}</div></div>',
        unsafe_allow_html=True,
    )


def empty_state(title, text):
    st.markdown(
        f'<div class="gd-card gd-empty"><h3>{html.escape(title)}</h3>'
        f'<p>{html.escape(text)}</p></div>',
        unsafe_allow_html=True,
    )
