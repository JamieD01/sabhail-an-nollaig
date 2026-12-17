"""Am Post Nollaig – S2 escape room door checker and leaderboard
(a copy of the S1 "Sàbhail an Nollaig!" app with new doors, word and wording).

Three views, chosen with ?view= in the address:
  (none)        team device: pick a team, open doors, enter the final word
  ?view=board   projector leaderboard (refreshes by itself)
  ?view=tidsear teacher page: answers, reset (needs the PIN)

All teams share one in-memory game, so it resets if the app restarts.
"""
import html
import random
import threading
import time
import unicodedata

import streamlit as st

# ---------------------------------------------------------------- game data
DOORS = {12: "S", 10: "T", 7: "A", 4: "M", 11: "P", 13: "A"}  # door -> letter
STATION = {12: 1, 10: 2, 7: 3, 4: 4, 11: 5, 13: 6}
ORDER = [8, 21, 3, 15, 12, 24, 5, 17, 10, 1, 19, 14, 22, 6, 13, 9, 2, 20, 11, 4, 18, 23, 7, 16]
WORDS = {"STAMPA", "STAMPAICHEAN", "STAMPAN"}
P_BONUS = 5  # teacher button: a finished Dùbhlan
P_LETTER, P_COAL, P_FIRST = 10, 2, 10
FREEZE_SECONDS = 20
MAX_TEAMS = 8
DEFAULT_PIN = "2512"

view = st.query_params.get("view", "")
st.set_page_config(page_title="Am Post Nollaig", page_icon="✉️",
                   layout="wide" if view == "board" else "centered")


@st.cache_resource
def game():
    return {"lock": threading.Lock(), "teams": {}, "first": None}


G = game()


def points(t):
    return (P_LETTER * len(t["found"]) - P_COAL * t["coal"] + P_BONUS * t.get("bonus", 0)
            + (P_FIRST if G["first"] == t["name"] else 0))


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
        t["last_coal"] = n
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
st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=Lexend:wght@400;600;800&family=Caveat:wght@700&display=swap');
html, body, .stApp, .stApp p, .stApp label, .stApp button, .stApp input {font-family:'Lexend',sans-serif}
.stApp{background-color:#1e3a5f;background-image:radial-gradient(circle,#ffffff 3px,transparent 4px),radial-gradient(circle,#ffffffcc 2px,transparent 3px),radial-gradient(circle,#ffffff88 1.2px,transparent 2px);
background-size:260px 260px,150px 150px,80px 80px;animation:snow 14s linear infinite}
@keyframes snow{from{background-position:0 0,40px 30px,20px 50px}to{background-position:130px 260px,-35px 330px,20px 290px}}
.lights{display:flex;justify-content:space-between;border-top:2px solid #ffffff66;margin:0 0 12px;padding:0 8px}
.lights i{width:12px;height:17px;border-radius:50% 50% 50% 50%/38% 38% 62% 62%;background:var(--b);margin-top:3px;box-shadow:0 0 12px var(--b);animation:twinkle 1.8s ease-in-out infinite}
@keyframes twinkle{50%{opacity:.35;box-shadow:none}}
.st-key-doors{display:grid!important;grid-template-columns:repeat(4,minmax(0,1fr));gap:10px!important}
@media (min-width:640px){.st-key-doors{grid-template-columns:repeat(6,minmax(0,1fr))}}
.st-key-doors>div{width:auto!important;min-width:0}
.st-key-doors button{aspect-ratio:1/.92;min-height:0;border-radius:14px;border:3px solid #ffffff66!important;background:var(--c)!important;color:#fff!important;position:relative;
box-shadow:inset 0 0 0 5px #0000001f,0 5px 0 #00000066;transition:transform .15s}
.st-key-doors button p{font-size:clamp(24px,6.4vw,40px)!important;font-weight:800!important;line-height:1}
.st-key-doors button:hover:not(:disabled){transform:scale(1.06);border-color:#fcd34d!important}
.st-key-doors button:focus-visible{outline:4px solid #fcd34d;outline-offset:2px}
.st-key-doors button::after{content:"";position:absolute;right:6px;top:50%;width:7px;height:7px;border-radius:50%;background:#fcd34d;margin-top:-3px;box-shadow:0 1px 0 #00000066}
.st-key-doors button:disabled{opacity:.5}
.elf{flex:none;overflow:visible}
.elf .elfbody{transform-origin:75px 150px;animation:elfsway 2.4s ease-in-out infinite}
.elf .elfkey{transform-origin:126px 112px;animation:keyswing 1.2s ease-in-out infinite}
.elfbox.lost .elfbody{animation:elfshake .5s ease-in-out infinite}
@keyframes elfsway{0%,100%{transform:rotate(-5deg)}50%{transform:rotate(5deg)}}
@keyframes keyswing{0%,100%{transform:rotate(-22deg)}50%{transform:rotate(22deg)}}
@keyframes elfshake{0%,100%{transform:translateX(-3px)}50%{transform:translateX(3px)}}
.elf.laugh .elfbody{animation:elflaugh .38s ease-in-out infinite}
@keyframes elflaugh{0%,100%{transform:translateY(0) rotate(-3deg)}50%{transform:translateY(-9px) rotate(3deg)}}
.gual{background:#030712;border:3px solid #9ca3af;border-bottom:0;border-radius:16px 16px 0 0;padding:14px 14px 0;color:#f8fafc;position:relative;overflow:hidden;
display:flex;align-items:center;justify-content:center;gap:10px;animation:gualin .5s cubic-bezier(.2,1.4,.4,1)}
@keyframes gualin{from{transform:translateY(-30px) scale(.8);opacity:0}}
.gual .gt{font-size:44px;font-weight:800;line-height:1;animation:gualshake .45s ease-in-out 3}
@keyframes gualshake{0%,100%{transform:rotate(0)}25%{transform:rotate(-7deg)}75%{transform:rotate(7deg)}}
.gual .hihi{font-family:'Caveat',cursive;font-size:28px;color:#fcd34d;line-height:1}
.gual .lump{position:absolute;top:-30px;left:var(--x);width:22px;height:18px;border-radius:46% 54% 50% 50%/55% 45% 55% 45%;background:#1f2937;border:2px solid #6b7280;
animation:lumpfall var(--d) linear var(--w) infinite}
@keyframes lumpfall{to{transform:translateY(190px) rotate(300deg)}}
[data-testid="stElementContainer"]:has(.gual)+[data-testid="stElementContainer"],.stElementContainer:has(.gual)+div{margin-top:-1rem}
.freeze{border-top:0!important;border-radius:0 0 16px 16px!important;padding-top:4px!important}
.party{background:#fffbeb;border:4px solid #fcd34d;border-radius:16px;padding:10px 14px;color:#14532d;display:flex;align-items:center;gap:14px}
.party .ltr{flex:none;width:74px;height:74px;border-radius:50%;background:#fcd34d;border:4px solid #f59e0b;display:flex;align-items:center;justify-content:center;font-size:44px;font-weight:800;
animation:var(--a) .9s cubic-bezier(.2,1.6,.4,1)}
@keyframes ltrA{0%{transform:scale(0) rotate(-200deg)}100%{transform:scale(1)}}
@keyframes ltrB{0%{transform:scale(0) rotate(200deg)}100%{transform:scale(1)}}
.party .pt1{font-size:19px;font-weight:800;line-height:1.15;white-space:nowrap}
.party .pt2{font-size:14px;font-weight:600}
.confetti{position:fixed;inset:0;pointer-events:none;z-index:999999;overflow:hidden}
.confetti i{position:absolute;top:-24px;left:var(--x);width:var(--s);height:calc(var(--s)*1.6);background:var(--b);border-radius:2px;opacity:0;
animation:var(--a) var(--d) cubic-bezier(.2,.6,.4,1) var(--w) 1 forwards}
.confetti i.r{border-radius:50%;height:var(--s)}
@keyframes confA{0%{opacity:1;transform:translate(0,0) rotate(0)}85%{opacity:1}100%{opacity:0;transform:translate(var(--dx),108vh) rotate(var(--r))}}
@keyframes confB{0%{opacity:1;transform:translate(0,0) rotate(0)}85%{opacity:1}100%{opacity:0;transform:translate(var(--dx),108vh) rotate(var(--r))}}
@media (prefers-reduced-motion:reduce){.elf .elfbody,.elf .elfkey,.gual,.gual .gt,.gual .lump,.party .ltr{animation:none!important}.confetti{display:none}}
@keyframes pop{0%{transform:scale(.6) rotate(-8deg)}60%{transform:scale(1.12)}100%{transform:scale(1)}}
@media (prefers-reduced-motion:reduce){.stApp,.lights i,.st-key-doors button{animation:none!important;transition:none!important}}
header[data-testid="stHeader"]{background:transparent}
[data-testid="stMarkdownContainer"],[data-testid="stMarkdownContainer"] *{font-family:'Lexend',sans-serif}
[data-testid="stMarkdownContainer"] .kicker{font-family:'Caveat',cursive}
[data-testid="stMainBlockContainer"],.block-container{padding-top:2.2rem!important;padding-bottom:2rem!important}
.stButton button{min-height:52px;font-weight:800;border-radius:12px}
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


ELF = """<svg viewBox="0 0 150 150" width="104" height="104" role="img" aria-label="An sìthiche crosta leis an iuchair" class="elf">
<g class="elfbody">
<path d="M46 150 Q46 108 75 108 Q104 108 104 150 Z" fill="#15803d" stroke="#052e16" stroke-width="3"/>
<path d="M52 114 l8 9 7-9 8 9 8-9 7 9 8-9" fill="none" stroke="#dc2626" stroke-width="5" stroke-linejoin="round" stroke-linecap="round"/>
<path d="M33 74 L6 58 L34 92 Z" fill="#f2c9a0" stroke="#052e16" stroke-width="3" stroke-linejoin="round"/>
<path d="M117 74 L144 58 L116 92 Z" fill="#f2c9a0" stroke="#052e16" stroke-width="3" stroke-linejoin="round"/>
<circle cx="75" cy="80" r="34" fill="#f8d9b6" stroke="#052e16" stroke-width="3"/>
<path d="M38 66 Q60 10 122 22 Q104 34 112 66 Q75 50 38 66 Z" fill="#16a34a" stroke="#052e16" stroke-width="3" stroke-linejoin="round"/>
<path d="M37 68 Q75 50 113 68" fill="none" stroke="#dc2626" stroke-width="9" stroke-linecap="round"/>
<circle cx="124" cy="22" r="7" fill="#fcd34d" stroke="#052e16" stroke-width="3"/>
<path d="M52 72 l16 6 M98 72 l-16 6" stroke="#052e16" stroke-width="4" stroke-linecap="round"/>
<circle cx="62" cy="84" r="4.5" fill="#052e16"/><circle cx="88" cy="84" r="4.5" fill="#052e16"/>
<circle cx="52" cy="95" r="6" fill="#fca5a5" opacity=".8"/><circle cx="98" cy="95" r="6" fill="#fca5a5" opacity=".8"/>
<path d="M60 98 Q78 112 94 94" fill="none" stroke="#052e16" stroke-width="3.5" stroke-linecap="round"/>
<path d="M90 92 l6 4" stroke="#052e16" stroke-width="3" stroke-linecap="round"/>
</g>
<g class="elfkey">
<circle cx="126" cy="112" r="9" fill="#f8d9b6" stroke="#052e16" stroke-width="3"/>
<g fill="none" stroke="#fcd34d" stroke-width="6" stroke-linecap="round"><circle cx="126" cy="128" r="7"/><path d="M126 135 v14 M126 143 h7 M126 149 h5"/></g>
</g></svg>"""



def elf_svg(mood="smirk", size=104, key=True):
    svg = ELF if key else ELF.split('<g class="elfkey">')[0] + "</svg>"
    svg = svg.replace('width="104" height="104"', f'width="{size}" height="{size}"')
    wink = '<path d="M90 92 l6 4" stroke="#052e16" stroke-width="3" stroke-linecap="round"/>'
    if mood == "sad":
        svg = (svg.replace('M52 72 l16 6 M98 72 l-16 6', 'M52 76 l16 -6 M98 76 l-16 -6')
                  .replace('M60 98 Q78 112 94 94', 'M62 104 Q76 92 90 104').replace(wink, ''))
    elif mood == "laugh":
        svg = (svg.replace('class="elf"', 'class="elf laugh"')
                  .replace('<circle cx="62" cy="84" r="4.5" fill="#052e16"/><circle cx="88" cy="84" r="4.5" fill="#052e16"/>',
                           '<path d="M56 86 q6 -8 12 0 M82 86 q6 -8 12 0" fill="none" stroke="#052e16" stroke-width="4" stroke-linecap="round"/>')
                  .replace('<path d="M60 98 Q78 112 94 94" fill="none" stroke="#052e16" stroke-width="3.5" stroke-linecap="round"/>',
                           '<path d="M59 96 Q77 122 95 96 Z" fill="#7f1d1d" stroke="#052e16" stroke-width="3" stroke-linejoin="round"/>')
                  .replace(wink, ''))
    return svg


def confetti(seed, pieces=46, variant="A"):
    rnd = random.Random(seed)
    cols = ["#ef4444", "#fcd34d", "#22c55e", "#60a5fa", "#f8fafc", "#f472b6"]
    bits = "".join(
        f'<i class="{"r" if rnd.random() < .3 else ""}" style="--x:{rnd.uniform(0, 100):.1f}%;--s:{rnd.randint(7, 13)}px;--b:{rnd.choice(cols)};'
        f'--d:{rnd.uniform(1.6, 3.2):.2f}s;--w:{rnd.uniform(0, .6):.2f}s;--dx:{rnd.randint(-90, 90)}px;--r:{rnd.randint(300, 900)}deg;--a:conf{variant}"></i>'
        for _ in range(pieces))
    return f'<div class="confetti" aria-hidden="true">{bits}</div>'


GUAL = ('<div class="gual" role="alert">' + "".join(
    f'<span class="lump" style="--x:{x}%;--d:{d}s;--w:{w}s"></span>' for x, d, w in
    [(6, 1.9, 0), (22, 2.4, .7), (78, 2.1, .3), (92, 2.6, 1.1), (50, 2.9, 1.5)])
    + elf_svg("laugh", 92, key=False)
    + '<div><div class="gt">Gual!</div><div class="hihi">Hì hì hì!</div></div></div>')

SNOW_CSS = """<style>
[data-testid="stMainBlockContainer"],.block-container{max-width:1400px!important;padding:1.1rem 2.5rem 1rem!important}
.hdr{display:flex;justify-content:space-between;align-items:flex-end;margin-bottom:10px}
.elfbox{display:flex;align-items:center;gap:6px}
.bubble{background:#fff;color:#14532d;border-radius:18px;padding:10px 18px;font-size:22px;font-weight:700;position:relative;margin-right:10px}
.bubble::after{content:"";position:absolute;right:-12px;top:50%;margin-top:-9px;border:9px solid transparent;border-left:14px solid #fff;border-right:0}
</style>"""


BULBS = ["#ef4444", "#fcd34d", "#22c55e", "#60a5fa"]
LIGHTS = '<div class="lights" aria-hidden="true">' + "".join(
    f'<i style="--b:{BULBS[i % 4]};animation-delay:{i * 0.3:.1f}s"></i>' for i in range(12)) + "</div>"
DOOR_COLOURS = ["#b91c1c", "#15803d", "#a16207", "#1e3a8a", "#b91c1c", "#15803d"]


def baubles(t, letters):
    """One slot per station, in station order, so the letters spell the word."""
    out = ""
    for d in sorted(DOORS, key=STATION.get):
        on = d in t["found"]
        out += f'<span class="bb{" on" if on else ""}">{DOORS[d] if on and letters else ""}</span>'
    return f'<div style="display:flex;gap:9px;flex-wrap:wrap" role="img" aria-label="{len(t["found"])} de 6 litrichean">{out}</div>'


# ---------------------------------------------------------------- leaderboard
@st.fragment(run_every=3)
def board():
    with G["lock"]:
        teams = [dict(t, found=dict(t["found"])) for t in G["teams"].values()]
        first = G["first"]
    teams.sort(key=lambda t: (-points(t), not t["done"], t["name"].lower()))
    if first:
        key = elf_svg("sad", key=False)                              # the key is gone!
        elf = f'<div class="elfbox lost"><div class="bubble">Ò, chan eil! Lorg iad am baga-puist!</div>{key}</div>'
    else:
        elf = f'<div class="elfbox"><div class="bubble">Hì hì hì! Cha lorg sibh am baga-puist!</div>{ELF}</div>'
    st.markdown(f'<div class="hdr"><div><div class="kicker">Am Post Nollaig</div><p class="big">Clàr nam Puingean</p></div>{elf}</div>',
                unsafe_allow_html=True)
    if first:
        st.markdown(f'<div class="banner">Lorg {html.escape(first)} am baga-puist! Nollaig Chridheil!</div>', unsafe_allow_html=True)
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
                f'<span>Dùbhlan = <b>+{P_BONUS}</b></span><span>A’ chiad sgioba a lorgas am baga-puist = <b>+{P_FIRST}</b></span></div>', unsafe_allow_html=True)


# ---------------------------------------------------------------- teacher
def teacher():
    st.markdown('<p class="big">Tidsear</p>', unsafe_allow_html=True)
    pin = st.secrets["pin"] if _has_secrets() else DEFAULT_PIN
    if st.text_input("PIN", type="password") != str(pin):
        st.info("Enter the teacher PIN to see answers and reset the game.")
        return
    st.write("Team devices: open the app address. Projector: add `?view=board` to the address.")
    st.write("Answers: " + " · ".join(f"Station {STATION[d]} → door {d} → {L}" for d, L in sorted(DOORS.items(), key=lambda x: STATION[x[0]])) + " · word STAMPA (also STAMPAICHEAN) · post bag in the cupboard")
    with G["lock"]:
        teams = [dict(t, found=dict(t["found"])) for t in G["teams"].values()]
    for t in teams:
        st.write(f"**{t['name']}** · {points(t)} points · stations solved: "
                 f"{sorted(STATION[d] for d in t['found']) or 'none'} · coal {t['coal']} · Dùbhlan {t.get('bonus', 0)} · "
                 f"{'finished' if t['done'] else 'playing'}")
        b1, b2 = st.columns(2)
        if b1.button(f"+{P_BONUS} Dùbhlan", key=f"bonus+{t['name']}"):
            with G["lock"]:
                G["teams"][t["name"]]["bonus"] = G["teams"][t["name"]].get("bonus", 0) + 1
            st.rerun()
        if b2.button("Undo Dùbhlan", key=f"bonus-{t['name']}", disabled=not t.get("bonus")):
            with G["lock"]:
                G["teams"][t["name"]]["bonus"] = max(0, G["teams"][t["name"]].get("bonus", 0) - 1)
            st.rerun()
    c1, c2 = st.columns(2)
    if c1.button("Reset scores (keep teams)"):
        with G["lock"]:
            for t in G["teams"].values():
                t.update(found={}, coal=0, bonus=0, freeze_until=0.0, done=False, done_at=None, last_coal=None)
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
    st.markdown(f'<div class="freeze"><div>Doras ceàrr. Fuirich…</div><div class="n">{left}</div>'
                f'<div>Thoir sùil air an obair agad a-rithist.</div></div>', unsafe_allow_html=True)


def join():
    st.markdown(LIGHTS + '<div class="kicker">Am Post Nollaig</div><p class="big" style="margin-bottom:12px">Seòmar a’ Phuist</p>', unsafe_allow_html=True)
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
                G["teams"][name] = {"name": name, "found": {}, "coal": 0, "bonus": 0, "freeze_until": 0.0, "done": False, "done_at": None, "last_coal": None}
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

    st.markdown(LIGHTS + f'<div style="display:flex;justify-content:space-between;align-items:flex-end;color:#f8fafc">'
                f'<div><div style="font-size:13px;font-weight:600;color:#d1fae5">AN SGIOBA AGAD</div><p class="big" style="font-size:30px!important">{html.escape(name)}</p></div>'
                f'<div style="text-align:right"><span style="font-size:40px;font-weight:800;color:#fcd34d;line-height:1">{points(t)}</span><div style="font-size:13px">puingean</div></div></div>'
                f'<div class="panel" style="margin:10px 0"><div style="display:flex;justify-content:space-between;align-items:center;margin-bottom:8px">'
                f'<span style="font-weight:600">Na litrichean agad</span><span style="font-size:20px;font-weight:700"><span class="coal"></span> × {t["coal"]}</span></div>'
                f'{baubles(t, letters=True)}</div>', unsafe_allow_html=True)

    if t["done"]:
        st.markdown('<div class="banner">Nollaig Chridheil! Lorg sibh am facal!<br>Tha am baga-puist anns a’ PHREAS!</div>', unsafe_allow_html=True)
        if st.session_state.pop("celebrate", False):
            st.markdown(confetti("final", pieces=90), unsafe_allow_html=True)
            st.balloons()
        return

    msg = st.session_state.pop("msg", None)
    if frozen:
        st.markdown(GUAL, unsafe_allow_html=True)
        countdown(name)
    elif msg and msg[0] == "ok":
        n, letter = msg[1]
        v = "AB"[len(t["found"]) % 2]                      # a new animation name makes the party play again
        st.markdown(f'<div class="party" role="status"><div class="ltr" style="--a:ltr{v}">{letter}</div>'
                    f'<div style="flex:1"><div class="pt1">Doras {n}: litir {letter}!</div>'
                    f'<div class="pt2">Sgrìobh i air an duilleag-fhreagairt.</div></div>{elf_svg("sad", 54, key=False)}</div>'
                    + confetti(n, variant=v), unsafe_allow_html=True)
    elif msg:
        st.info(msg[1])
    else:
        st.markdown('<div style="color:#f8fafc;font-weight:600;margin-bottom:6px">Tagh doras. Doras ceart = litir. Doras ceàrr = gual!</div>', unsafe_allow_html=True)

    css = "".join(f".st-key-d{n} button{{--c:{DOOR_COLOURS[i % 6]}}}" for i, n in enumerate(ORDER))
    for n in t["found"]:                                   # open doors: cream, with the letter inside
        css += (f".st-key-d{n} button{{background:#fffbeb!important;border-color:#fcd34d!important;color:#14532d!important;"
                f"opacity:1!important;animation:pop .45s ease-out}}"
                f".st-key-d{n} button::after{{display:none}}"
                f".st-key-d{n} button::before{{content:'{n}';position:absolute;top:5px;left:9px;font-size:13px;font-weight:600;color:#6b7280}}")
    if frozen and t.get("last_coal"):                      # the wrong door shows its lump of coal
        n = t["last_coal"]
        css += (f".st-key-d{n} button{{background:#111827!important;border-color:#9ca3af!important;opacity:1!important}}"
                f".st-key-d{n} button p{{visibility:hidden}}"
                f".st-key-d{n} button::after{{right:24%;top:28%;width:52%;height:44%;margin:0;border-radius:46% 54% 50% 50%/55% 45% 55% 45%;"
                f"background:#030712;box-shadow:inset 6px 6px 0 #374151}}")
    st.markdown(f"<style>{css}</style>", unsafe_allow_html=True)
    with st.container(key="doors"):
        for n in ORDER:
            got = n in t["found"]
            if st.button(t["found"][n] if got else str(n), key=f"d{n}", disabled=frozen, help=f"Doras {n}" if got else None):
                kind, letter = open_door(name, n)
                if kind == "letter":
                    st.session_state["msg"] = ("ok", (n, letter))
                elif kind == "again":
                    st.session_state["msg"] = ("info", f"Tha doras {n} agad mu thràth: litir {letter}.")
                st.rerun()

    ready = len(t["found"]) == len(DOORS)
    with st.form("word"):
        raw = st.text_input("Dè am facal dìomhair?" if ready else "Lorg na sia litrichean an toiseach.", max_chars=20, disabled=not ready)
        if st.form_submit_button("Seall", disabled=not ready or frozen):
            if try_word(name, raw):
                st.session_state["celebrate"] = True
                st.rerun()
            else:
                st.session_state["msg"] = ("info", "Chan e sin e. Cuir na sia litrichean ann an òrdugh eile.")
                st.rerun()


if view == "board":
    st.markdown(SNOW_CSS, unsafe_allow_html=True)
    board()
elif view == "tidsear":
    teacher()
else:
    team_view()
