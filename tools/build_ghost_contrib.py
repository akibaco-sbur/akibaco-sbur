"""My Trail: a ghost walks the last 12 months of the contribution graph.
Visited days glow, then turn into fallen leaves by level
(L4 ginkgo, L3 maple, L2 green leaf, L1 acorn, L0 nothing).
At the end the ghost notices the legend ("!"), sweeps it, and collects
only the acorn. Data comes from the GitHub GraphQL API using the
CONTRIB_TOKEN env var (a PAT with repo scope; the profile setting
"Show private contributions on my profile" must be ON), or from a
local snapshot file when CONTRIB_DATA_JSON points at one.
Writes ghost-contrib.svg at the repository root. Stdlib only.
"""
import math, datetime, json, os, urllib.request

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
LOGIN = os.environ.get("GH_LOGIN", "akibaco-sbur")
LMAP = {"NONE": 0, "FIRST_QUARTILE": 1, "SECOND_QUARTILE": 2,
        "THIRD_QUARTILE": 3, "FOURTH_QUARTILE": 4}
_today = datetime.date.today()
_sun0 = _today - datetime.timedelta(days=(_today.weekday() + 1) % 7)
START = _sun0 - datetime.timedelta(days=52 * 7)   # Sunday 52 weeks back

def _fetch_calendar():
    token = os.environ["CONTRIB_TOKEN"]
    frm = (_today - datetime.timedelta(days=365)).isoformat() + "T00:00:00Z"
    to = _today.isoformat() + "T23:59:59Z"
    query = ("query($login: String!, $from: DateTime!, $to: DateTime!) {"
             " user(login: $login) { contributionsCollection(from: $from, to: $to) {"
             " contributionCalendar { weeks { contributionDays { date contributionLevel } } } } } }")
    body = json.dumps({"query": query,
                       "variables": {"login": LOGIN, "from": frm, "to": to}}).encode("utf-8")
    req = urllib.request.Request("https://api.github.com/graphql", data=body,
                                 headers={"Content-Type": "application/json",
                                          "Authorization": "Bearer " + token},
                                 method="POST")
    with urllib.request.urlopen(req, timeout=30) as resp:
        return json.load(resp)

_snap_path = os.environ.get("CONTRIB_DATA_JSON")
_snap = json.load(open(_snap_path)) if _snap_path else _fetch_calendar()
_cal = _snap["data"]["user"]["contributionsCollection"]["contributionCalendar"]
_by_date = {day["date"]: LMAP[day["contributionLevel"]]
            for w in _cal["weeks"] for day in w["contributionDays"]}
LEVEL_GRID = [[_by_date.get((START + datetime.timedelta(days=c * 7 + r)).isoformat(), 0)
               for r in range(7)] for c in range(53)]
DAYS = []
for c in range(53):
    for r in range(7):
        DAYS.append((START + datetime.timedelta(days=c * 7 + r), LEVEL_GRID[c][r]))
ORDER = []
for c in range(53):
    rows = range(7) if c % 2 == 0 else range(6, -1, -1)
    for r in rows:
        ORDER.append(c * 7 + r)
STEP_OF = {cell: s for s, cell in enumerate(ORDER)}

CELL, GAP, PITCH = 12, 4, 16
OX, OY = 48, 40
CW, CH = 940, 200
LEVEL_FILL = ["#ebedf0", "#9be9a8", "#40c463", "#30a14e", "#216e39"]
T = 88.1
STEP = 0.18
W0 = 3.5                                # walk starts after the reset phase + a pause
ENTER_T = 1.2                           # ghost glides in from the left first
VISIT = [W0 + ENTER_T + s * STEP for s in range(len(DAYS))]   # per step index
WALK_END = VISIT[-1]                    # 68.6
GLIDE_END = WALK_END + 2.0              # 70.6, at the wait position
BANG_ON = WALK_END + 4.0                # 72.6, "!" pops over the ghost
WAIT_END = WALK_END + 5.0               # 73.6, ghost starts descending
DESC_END = WALK_END + 6.6               # 75.6, ghost reaches the legend row
TRAVERSE_END = WALK_END + 12.6          # 82.6, legend sweep finished
OUT_END = WALK_END + 14.6               # 84.6, ghost gone
FLIP_STAGGER = 0.004
FLIP_DUR = 0.5
FLIP_T = [STEP_OF[i] * FLIP_STAGGER for i in range(len(DAYS))]  # per cell index

def pct(t):
    return t / T * 100.0

# ---------- leaf sprites (12x12) ----------
def leaf_group(rows, pal):
    px = {}
    for y, row in enumerate(rows):
        for x, ch in enumerate(row):
            if ch != ".": px[(x, y)] = pal[ch]
    return px

GINKGO = leaf_group([
    "............",
    "..YY....YY..",
    ".YYYY..YYYY.",
    "YYYYYYYYYYYY",
    "YYYYYDYYYYYY",
    ".YYYYYYYYYD.",
    ".YYYYYYYYDD.",
    "..YYYYYYDD..",
    "...YYYYYY...",
    ".....SS.....",
    ".....SS.....",
    ".....SS....."], {"Y": "#f2b82e", "D": "#d99a16", "S": "#b57e10"})
MAPLE = leaf_group([
    "............",
    ".....RR.....",
    "....RRRR....",
    ".R..RRRR..R.",
    ".RRRRRRRRRR.",
    "..RRRRRRRR..",
    "...RRRRRR...",
    "...DRRRRD...",
    ".....SS.....",
    ".....SS.....",
    ".....SS.....",
    "............"], {"R": "#e2571e", "D": "#c2431a", "S": "#8a5a2b"})
def leaf_shape(leaf, shade, stem):
    return leaf_group([
        "............",
        "......L.....",
        ".....LLL....",
        "....LLLLL...",
        "...LLLLLLL..",
        "...LLLLLLD..",
        "...LLLLLD...",
        "....LLLL....",
        "....LLL.....",
        "...TT.......",
        "..TT........",
        "..T........."], {"L": leaf, "D": shade, "T": stem})
GREENLEAF = leaf_shape("#57a773", "#3e7d54", "#5d7a3a")
ACORN = leaf_group([
    "............",
    ".....TT.....",
    "...CCCCCC...",
    "..CCCCCCCC..",
    ".CCCCCCCCCC.",
    "..CCCCCCCC..",
    "...NNNNNN...",
    "...NNNNNN...",
    "....NNNN....",
    "....NNNN....",
    ".....NN.....",
    "............"], {"C": "#7a4a21", "N": "#cf9a58", "T": "#5d3a1a"})
LEAF_OF_LEVEL = {4: GINKGO, 3: MAPLE, 2: GREENLEAF, 1: ACORN, 0: None}

def runs_of(pxmap):
    by = {}
    for (x, y), c in pxmap.items(): by.setdefault(c, {}).setdefault(y, []).append(x)
    out = ""
    for c, rows in by.items():
        d = ""
        for y in sorted(rows):
            xs = sorted(rows[y]); s0 = p0 = xs[0]
            for x in xs[1:]:
                if x == p0 + 1: p0 = x; continue
                d += f"M{s0} {y}h{p0 - s0 + 1}v1h-{p0 - s0 + 1}z"; s0 = p0 = x
            d += f"M{s0} {y}h{p0 - s0 + 1}v1h-{p0 - s0 + 1}z"
        out += f'<path fill="{c}" d="{d}"/>'
    return out

# ---------- ghost (from build-ghost-v1 body generator) ----------
EDGE = "#cfdde2"; WHITE = "#ffffff"; CYAN = "#d9f2f4"; PINK = "#fbe9ec"
SHADE = "#e8f1f3"; BLUSH = "#a8e6ec"; BROWN = "#8a5a3b"; BROWND = "#6f452b"
GW, GH = 28, 30
def body_cells(phase):
    cx, cy, rx, ry = 13.5, 15.0, 11.5, 10.5
    cells = {}
    for x in range(GW):
        dx = (x + 0.5 - cx) / rx
        if abs(dx) >= 1: continue
        half = ry * math.sqrt(1 - dx * dx)
        top = cy - half
        wave = 1 if math.sin(x * 0.85 + phase) > 0.25 else 0
        bot = cy + half - 1.6 + wave
        for y in range(GH):
            if top <= y + 0.5 <= bot + 1: cells[(x, y)] = WHITE
    for (ax, ay) in [(1.8, 18.5), (25.2, 18.5)]:
        for y in range(GH):
            for x in range(GW):
                if ((x + 0.5 - ax) / 1.7) ** 2 + ((y + 0.5 - ay) / 2.3) ** 2 <= 1:
                    cells[(x, y)] = WHITE
    out = {}
    for (x, y) in cells:
        if any((x + dx, y + dy) not in cells for dx, dy in ((1,0),(-1,0),(0,1),(0,-1))):
            out[(x, y)] = EDGE; continue
        c = WHITE
        if y + 0.5 > cy - 1:
            tl = (cx - 4.5 - (x + 0.5)) / 5.0
            tp = ((x + 0.5) - (cx + 5.5)) / 5.0
            if tl > 0.5: c = CYAN
            elif tl > 0: c = "#eefafb"
            elif tp > 0.5: c = PINK
            elif tp > 0: c = "#fef4f6"
        if y + 0.5 > cy + 7.2: c = SHADE
        out[(x, y)] = c
    topy = min(y for (x, y) in out)
    topcells = [p for p in out if p[1] == topy]
    if len(topcells) <= 4:
        for p in topcells: del out[p]
    for y in range(GH):
        for x in range(GW):
            if (x, y) in out and ((x + 0.5 - 19.5) / 2.4) ** 2 + ((y + 0.5 - 15.5) / 1.5) ** 2 <= 1:
                out[(x, y)] = BLUSH
    return out
FACE = {(13, 16): BROWN, (14, 16): BROWN, (13, 17): BROWND, (14, 17): BROWND}
EYES_OPEN = {(10, 13): BROWN, (10, 14): BROWN, (17, 13): BROWN, (17, 14): BROWN}
EYES_SHUT = {(10, 14): BROWN, (17, 14): BROWN}
bodyA, bodyB = body_cells(0.0), body_cells(math.pi)

def cell_xy(i):
    w, r = divmod(i, 7)
    return OX + w * PITCH, OY + r * PITCH
def ghost_xy(i):
    x, y = cell_xy(i)
    return x + 6 - 14, y + 6 - 18

# ---------- title (5x7 pixel font, 2x) and dotted line ----------
GLYPHS = {
    "M": ["10001", "11011", "10101", "10101", "10001", "10001", "10001"],
    "y": ["00000", "00000", "10001", "10001", "01111", "00001", "01110"],
    "t": ["00100", "00100", "01110", "00100", "00100", "00100", "00010"],
    "r": ["00000", "00000", "10110", "11001", "10000", "10000", "10000"],
    "a": ["00000", "00000", "01110", "00001", "01111", "10001", "01111"],
    "i": ["00100", "00000", "01100", "00100", "00100", "00100", "01110"],
    "l": ["01100", "00100", "00100", "00100", "00100", "00100", "01110"],
    " ": ["00000"] * 7,
}
TITLE = "My trail"
TITLE_CELLS = {}
_tx = 0
for ch in TITLE:
    for gy, row in enumerate(GLYPHS[ch]):
        for gx, bit in enumerate(row):
            if bit == "1":
                for dx in (0, 1):
                    for dy in (0, 1):
                        TITLE_CELLS[(_tx + gx * 2 + dx, gy * 2 + dy)] = "#f5f5f5"
    _tx += 14
TITLE_W = _tx - 4
TITLE_X = (CW - TITLE_W) // 2
TITLE_Y = 12
TITLE_ABS = {(x + TITLE_X, y + TITLE_Y): c for (x, y), c in TITLE_CELLS.items()}
DOTS_Y = OY + 6 * PITCH + CELL + 10
dots_svg = "".join(
    f'<rect x="{x}" y="{DOTS_Y}" width="6" height="2" fill="#7d838a"/>'
    for x in range(OX, OX + 52 * PITCH + CELL - 6, 12))
title_svg = runs_of(TITLE_ABS)
MARK_S = 0.65
MARK_X = TITLE_X - 27
MARK_Y = 9
mark_svg = (f'<g transform="translate({MARK_X},{MARK_Y}) scale({MARK_S})">'
            f'{runs_of(bodyA)}{runs_of(FACE)}{runs_of(EYES_OPEN)}</g>')

# ---------- legend (bottom right): colour tile set -> leaf tile set ----------
LEGEND_Y = DOTS_Y + 16
ARROW2 = {}
_arrow_rows = ["....#......", "....##.....", "....###....", "###########",
               "....###....", "....##.....", "....#......"]
for gy, row in enumerate(_arrow_rows):
    for gx, bit in enumerate(row):
        if bit == "#":
            ARROW2[(gx, gy)] = "#c8ccd0"
LEGEND_SET_W = 4 * PITCH + CELL            # 5 tiles at grid pitch = 76
LEGEND_TOTAL = LEGEND_SET_W + 10 + 11 + 10 + LEGEND_SET_W
LEGEND_X = CW - OX - LEGEND_TOTAL
_leaf_x = LEGEND_X + LEGEND_SET_W + 10 + 11 + 10
TRAV_Y = LEGEND_Y + 6 - 18
TRAV_X0 = _leaf_x + 4 * PITCH + 6 - 14     # ghost over the rightmost leaf slot
TRAV_X1 = LEGEND_X + 6 - 14                # ghost over the leftmost colour tile
SPEED = (TRAV_X0 - TRAV_X1) / (TRAVERSE_END - DESC_END)
PASS_LEAF = [DESC_END + (TRAV_X0 - ((_leaf_x + j * PITCH) + 6 - 14)) / SPEED for j in range(5)]
PASS_COLOR = [DESC_END + (TRAV_X0 - ((LEGEND_X + j * PITCH) + 6 - 14)) / SPEED for j in range(5)]
RST = [0.15 * j for j in range(5)]
RST_A = 0.3
legend_parts = []
for j, lv in enumerate((0, 1, 2, 3, 4)):
    ex = LEGEND_X + j * PITCH
    inner = f'<rect width="12" height="12" rx="2" fill="none" stroke="#d0d7de"/>'
    inner += f'<rect class="cr{j}" width="12" height="12" rx="2" fill="{LEVEL_FILL[lv]}"/>'
    if lv > 0:
        inner += f'<use href="#lf{lv}" class="cl{j}"/>'
    legend_parts.append(f'<g transform="translate({ex},{LEGEND_Y})"><g class="cg{j}">{inner}</g></g>')
legend_parts.append(f'<g transform="translate({LEGEND_X + LEGEND_SET_W + 10},{LEGEND_Y + 2})">{runs_of(ARROW2)}</g>')
for j, lv in enumerate((0, 1, 2, 3, 4)):
    tx = _leaf_x + j * PITCH
    inner = f'<rect width="12" height="12" rx="2" fill="none" stroke="#d0d7de"/>'
    if lv > 0:
        inner += f'<circle class="sh{j}" cx="6" cy="6" r="11" fill="#ffd94d"/>'
        inner += f'<use href="#lf{lv}" class="sl{j}"/>'
    legend_parts.append(f'<g transform="translate({tx},{LEGEND_Y})">{inner}</g>')
legend_svg = '<g id="legend">' + "".join(legend_parts) + "</g>"

# ---------- CSS ----------
css = []
css.append(".halo{opacity:0;animation:haloA 88.1s linear infinite}")
css.append("@keyframes haloA{0%{opacity:0}0.8%{opacity:.55}2.2%{opacity:0}100%{opacity:0}}")
css.append(".flip{transform-box:fill-box;transform-origin:center;animation:flipA 88.1s linear infinite}")
css.append(f"@keyframes flipA{{0%{{transform:rotateX(0deg)}}{pct(FLIP_DUR / 2):.3f}%{{transform:rotateX(90deg)}}{pct(FLIP_DUR):.3f}%{{transform:rotateX(0deg)}}100%{{transform:rotateX(0deg)}}}}")
for i in range(len(DAYS)):
    v = VISIT[STEP_OF[i]]
    css.append(f".d{i}{{animation-delay:{v:.3f}s}}")
    css.append(f".f{i}{{animation-delay:{FLIP_T[i]:.3f}s}}")
    css.append(f".s{i}{{animation:sk{i} 88.1s linear infinite}}")
    if DAYS[i][1] > 0:
        css.append(f".l{i}{{opacity:0;transform-box:fill-box;transform-origin:center;animation:lk{i} 88.1s linear infinite}}")
for i, (d, lv) in enumerate(DAYS):
    swp = pct(FLIP_T[i] + FLIP_DUR / 2)
    pre = max(swp - 0.02, 0.0)
    v = VISIT[STEP_OF[i]]
    css.append(
        f"@keyframes sk{i}{{0%{{opacity:0}}{pre:.3f}%{{opacity:0}}{swp:.3f}%{{opacity:1}}"
        f"{pct(v + 0.6):.3f}%{{opacity:1}}{pct(v + 1.3):.3f}%{{opacity:0}}100%{{opacity:0}}}}")
    if lv > 0:
        css.append(
            f"@keyframes lk{i}{{0%{{opacity:1;transform:scale(1)}}{pre:.3f}%{{opacity:1;transform:scale(1)}}"
            f"{swp:.3f}%{{opacity:0;transform:scale(1)}}{pct(v + 0.8):.3f}%{{opacity:0;transform:scale(.5)}}"
            f"{pct(v + 1.35):.3f}%{{opacity:1;transform:scale(1.05)}}{pct(v + 1.6):.3f}%{{opacity:1;transform:scale(1)}}"
            f"100%{{opacity:1;transform:scale(1)}}}}")

for j, lv in enumerate((0, 1, 2, 3, 4)):
    r = RST[j]; p = PASS_COLOR[j]
    swp_r = pct(r + FLIP_DUR / 2); swp_p = pct(p + FLIP_DUR / 2)
    css.append(f".cg{j}{{transform-box:fill-box;transform-origin:center;animation:ck{j} 88.1s linear infinite}}")
    css.append(f"@keyframes ck{j}{{0%{{transform:rotateX(0deg)}}{pct(r):.3f}%{{transform:rotateX(0deg)}}{pct(r + 0.25):.3f}%{{transform:rotateX(90deg)}}{pct(r + 0.5):.3f}%{{transform:rotateX(0deg)}}{pct(p):.3f}%{{transform:rotateX(0deg)}}{pct(p + 0.25):.3f}%{{transform:rotateX(90deg)}}{pct(p + 0.5):.3f}%{{transform:rotateX(0deg)}}100%{{transform:rotateX(0deg)}}}}")
    css.append(f".cr{j}{{animation:crk{j} 88.1s linear infinite}}")
    css.append(f"@keyframes crk{j}{{0%{{opacity:0}}{max(swp_r - 0.02, 0):.3f}%{{opacity:0}}{swp_r:.3f}%{{opacity:1}}{max(swp_p - 0.02, 0):.3f}%{{opacity:1}}{swp_p:.3f}%{{opacity:0}}100%{{opacity:0}}}}")
    if lv > 0:
        css.append(f".cl{j}{{opacity:0;animation:clk{j} 88.1s linear infinite}}")
        css.append(f"@keyframes clk{j}{{0%{{opacity:1}}{max(swp_r - 0.02, 0):.3f}%{{opacity:1}}{swp_r:.3f}%{{opacity:0}}{max(swp_p - 0.02, 0):.3f}%{{opacity:0}}{swp_p:.3f}%{{opacity:1}}100%{{opacity:1}}}}")
for j, lv in enumerate((0, 1, 2, 3, 4)):
    if lv == 0: continue
    p = PASS_LEAF[j]
    css.append(f".sh{j}{{opacity:0;animation:shk{j} 88.1s linear infinite}}")
    css.append(f"@keyframes shk{j}{{0%{{opacity:0}}{pct(p):.3f}%{{opacity:0}}{pct(p + 0.2):.3f}%{{opacity:.55}}{pct(p + 0.7):.3f}%{{opacity:0}}100%{{opacity:0}}}}")
    css.append(f".sl{j}{{transform-box:fill-box;transform-origin:center;animation:slk{j} 88.1s linear infinite}}")
    if j == 1:
        css.append(f"@keyframes slk{j}{{0%{{opacity:0;transform:translateY(-12px) scale(.2)}}{pct(RST_A):.3f}%{{opacity:0;transform:rotateX(90deg)}}{pct(RST_A + 0.5):.3f}%{{opacity:1;transform:rotateX(0deg)}}{pct(p):.3f}%{{opacity:1;transform:translateY(0) scale(1)}}{pct(p + 0.6):.3f}%{{opacity:0;transform:translateY(-12px) scale(.2)}}100%{{opacity:0;transform:translateY(-12px) scale(.2)}}}}")
    else:
        css.append(f"@keyframes slk{j}{{0%{{transform:translateY(0)}}{pct(p):.3f}%{{transform:translateY(0)}}{pct(p + 0.25):.3f}%{{transform:translateY(-4px)}}{pct(p + 0.5):.3f}%{{transform:translateY(0)}}100%{{transform:translateY(0)}}}}")

# ghost path: reset, walk, glide, wait with '!', legend sweep, out
stops = []
gx0, gy0 = ghost_xy(ORDER[0])
stops.append(f"0%{{transform:translate({gx0 - 34}px,{gy0}px)}}")
stops.append(f"{pct(W0):.3f}%{{transform:translate({gx0 - 34}px,{gy0}px)}}")
for s, ci in enumerate(ORDER):
    gx, gy = ghost_xy(ci)
    stops.append(f"{pct(VISIT[s]):.3f}%{{transform:translate({gx}px,{gy}px)}}")
gxl, gyl = ghost_xy(ORDER[-1])
stops.append(f"{pct(GLIDE_END):.3f}%{{transform:translate({gxl + 24}px,{gyl}px)}}")
stops.append(f"{pct(WAIT_END):.3f}%{{transform:translate({gxl + 24}px,{gyl}px)}}")
stops.append(f"{pct(DESC_END):.3f}%{{transform:translate({TRAV_X0}px,{TRAV_Y}px)}}")
stops.append(f"{pct(TRAVERSE_END):.3f}%{{transform:translate({TRAV_X1}px,{TRAV_Y}px)}}")
stops.append(f"{pct(OUT_END):.3f}%{{transform:translate({TRAV_X1 - 24}px,{TRAV_Y + 8}px)}}")
stops.append(f"100%{{transform:translate({TRAV_X1 - 24}px,{TRAV_Y + 8}px)}}")
css.append(".gmove{animation:gpath 88.1s linear infinite,gfade 88.1s linear infinite}")
css.append("@keyframes gpath{" + "".join(stops) + "}")
css.append(f"@keyframes gfade{{0%{{opacity:0}}{pct(W0):.3f}%{{opacity:0}}{pct(W0 + 0.6):.3f}%{{opacity:1}}{pct(TRAVERSE_END):.3f}%{{opacity:1}}{pct(OUT_END):.3f}%{{opacity:0}}100%{{opacity:0}}}}")
css.append(".bang{opacity:0;transform-box:fill-box;transform-origin:50% 100%;animation:bangA 88.1s linear infinite}")
css.append(f"@keyframes bangA{{0%{{opacity:0;transform:scale(.5)}}{pct(BANG_ON):.3f}%{{opacity:0;transform:scale(.5)}}{pct(BANG_ON + 0.18):.3f}%{{opacity:1;transform:scale(1.15)}}{pct(BANG_ON + 0.36):.3f}%{{opacity:1;transform:scale(1)}}{pct(WAIT_END):.3f}%{{opacity:1;transform:scale(1)}}{pct(WAIT_END + 0.3):.3f}%{{opacity:0;transform:scale(1)}}100%{{opacity:0}}}}")
css.append(".gbob{animation:gbob 1.6s ease-in-out infinite alternate}")
css.append("@keyframes gbob{from{transform:translateY(0px)}to{transform:translateY(-2px)}}")
css.append(".hA{animation:ghem 3.2s steps(1,end) infinite}")
css.append(".hB{opacity:0;animation:ghem 3.2s steps(1,end) infinite;animation-delay:-1.6s}")
css.append("@keyframes ghem{0%{opacity:1}50%,100%{opacity:0}}")
css.append(".eO{animation:gblk 4.4s steps(1,end) infinite}")
css.append(".eC{opacity:0;animation:gblk2 4.4s steps(1,end) infinite}")
css.append("@keyframes gblk{0%,93%{opacity:1}94%,97%{opacity:0}98%,100%{opacity:1}}")
css.append("@keyframes gblk2{0%,93%{opacity:0}94%,97%{opacity:1}98%,100%{opacity:0}}")

defs = "".join(f'<g id="lf{lv}">{runs_of(LEAF_OF_LEVEL[lv])}</g>' for lv in range(1, 5))
cells_svg = []
for i, (d, lv) in enumerate(DAYS):
    x, y = cell_xy(i)
    cells_svg.append(
        f'<g transform="translate({x},{y})"><g class="flip f{i}">'
        f'<rect width="12" height="12" rx="2" fill="none" stroke="#d0d7de"/>'
        f'<circle class="halo d{i}" cx="6" cy="6" r="11" fill="#ffd94d"/>'
        f'<rect class="s{i}" width="12" height="12" rx="2" fill="{LEVEL_FILL[lv]}"/>'
        + (f'<use href="#lf{lv}" class="l{i}"/>' if lv > 0 else "") + '</g></g>')
BANG_CELLS = {}
for gy2, row in enumerate(["###", "###", "###", "###", "###", "...", "###"]):
    for gx2, bit in enumerate(row):
        if bit == "#":
            for dx in (0, 1):
                for dy in (0, 1):
                    BANG_CELLS[(11 + gx2 * 2 + dx, -17 + gy2 * 2 + dy)] = "#ffd94d"
bang_svg = f'<g class="bang">{runs_of(BANG_CELLS)}</g>'
ghost_svg = (f'<g class="gmove"><g class="gbob">'
             f'<g class="hA">{runs_of(bodyA)}</g><g class="hB">{runs_of(bodyB)}</g>'
             f'{runs_of(FACE)}<g class="eO">{runs_of(EYES_OPEN)}</g><g class="eC">{runs_of(EYES_SHUT)}</g>'
             f'</g>{bang_svg}</g>')
svg = (f'<svg xmlns="http://www.w3.org/2000/svg" width="{CW}" height="{CH}" viewBox="0 0 {CW} {CH}" '
       f'shape-rendering="crispEdges" role="img" aria-label="My trail: a ghost walking the contribution graph, turning days into fallen leaves">'
       f'<style>{"".join(css)}</style><defs>{defs}</defs>'
       f'<rect width="{CW}" height="{CH}" fill="#404040"/>{title_svg}{mark_svg}{dots_svg}'
       f'{"".join(cells_svg)}{legend_svg}{ghost_svg}</svg>')
path = os.path.join(ROOT, "ghost-contrib.svg")
open(path, "w").write(svg)
print("svg bytes:", len(svg))

