"""The Ops Room - critical services continuity exercise (Streamlit app).

Run locally:   python -m streamlit run app.py
All data is fictional and for training only.
"""
from __future__ import annotations

import time
from html import escape

import streamlit as st

from ops_room.board import COLORS, draw_board
from ops_room.i18n import TEXT
from ops_room.model import (
    ACTION, ACTIONS, MAX_ACTIONS, NODE, NODES, SCENARIOS, SERVICES,
    best_plans, continuity, first_degraded, health, risk_table, status,
)

st.set_page_config(page_title="The Ops Room", page_icon="🛰️", layout="wide")

# ---------------------------------------------------------------- state ----
DEFAULTS = {"lang": "en", "scenario": "gnss", "stage": 0, "guess": None, "t": 0, "acts": [],
            "board": [], "timer_left": 600.0, "timer_running": False, "timer_started": 0.0}
for k, v in DEFAULTS.items():
    st.session_state.setdefault(k, v)


def chosen_actions() -> set[str]:
    # kept outside widget state so the choice survives moving between stages
    return set(st.session_state.acts)


def clear_actions() -> None:
    st.session_state.acts = []


def toggle_action(aid: str) -> None:
    acts = set(st.session_state.acts)
    if st.session_state.get(f"cb_{aid}"):
        if len(acts) < MAX_ACTIONS:
            acts.add(aid)
    else:
        acts.discard(aid)
    st.session_state.acts = sorted(acts)


def reset_timer() -> None:
    st.session_state.timer_left = float(TEXT["en"]["stages"][st.session_state.stage][2] * 60)
    st.session_state.timer_running = False


def on_scenario() -> None:
    st.session_state.guess = None
    st.session_state.stage = 0
    st.session_state.t = 0
    clear_actions()
    reset_timer()


def on_stage() -> None:
    reset_timer()


# ------------------------------------------------------------ sidebar ----
with st.sidebar:
    st.radio("Language / اللغة", ["en", "ar"], key="lang", horizontal=True,
             format_func=lambda v: "English" if v == "en" else "العربية")
L = TEXT[st.session_state.lang]
AR = st.session_state.lang == "ar"
nm = (lambda nid: NODE[nid].ar) if AR else (lambda nid: NODE[nid].en)
an = (lambda aid: ACTION[aid]["ar"]) if AR else (lambda aid: ACTION[aid]["en"])
sc_name = (lambda k: SCENARIOS[k]["ar"]) if AR else (lambda k: SCENARIOS[k]["en"])

with st.sidebar:
    st.selectbox(L["scenario"], list(SCENARIOS), key="scenario", format_func=sc_name, on_change=on_scenario)
    st.caption(L["footer"])

# --------------------------------------------------------------- styles ----
st.markdown(
    f"""
<style>
.block-container {{padding-top: 1.6rem;}}
.ops-q {{border-{'right' if AR else 'left'}: 3px solid #D4AF5A; padding: 6px 14px; margin: 14px 0;}}
.ops-tbl {{width:100%; border-collapse:collapse; font-size:15px;}}
.ops-tbl th, .ops-tbl td {{padding:7px 6px; border-bottom:1px solid rgba(128,128,128,.3); text-align:{'right' if AR else 'left'}; vertical-align:top;}}
.ops-tbl th {{font-size:13px; opacity:.75;}}
.ops-tag {{display:inline-block; padding:2px 9px; border-radius:999px; font-size:13px; font-weight:600; color:#0B1524; white-space:nowrap;}}
.ops-bar {{height:10px; border-radius:6px; background:rgba(128,128,128,.2); overflow:hidden; margin:3px 0 10px;}}
.ops-bar i {{display:block; height:100%;}}
{'''[data-testid="stMarkdownContainer"], [data-testid="stHeading"], [data-testid="stCaptionContainer"],
[data-testid="stWidgetLabel"], [data-testid="stCheckbox"], [data-testid="stMetric"] {direction: rtl; text-align: right;}''' if AR else ''}
</style>
""",
    unsafe_allow_html=True,
)


def tag(st_key: str, word: str) -> str:
    return f'<span class="ops-tag" style="background:{COLORS[st_key]}">{escape(word)}</span>'


def table(head: list[str], rows: list[list[str]]) -> None:
    """rows contain HTML that is already escaped."""
    h = "".join(f"<th>{escape(x)}</th>" for x in head)
    b = "".join("<tr>" + "".join(f"<td>{c}</td>" for c in r) + "</tr>" for r in rows)
    st.markdown(f'<table class="ops-tbl"><thead><tr>{h}</tr></thead><tbody>{b}</tbody></table>', unsafe_allow_html=True)


def question(text: str) -> None:
    st.markdown(f'<div class="ops-q">{escape(text)}</div>', unsafe_allow_html=True)


# --------------------------------------------------------------- header ----
head_l, head_r = st.columns([3, 1.2])
with head_l:
    st.title(L["title"])
    st.caption(L["subtitle"])


def timer_view() -> None:
    s = st.session_state
    left = s.timer_left - (time.time() - s.timer_started) if s.timer_running else s.timer_left
    if left <= 0 and s.timer_running:
        s.timer_running, s.timer_left, left = False, 0.0, 0.0
    m, sec = divmod(int(max(0, left)), 60)
    color = "#E5675A" if left <= 60 else "inherit"
    st.markdown(f"<div style='font-size:38px;font-weight:700;color:{color};font-variant-numeric:tabular-nums'>{m}:{sec:02d}</div>",
                unsafe_allow_html=True)
    c1, c2 = st.columns(2)
    if c1.button(L["pause"] if s.timer_running else L["start"], use_container_width=True, key="tbtn"):
        if s.timer_running:
            s.timer_left = max(0.0, s.timer_left - (time.time() - s.timer_started))
            s.timer_running = False
        else:
            s.timer_started = time.time()
            s.timer_running = True
        st.rerun(scope="fragment") if hasattr(st, "fragment") else st.rerun()
    if c2.button(L["reset"], use_container_width=True, key="treset"):
        reset_timer()
        st.rerun(scope="fragment") if hasattr(st, "fragment") else st.rerun()


if hasattr(st, "fragment"):
    timer_view = st.fragment(run_every=1)(timer_view)

with head_r:
    st.caption(L["timer"])
    timer_view()

# --------------------------------------------------------------- stages ----
stage_labels = [f"{i + 1:02d} · {n} · {m}′" for i, (n, _d, m) in enumerate(L["stages"])]
st.radio(L["stage"], list(range(5)), key="stage", horizontal=True, format_func=lambda i: stage_labels[i],
         on_change=on_stage, label_visibility="collapsed")
stage = st.session_state.stage
scn = st.session_state.scenario
SC = SCENARIOS[scn]

# time shown on the board
if stage == 0:
    t = 0
elif stage == 1:
    t = st.session_state.t
else:
    t = 6

acts = chosen_actions()
if stage == 0:
    h_board = None
elif stage in (3, 4):
    h_board = health(scn, t, acts)
else:
    h_board = health(scn, t)

readings = {k: v[2] for k, v in SC["tele"].items()}
left, right = st.columns([1.35, 1], gap="large")

# ---------------------------------------------------------------- board ----
with left:
    st.subheader(L["board"])
    st.markdown(draw_board(h_board, st.session_state.lang, L["layers"], L["status"],
                           guess=st.session_state.guess if stage == 0 else None, readings=readings),
                unsafe_allow_html=True)
    st.caption(L["legend"])
    if stage == 1:
        st.slider(L["time"], 0, 12, key="t", format="T+%dh")
    else:
        st.slider(L["time"], 0, 12, value=t, format="T+%dh", disabled=True, key=f"t_fixed_{stage}")
    st.caption(L["fictional"])

# ---------------------------------------------------------------- panel ----
with right:
    if stage == 0:  # OBSERVE
        st.subheader(L["obs_h"])
        st.write(L["obs_p"])
        rows = []
        for n in NODES:
            ind_en, ind_ar, val, norm_en, norm_ar = SC["tele"][n.id]
            rows.append([escape(nm(n.id)), escape(ind_ar if AR else ind_en), f"<b>{escape(val)}</b>", escape(norm_ar if AR else norm_en)])
        table([L["col_system"], L["col_indicator"], L["col_reading"], L["col_normal"]], rows)
        opts = [None] + [n.id for n in NODES]
        st.selectbox(L["choose"], opts, key="guess", format_func=lambda v: L["none"] if v is None else nm(v))
        g = st.session_state.guess
        if g:
            (st.success if g in SC["root"] else st.warning)(L["correct"] if g in SC["root"] else L["wrong"])
        question(L["obs_q"])

    elif stage == 1:  # SIMULATE
        st.subheader(L["sim_h"])
        st.write(L["sim_p"].format(origin=" + ".join(nm(r) for r in SC["root"])))
        rows = [[escape(nm(n.id)), tag(status(h_board[n.id]), L["status"][status(h_board[n.id])]), f"{round(h_board[n.id] * 100)}%"]
                for n in NODES if n.kind != "space"]
        table([L["col_service"], f'{L["col_status"]} (T+{t}h)', L["col_health"]], rows)
        question(L["sim_q"])

    elif stage == 2:  # ASSESS
        st.subheader(L["as_h"])
        st.write(L["as_p"])
        rows = []
        for r in risk_table(scn):
            lvl_color = {"high": "bad", "medium": "warn", "low": "ok"}[r["level"]]
            rows.append([escape(nm(r["id"])), f"<b>{r['risk']}</b>", tag(lvl_color, L["levels"][r["level"]]),
                         escape(L["driver"].format(d=nm(r["driver"]), w=r["weight"], b=r["backup"]))])
        table([L["col_service"], L["col_risk"], L["col_level"], L["col_driver"]], rows)
        question(L["as_q"])

    elif stage == 3:  # DECIDE
        st.subheader(L["de_h"])
        st.write(L["de_p"])
        c1, c2 = st.columns(2)
        c1.metric(L["without"], continuity(health(scn, 6)))
        c2.metric(L["with"], continuity(health(scn, 6, acts)),
                  delta=continuity(health(scn, 6, acts)) - continuity(health(scn, 6)))
        full = len(acts) >= MAX_ACTIONS
        for a in ACTIONS:
            key, on = f"cb_{a['id']}", a["id"] in acts
            st.session_state[key] = on
            st.checkbox(an(a["id"]), key=key, disabled=full and not on, on_change=toggle_action, args=(a["id"],),
                        help=a["d_ar"] if AR else a["d_en"])
        if full:
            st.caption(L["max_note"])
        question(L["de_q"])

    else:  # CONTINUE
        st.subheader(L["co_h"])
        hb, ha = health(scn, 6), health(scn, 6, acts)
        c1, c2 = st.columns(2)
        c1.metric(L["co_none"], continuity(hb))
        c2.metric(L["co_plan"], continuity(ha), delta=continuity(ha) - continuity(hb))
        bars = []
        for n in SERVICES:
            b, a = round(hb[n.id] * 100), round(ha[n.id] * 100)
            bars.append(f"<div style='display:flex;justify-content:space-between'><span>{escape(nm(n.id))}</span><span style='opacity:.7'>{b}% → {a}%</span></div>"
                        f"<div class='ops-bar'><i style='width:{a}%;background:{COLORS[status(ha[n.id])]}'></i></div>")
        st.markdown("".join(bars), unsafe_allow_html=True)
        with st.form("add_team", clear_on_submit=True):
            team = st.text_input(L["team"])
            if st.form_submit_button(L["add"]) and team.strip():
                st.session_state.board.append({"team": team.strip(), "scenario": scn, "score": continuity(ha), "actions": sorted(acts)})
        if st.session_state.board:
            st.markdown(f"**{L['scoreboard']}**")
            rows = [[escape(r["team"]), escape(sc_name(r["scenario"]).split(":")[0]), f"<b>{r['score']}</b>", escape("، ".join(an(x) for x in r["actions"]) if AR else ", ".join(an(x) for x in r["actions"]))]
                    for r in sorted(st.session_state.board, key=lambda r: -r["score"])]
            table([L["col_team"], L["col_scenario"], L["col_score"], L["col_actions"]], rows)
            if st.button(L["clear_board"]):
                st.session_state.board = []
                st.rerun()
        question(L["co_q"])

# ------------------------------------------------------- facilitator key ----
with st.sidebar:
    with st.expander(L["fac"]):
        st.markdown(f"**{L['fac_origin']}:** " + " + ".join(nm(r) for r in SC["root"]))
        st.markdown(f"**{L['fac_base']}:** {continuity(health(scn, 6))}")
        st.markdown(f"**{L['fac_first']}:**")
        fd = first_degraded(scn)
        st.markdown("\n".join(f"- {nm(k)}: T+{v}" for k, v in sorted(fd.items(), key=lambda kv: kv[1]) if NODE[k].kind == "svc"))
        st.markdown(f"**{L['fac_best']}:**")
        st.markdown("\n".join(f"- {s}: " + " + ".join(an(x) for x in combo) for s, combo in best_plans(scn)))
