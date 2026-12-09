"""Sàbhail an Nollaig! – advent calendar door checker and leaderboard.

Three views, chosen with ?view= in the address:
  (none)        team device: pick a team, open doors, enter the final word
  ?view=board   projector leaderboard (refreshes by itself)
  ?view=tidsear teacher page: answers, reset (needs the PIN)

All teams share one in-memory game, so it resets if the app restarts.
"""
import html
import threading
import time
import unicodedata

import streamlit as st

# ---------------------------------------------------------------- game data
DOORS = {19: "B", 22: "A", 10: "H", 5: "C", 21: "O", 15: "R"}  # door -> letter
STATION = {19: 1, 22: 2, 10: 3, 5: 4, 21: 5, 15: 6}
ORDER = [8, 21, 3, 15, 12, 24, 5, 17, 10, 1, 19, 14, 22, 6, 13, 9, 2, 20, 11, 4, 18, 23, 7, 16]
WORDS = {"CRAOBH", "CRAOIBH", "FONCHRAOIBH", "ACHRAOBH", "CRAOBHNANOLLAIGE"}
P_LETTER, P_COAL, P_FIRST = 10, 2, 10
FREEZE_SECONDS = 20
MAX_TEAMS = 8
DEFAULT_PIN = "2512"

view = st.query_params.get("view", "")
st.set_page_config(page_title="Sàbhail an Nollaig!", page_icon="🎄",
                   layout="wide" if view == "board" else "centered")


@st.cache_resource
def game():
    return {"lock": threading.Lock(), "teams": {}, "first": None}


G = game()


def points(t):
    return P_LETTER * len(t["found"]) - P_COAL * t["coal"] + (P_FIRST if G["first"] == t["name"] else 0)


def clean_name(raw):
    return " ".join(raw.split())[:24]


def norm_word(raw):
    s = unicodedata.normalize("NFD", raw)
    return "".join(c for c in s if c.isascii() and c.isalpha()).upper()


def open_door(name, n):
    """Returns ('letter', L), ('again', L) or ('coal', None)."""
    with G["lock"]:
        t = G["teams"][name]
        if n in DOORS:
            if n in t["found"]:
                return "again", DOORS[n]
            t["found"][n] = DOORS[n]
            return "letter", DOORS[n]
        t["coal"] += 1
        t["freeze_until"] = time.time() + FREEZE_SECONDS
        return "coal", None


def try_word(name, raw):
    with G["lock"]:
        t = G["teams"][name]
        if len(t["found"]) < len(DOORS) or norm_word(raw) not in WORDS:
            return False
        if not t["done"]:
            t["done"] = True
            t["done_at"] = time.time()
            if G["first"] is None:
                G["first"] = name
        return True


# ---------------------------------------------------------------- styling
if view == "board":
    st.markdown('<style>[data-testid="stMainBlockContainer"],.block-container{max-width:1400px!important;padding-left:2.5rem!important;padding-right:2.5rem!important}</style>',
                unsafe_allow_html=True)
st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=Lexend:wght@400;600;800&family=Caveat:wght@700&display=swap');
html, body, .stApp, .stApp p, .stApp label, .stApp button, .stApp input {font-family:'Lexend',sans-serif}
.stApp{background-color:#0b2a1c;background-image:radial-gradient(circle,#ffffff 1.5px,transparent 2px),radial-gradient(circle,#ffffffaa 1px,transparent 1.5px);background-size:90px 90px,55px 55px;background-position:0 0,30px 40px}
header[data-testid="stHeader"]{background:transparent}
[data-testid="stMarkdownContainer"],[data-testid="stMarkdownContainer"] *{font-family:'Lexend',sans-serif}
[data-testid="stMarkdownContainer"] .kicker{font-family:'Caveat',cursive}
[data-testid="stMainBlockContainer"],.block-container{padding-top:2.2rem!important;padding-bottom:2rem!important}
[data-testid="stHorizontalBlock"]{flex-wrap:nowrap!important;gap:8px!important}
[data-testid="stColumn"],[data-testid="column"]{min-width:0!important;flex:1 1 0!important}
.stButton button{min-height:58px;font-size:22px;font-weight:800;border-radius:12px;width:100%}
.kicker{font-family:'Caveat',cursive;font-size:30px;color:#fcd34d;line-height:1}
.stApp p.big{font-size:40px;font-weight:800;line-height:1.1;margin:0;color:#f8fafc}
.bb{width:42px;height:42px;border-radius:50%;border:3px solid #ffffff66;display:inline-flex;align-items:center;justify-content:center;font-weight:800;font-size:19px;color:#14532d;flex:none}
.bb.on{background:#fcd34d;border-color:#fde68a}
.coal{width:26px;height:22px;border-radius:46% 54% 50% 50%/55% 45% 55% 45%;background:#111827;border:2px solid #9ca3af;display:inline-block;vertical-align:middle}
.panel{background:#ffffff12;border:2px solid #ffffff33;border-radius:14px;padding:12px 14px;color:#f8fafc}
.freeze{background:#030712;border:3px solid #9ca3af;border-radius:16px;padding:18px;text-align:center;color:#f8fafc}
.freeze .n{font-size:84px;font-weight:800;color:#fcd34d;line-height:1}
.lb{list-style:none;margin:0;padding:0;display:flex;flex-direction:column;gap:12px}
.lb li{display:grid;grid-template-columns:60px minmax(0,1fr) 310px 110px 200px;align-items:center;gap:18px;background:#ffffff12;border:3px solid #ffffff33;border-radius:18px;padding:0 26px;min-height:92px;color:#f8fafc}
.lb li.lead{background:#fcd34d22;border-color:#fcd34d}
.lb .rk{font-size:44px;font-weight:800}
.lb .nm{font-size:32px;font-weight:700;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
.lb .pt{text-align:right;font-size:52px;font-weight:800;color:#fcd34d}
.lb .pt small{font-size:16px;color:#f8fafc;margin-left:6px;font-weight:400}
.badge{background:#b91c1c;color:#fff;border-radius:999px;padding:4px 14px;font-size:16px;font-weight:700;margin-left:12px;white-space:nowrap}
.banner{background:#fcd34d;color:#14532d;border-radius:14px;padding:8px 22px;font-size:26px;font-weight:800;text-align:center;margin-bottom:12px}
.keyline{display:flex;justify-content:center;gap:34px;font-size:18px;font-weight:600;color:#d1fae5;margin-top:16px;flex-wrap:wrap}
.keyline b{color:#fcd34d}
</style>
""", unsafe_allow_html=True)


def baubles(t, letters):
    vals = list(t["found"].values())
    out = ""
    for i in range(len(DOORS)):
        on = i < len(vals)
        out += f'<span class="bb{" on" if on else ""}">{vals[i] if on and letters else ""}</span>'
    return f'<div style="display:flex;gap:9px;flex-wrap:wrap" role="img" aria-label="{len(vals)} de 6 litrichean">{out}</div>'


# ---------------------------------------------------------------- leaderboard
@st.fragment(run_every=3)
def board():
    with G["lock"]:
        teams = [dict(t, found=dict(t["found"])) for t in G["teams"].values()]
        first = G["first"]
    teams.sort(key=lambda t: (-points(t), not t["done"], t["name"].lower()))
    st.markdown('<div class="kicker">Sàbhail an Nollaig!</div><p class="big" style="margin-bottom:14px">Clàr nam Puingean</p>',
                unsafe_allow_html=True)
    if first:
        st.markdown(f'<div class="banner">Shàbhail {html.escape(first)} an Nollaig! Nollaig Chridheil!</div>', unsafe_allow_html=True)
    if not teams:
        st.markdown('<div class="panel" style="font-size:24px">A’ feitheamh ri sgiobaidhean…</div>', unsafe_allow_html=True)
        return
    rows = ""
    for i, t in enumerate(teams):
        badge = '<span class="badge">Deiseil! +10</span>' if first == t["name"] else ('<span class="badge">Deiseil!</span>' if t["done"] else "")
        rows += (f'<li class="{"lead" if i == 0 and points(t) > 0 else ""}"><span class="rk">{i + 1}</span>'
                 f'<div style="display:flex;align-items:center;min-width:0"><span class="nm">{html.escape(t["name"])}</span>{badge}</div>'
                 f'{baubles(t, letters=False)}'
                 f'<div style="font-size:24px;font-weight:700"><span class="coal"></span> × {t["coal"]}</div>'
                 f'<div class="pt">{points(t)}<small>puingean</small></div></li>')
    st.markdown(f'<ol class="lb">{rows}</ol>'
                f'<div class="keyline"><span>Litir cheart = <b>+{P_LETTER}</b></span><span>Gual = <b>−{P_COAL}</b></span>'
                f'<span>A’ chiad sgioba a dh’fhosglas a’ ghlas = <b>+{P_FIRST}</b></span></div>', unsafe_allow_html=True)


# ---------------------------------------------------------------- teacher
def teacher():
    st.markdown('<p class="big">Tidsear</p>', unsafe_allow_html=True)
    pin = st.secrets["pin"] if _has_secrets() else DEFAULT_PIN
    if st.text_input("PIN", type="password") != str(pin):
        st.info("Enter the teacher PIN to see answers and reset the game.")
        return
    st.write("Team devices: open the app address. Projector: add `?view=board` to the address.")
    st.write("Answers: " + " · ".join(f"Station {STATION[d]} → door {d} → {L}" for d, L in sorted(DOORS.items(), key=lambda x: STATION[x[0]])) + " · word CRAOBH")
    with G["lock"]:
        teams = [dict(t, found=dict(t["found"])) for t in G["teams"].values()]
    for t in teams:
        st.write(f"**{t['name']}** · {points(t)} points · stations solved: "
                 f"{sorted(STATION[d] for d in t['found']) or 'none'} · coal {t['coal']} · {'finished' if t['done'] else 'playing'}")
    c1, c2 = st.columns(2)
    if c1.button("Reset scores (keep teams)"):
        with G["lock"]:
            for t in G["teams"].values():
                t.update(found={}, coal=0, freeze_until=0.0, done=False, done_at=None)
            G["first"] = None
        st.rerun()
    if c2.button("New game (remove all teams)"):
        with G["lock"]:
            G["teams"].clear()
            G["first"] = None
        st.rerun()


def _has_secrets():
    try:
        return "pin" in st.secrets
    except Exception:
        return False


# ---------------------------------------------------------------- team device
@st.fragment(run_every=1)
def countdown(name):
    left = int(G["teams"][name]["freeze_until"] - time.time() + 0.999)
    if left <= 0:
        st.rerun()
    st.markdown(f'<div class="freeze"><div style="font-size:40px;font-weight:800">Gual!</div>'
                f'<div>Doras ceàrr. Fuirich…</div><div class="n">{left}</div>'
                f'<div>Thoir sùil air an obair agad a-rithist.</div></div>', unsafe_allow_html=True)


def join():
    st.markdown('<div class="kicker">Sàbhail an Nollaig!</div><p class="big">Mìosachan Aidbheint</p>', unsafe_allow_html=True)
    with G["lock"]:
        existing = list(G["teams"])
    with st.form("join"):
        raw = st.text_input("Ainm na sgioba", max_chars=24)
        pick = st.selectbox("No tagh an sgioba agad", [""] + existing) if existing else ""
        go = st.form_submit_button("Tòisich")
    if go:
        name = pick or clean_name(raw)
        if not name:
            st.warning("Sgrìobh ainm na sgioba.")
            return
        with G["lock"]:
            match = next((k for k in G["teams"] if k.lower() == name.lower()), None)
            if match is None and len(G["teams"]) >= MAX_TEAMS:
                st.warning("Tha cus sgiobaidhean ann. Iarr air an tidsear.")
                return
            if match is None:
                G["teams"][name] = {"name": name, "found": {}, "coal": 0, "freeze_until": 0.0, "done": False, "done_at": None}
                match = name
        st.session_state["team"] = match
        st.query_params["team"] = match
        st.rerun()


def team_view():
    name = st.session_state.get("team") or st.query_params.get("team", "")
    with G["lock"]:
        known = name in G["teams"]
    if not known:
        st.session_state.pop("team", None)
        join()
        return
    st.session_state["team"] = name
    t = G["teams"][name]
    frozen = t["freeze_until"] > time.time()

    st.markdown(f'<div style="display:flex;justify-content:space-between;align-items:flex-end;color:#f8fafc">'
                f'<div><div style="font-size:13px;font-weight:600;color:#d1fae5">AN SGIOBA AGAD</div><p class="big" style="font-size:30px!important">{html.escape(name)}</p></div>'
                f'<div style="text-align:right"><span style="font-size:40px;font-weight:800;color:#fcd34d;line-height:1">{points(t)}</span><div style="font-size:13px">puingean</div></div></div>'
                f'<div class="panel" style="margin:10px 0"><div style="display:flex;justify-content:space-between;align-items:center;margin-bottom:8px">'
                f'<span style="font-weight:600">Na litrichean agad</span><span style="font-size:20px;font-weight:700"><span class="coal"></span> × {t["coal"]}</span></div>'
                f'{baubles(t, letters=True)}</div>', unsafe_allow_html=True)

    if t["done"]:
        st.markdown('<div class="banner">Nollaig Chridheil! Shàbhail thu an Nollaig!<br>Lorg an iuchair fon CHRAOIBH!</div>', unsafe_allow_html=True)
        if st.session_state.pop("celebrate", False):
            st.snow()
        return

    msg = st.session_state.pop("msg", None)
    if frozen:
        countdown(name)
    elif msg:
        (st.success if msg[0] == "ok" else st.info)(msg[1])
    else:
        st.markdown('<div style="color:#f8fafc;font-weight:600;margin-bottom:6px">Tagh doras. Doras ceart = litir. Doras ceàrr = gual!</div>', unsafe_allow_html=True)

    for r in range(0, len(ORDER), 4):
        cols = st.columns(4)
        for c, n in zip(cols, ORDER[r:r + 4]):
            got = n in t["found"]
            if c.button(f"{n} · {t['found'][n]}" if got else str(n), key=f"d{n}", disabled=frozen,
                        type="primary" if got else "secondary", use_container_width=True):
                kind, letter = open_door(name, n)
                if kind == "letter":
                    st.session_state["msg"] = ("ok", f"Doras {n}: litir {letter}! Sgrìobh i air duilleag na sgioba.")
                elif kind == "again":
                    st.session_state["msg"] = ("info", f"Tha doras {n} agad mu thràth: litir {letter}.")
                st.rerun()

    ready = len(t["found"]) == len(DOORS)
    with st.form("word"):
        raw = st.text_input("Càit a bheil an iuchair?" if ready else "Lorg na sia litrichean an toiseach.", max_chars=20, disabled=not ready)
        if st.form_submit_button("Fosgail", disabled=not ready or frozen):
            if try_word(name, raw):
                st.session_state["celebrate"] = True
                st.rerun()
            else:
                st.session_state["msg"] = ("info", "Chan e sin e. Cuir na sia litrichean ann an òrdugh eile.")
                st.rerun()


if view == "board":
    board()
elif view == "tidsear":
    teacher()
else:
    team_view()
