import streamlit as st

PAGES = {
    "Dashboard": "▦", "Inventory": "▣", "Sales": "↗", "Transactions": "⇄",
    "Manage Data": "✎", "AI Insights": "✦", "Suppliers": "◈",
    "Warehouses": "⌂", "Purchase Orders": "▤", "Settings": "⚙",
}

CSS = """
<style>
:root {
  --bg:#080808; --panel:#141414; --accent:#ffc400;
  --fg:#ffffff; --muted:#b9b9b9; --line:#34312a;
}
.stApp {
  background:radial-gradient(ellipse at 95% 0%, #241d09 0%, transparent 33%),var(--bg);
  color:var(--fg);
}
[data-testid="stHeader"] {background:rgba(8,8,8,.94);}
[data-testid="stSidebar"] {
  background:#111111; border-right:1px solid var(--line);
}
[data-testid="stSidebar"] [role="radiogroup"] {gap:5px;}
[data-testid="stSidebar"] [role="radiogroup"] label {
  padding:8px 10px; border:1px solid transparent; border-radius:10px;
}
[data-testid="stSidebar"] [role="radiogroup"] label:hover {
  background:#242014; border-color:#50421b;
}
[data-testid="stSidebar"] [role="radiogroup"] label:has(input:checked) {
  background:#30260a; border-color:#806100;
}
.block-container {max-width:1440px; padding-top:2rem; padding-bottom:3rem;}
.brand {display:flex;align-items:center;gap:12px;padding:8px 0 18px;}
.brand span {
  display:grid;place-items:center;width:42px;height:42px;border-radius:12px;
  background:#ffc400;color:#080808;font-size:22px;font-weight:800;
}
.brand b {font-size:16px;letter-spacing:1.5px;color:#fff;}
.hero {
  padding:24px 26px;margin:0 0 20px;border:1px solid #463a17;
  border-radius:18px;background:linear-gradient(115deg,#211b0b,#141414 65%);
}
.hero b {color:#ffc400;font-size:12px;letter-spacing:2px;}
.hero h1 {
  color:#fff!important;font-size:clamp(30px,4vw,48px);
  line-height:1.15;margin:8px 0 0;padding:0;
}
.section-note {color:var(--muted);margin-top:-5px;}
.cards {display:grid;grid-template-columns:repeat(auto-fit,minmax(155px,1fr));gap:14px;margin:0 0 22px;}
.slot {min-width:0;}
.card {
  height:100%;padding:17px;border:1px solid var(--line);border-radius:15px;
  background:linear-gradient(145deg,#1b1b1b,#121212);
  box-shadow:inset 0 1px 0 #333,0 7px 18px #0005;
  transition:transform .18s ease,border-color .18s ease;
}
.card:hover {transform:translateY(-3px);border-color:#8a6a00;}
.card i {
  display:grid;place-items:center;width:34px;height:34px;margin-bottom:12px;
  border-radius:9px;background:#30260a;color:#ffc400;font-style:normal;
}
.card small {display:block;color:#b9b9b9;font-size:12px;letter-spacing:.5px;}
.card strong {display:block;color:#fff;font-size:clamp(19px,2vw,28px);margin-top:5px;overflow-wrap:anywhere;}
[data-testid="stForm"],[data-testid="stExpander"] {
  background:#141414;border:1px solid var(--line);border-radius:14px;
}
[data-testid="stDataFrame"] {border:1px solid var(--line);border-radius:10px;}
.stButton button,.stDownloadButton button,[data-testid="stFormSubmitButton"] button {
  border-radius:9px;border:1px solid #806100;background:#211b0b;color:#fff;
  transition:background .15s ease,border-color .15s ease;
}
.stButton button:hover,.stDownloadButton button:hover,[data-testid="stFormSubmitButton"] button:hover {
  background:#342906;border-color:#ffc400;color:#fff;
}
button:focus-visible {outline:2px solid #ffc400!important;outline-offset:2px;}
[data-baseweb="tab-highlight"] {background:#ffc400!important;}
@media(max-width:640px) {
  .block-container {padding-left:1rem;padding-right:1rem;}
  .hero {padding:16px;}
  .cards {grid-template-columns:repeat(2,minmax(0,1fr));gap:9px;}
  .card {padding:12px;}
}
@media(prefers-reduced-motion:reduce) {
  .card,.stButton button,.stDownloadButton button {transition:none;}
  .card:hover {transform:none;}
}
</style>
"""

CSS += """
<style>
.hero {
  position:relative;overflow:hidden;isolation:isolate;min-height:112px;
  display:flex;align-items:center;justify-content:space-between;gap:18px;
}
.hero-copy {position:relative;z-index:1;min-width:0;}
.hero.dashboard-hero {min-height:210px;}
.hero.dashboard-hero::before {
  content:"";position:absolute;inset:0;z-index:-1;pointer-events:none;
  background:repeating-linear-gradient(125deg,transparent 0 36px,#ffc4000b 37px 38px,transparent 39px 72px);
}
.cube-stage {
  position:relative;flex:0 0 150px;height:150px;display:grid;place-items:center;
  perspective:700px;pointer-events:none;
}
.cube-orbit {position:relative;width:78px;height:78px;transform-style:preserve-3d;
  animation:cubeSpin 14s linear 2;}
.cube-face {
  position:absolute;inset:0;border:1px solid #ffc400;
  background:linear-gradient(135deg,#ffc40038,#ffc40009);
  box-shadow:inset 0 0 18px #ffc40022,0 0 8px #ffc40055;
  backface-visibility:visible;
}
.cube-front {transform:translateZ(39px);}
.cube-back {transform:rotateY(180deg) translateZ(39px);}
.cube-right {transform:rotateY(90deg) translateZ(39px);}
.cube-left {transform:rotateY(-90deg) translateZ(39px);}
.cube-top {transform:rotateX(90deg) translateZ(39px);}
.cube-bottom {transform:rotateX(-90deg) translateZ(39px);}
.cube-ring {
  position:absolute;width:136px;height:42px;bottom:12px;border:1px solid #ffc40066;
  border-radius:50%;box-shadow:0 0 18px #ffc40033;transform:rotate(-12deg);
}
@keyframes cubeSpin {
  from {transform:rotateX(-22deg) rotateY(35deg);}
  to {transform:rotateX(-22deg) rotateY(395deg);}
}
@keyframes scrollCube {
  from {transform:rotateX(0deg) rotateZ(0deg);}
  to {transform:rotateX(36deg) rotateZ(18deg);}
}
@keyframes scrollCard {
  from {transform:perspective(900px) translateY(15px) rotateX(10deg);}
  to {transform:perspective(900px) translateY(0) rotateX(0deg);}
}
@supports (animation-timeline: view()) {
  .cube-stage {animation:scrollCube linear both;animation-timeline:view();animation-range:entry 0% exit 100%;}
  .slot {animation:scrollCard linear both;animation-timeline:view();animation-range:entry 0% entry 90%;}
}
@media(max-width:640px) {
  .hero.dashboard-hero {min-height:125px;}
  .cube-stage {flex-basis:86px;height:86px;transform:scale(.58);transform-origin:center;}
}
@media(prefers-reduced-motion:reduce) {
  .cube-orbit,.cube-stage,.slot {animation:none!important;}
}
</style>
"""

def inject_theme():
    st.markdown(CSS, unsafe_allow_html=True)

def splash():
    if st.session_state.get("inventory_splash_seen"):
        return
    st.session_state["inventory_splash_seen"] = True
    # Project a cube into 2D and animate particles onto its edges.
    import random
    rng = random.Random(12)
    vertices = [(35, 48), (90, 20), (145, 48), (90, 76),
                (35, 105), (90, 133), (145, 105)]
    edges = [(0,1),(1,2),(2,3),(3,0),(0,4),(4,5),(5,6),
             (6,2),(3,5)]
    dots = []
    for a, b in edges:
        x1,y1 = vertices[a]
        x2,y2 = vertices[b]
        for i in range(10):
            t = i / 10
            x,y = x1+(x2-x1)*t, y1+(y2-y1)*t
            dx,dy = rng.randint(-180,180), rng.randint(-160,160)
            dots.append(f'<i style="left:{x}px;top:{y}px;--dx:{dx}px;--dy:{dy}px;--delay:{rng.random()*.35:.2f}s"></i>')
    markup = """
    <style>
    .inventory-splash{position:fixed;inset:0;z-index:999999;display:grid;place-items:center;
      background:radial-gradient(ellipse at center,#282006,#080808 60%);pointer-events:none;
      animation:inventorySplashExit .45s ease 2s forwards;}
    .inventory-splash-inner{text-align:center;color:#fff;font-family:system-ui,sans-serif;}
    .inventory-cube{position:relative;width:180px;height:145px;margin:auto;}
    .inventory-cube i{position:absolute;width:4px;height:4px;border-radius:50%;background:#ffc400;
      box-shadow:0 0 8px #ffc400;animation:inventoryJoin 1.35s cubic-bezier(.15,.8,.25,1) var(--delay) both;}
    .inventory-splash-inner b{font-size:20px;letter-spacing:4px;}
    @keyframes inventoryJoin{from{opacity:0;transform:translate(var(--dx),var(--dy)) scale(1.8)}
      to{opacity:1;transform:none}}
    @keyframes inventorySplashExit{to{opacity:0;visibility:hidden}}
    @media(prefers-reduced-motion:reduce){.inventory-splash{display:none}}
    </style>
    <div class="inventory-splash"><div class="inventory-splash-inner">
    <div class="inventory-cube">""" + "".join(dots) + """</div><b>GODOWN</b></div></div>"""
    from textwrap import dedent
    st.markdown(dedent(markup), unsafe_allow_html=True)

def nav():
    st.markdown('<div class="brand"><span>▣</span><b>GODOWN</b></div>', unsafe_allow_html=True)
    return st.radio("Navigation", list(PAGES), format_func=lambda p: f"{PAGES[p]}  {p}", label_visibility="collapsed")

def background_3d(products):
    # The background is drawn by CSS behind the native Streamlit content.
    pass

def page_header(page):
    from html import escape
    title = "Warehouse Overview" if page == "Dashboard" else page
    dashboard = page == "Dashboard"
    cube = ""
    if dashboard:
        faces = "".join(f'<span class="cube-face cube-{side}"></span>'
                        for side in ("front","back","right","left","top","bottom"))
        cube = f'<div class="cube-stage" aria-hidden="true"><div class="cube-ring"></div><div class="cube-orbit">{faces}</div></div>'
    cls = "hero dashboard-hero" if dashboard else "hero"
    st.markdown(
        f'<div class="{cls}"><div class="hero-copy"><b>GODOWN</b>'
        f'<h1>{escape(title)}</h1></div>{cube}</div>',
        unsafe_allow_html=True,
    )

def dashboard_3d(products, sales, money):
    from html import escape
    cards = [
        ("◆", "Inventory value", money(products["inventory_value"].sum())),
        ("▣", "Units in stock", f"{products['stock'].sum():,.0f}"),
        ("↗", "Sales value", money((sales["quantity"] * sales["unit_price"]).sum())),
        ("!", "Low-stock SKUs", int((products["status"] != "Healthy").sum())),
        ("⇄", "Units sold", f"{sales['quantity'].sum():,.0f}"),
    ]
    body = "".join(
        f'<div class="slot"><div class="card"><i>{icon}</i><small>{label}</small>'
        f'<strong>{escape(str(value))}</strong></div></div>'
        for icon, label, value in cards
    )
    st.markdown(f'<div class="cards">{body}</div>', unsafe_allow_html=True)


@st.cache_resource(show_spinner="MySQL se connect ho raha hai...")
def prepare_database(key, _config, _init_schema):
    import mysql.connector

    server = {k: v for k, v in _config.items() if k != "database"}
    conn = mysql.connector.connect(**server)
    cursor = conn.cursor()
    cursor.execute(f"CREATE DATABASE IF NOT EXISTS `{_config['database'].replace('`', '')}`")
    cursor.close()
    conn.close()
    _init_schema(seed=True)
    return True


def auto_mysql(get_config, connect, init_schema, load):
    try:
        config = get_config()
        if not config:
            raise RuntimeError(".streamlit/secrets.toml mein [mysql] settings nahi milin.")
        prepare_database(f"{config['host']}:{config['port']}/{config['database']}", config, init_schema)
        data = load()
        return data
    except Exception as exc:
        st.error(f"Database setup failed: {exc}")
        st.stop()