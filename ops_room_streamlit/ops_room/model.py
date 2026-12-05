"""Ops Room simulation model.

Pure Python, no Streamlit imports, so it can be tested on its own.
All data is fictional and for training exercises only.
"""
from __future__ import annotations

from dataclasses import dataclass
from itertools import combinations

# --------------------------------------------------------------------------
# Network: nodes (systems) and dependencies
# --------------------------------------------------------------------------


@dataclass(frozen=True)
class Node:
    id: str
    en: str
    ar: str
    x: int
    y: int
    kind: str  # "space" | "infra" | "svc"
    crit: int  # criticality 1-5 (used for services)


NODES: list[Node] = [
    Node("gnss", "GNSS timing & nav.", "الملاحة والتوقيت الفضائي", 180, 90, "space", 4),
    Node("satcom", "SATCOM links", "الاتصالات الفضائية", 480, 90, "space", 4),
    Node("gs", "Ground station", "المحطة الأرضية", 780, 90, "space", 3),
    Node("power", "Power grid control", "التحكم بالشبكة الكهربائية", 120, 300, "infra", 5),
    Node("telecom", "Mobile network", "شبكة الاتصالات المتنقلة", 400, 300, "infra", 5),
    Node("data", "Gov. data centre", "مركز البيانات الحكومي", 700, 300, "infra", 4),
    Node("dispatch", "Emergency dispatch", "غرفة البلاغات الطارئة", 90, 540, "svc", 5),
    Node("field", "Field patrol units", "الدوريات الميدانية", 280, 540, "svc", 5),
    Node("hospital", "Hospital emergency", "طوارئ المستشفيات", 470, 540, "svc", 5),
    Node("traffic", "Traffic control", "التحكم المروري", 660, 540, "svc", 3),
    Node("alerts", "Public alerts", "التنبيهات العامة", 850, 540, "svc", 4),
]
NODE = {n.id: n for n in NODES}
SERVICES = [n for n in NODES if n.kind == "svc"]

# (dependent, provider, weight = how much it hurts, backup hours before it bites)
EDGES: list[tuple[str, str, float, int]] = [
    ("satcom", "gs", 0.9, 0), ("telecom", "gnss", 0.6, 4), ("power", "gnss", 0.4, 6),
    ("data", "power", 0.8, 2), ("telecom", "power", 0.7, 3),
    ("dispatch", "telecom", 0.8, 0), ("dispatch", "power", 0.6, 2), ("dispatch", "gnss", 0.5, 1), ("dispatch", "data", 0.5, 1),
    ("field", "satcom", 0.6, 0), ("field", "gnss", 0.7, 1), ("field", "telecom", 0.6, 0),
    ("hospital", "power", 0.9, 3), ("hospital", "telecom", 0.5, 1), ("hospital", "data", 0.4, 2),
    ("traffic", "gnss", 0.6, 1), ("traffic", "telecom", 0.5, 0), ("traffic", "power", 0.6, 1),
    ("alerts", "telecom", 0.8, 0), ("alerts", "data", 0.5, 1), ("alerts", "satcom", 0.3, 0),
]

# Order in which health is computed (providers before dependents)
ORDER = ["gnss", "gs", "satcom", "power", "data", "telecom", "dispatch", "field", "hospital", "traffic", "alerts"]

# --------------------------------------------------------------------------
# Scenarios
# --------------------------------------------------------------------------
# root: node -> forced health; info: disinformation pressure (0-1)
# tele: node -> (indicator EN, indicator AR, reading, normal EN, normal AR)

SCENARIOS: dict[str, dict] = {
    "gnss": {
        "en": "Orbital disruption: GNSS timing degraded",
        "ar": "اضطراب مداري: تراجع إشارات التوقيت الفضائي",
        "root": {"gnss": 0.15}, "info": 0.0,
        "tele": {
            "gnss": ("Timing offset", "انحراف التوقيت", "+940 ns", "normal < 50 ns", "الطبيعي أقل من 50 ns"),
            "satcom": ("Packet loss", "فقد الحزم", "0.4 %", "normal < 1 %", "الطبيعي أقل من 1 %"),
            "gs": ("Link status", "حالة الوصلة", "Nominal", "", ""),
            "power": ("Phase sync alarms", "إنذارات تزامن الطور", "3 / hour", "normal 0–1", "الطبيعي 0–1"),
            "telecom": ("Handover failures", "فشل التسليم بين الأبراج", "2.1 %", "normal < 2 %", "الطبيعي أقل من 2 %"),
            "data": ("CPU load", "حمل المعالج", "61 %", "normal < 75 %", "الطبيعي أقل من 75 %"),
            "dispatch": ("Location fixes", "تحديد مواقع البلاغات", "92 %", "normal > 98 %", "الطبيعي أعلى من 98 %"),
            "field": ("GPS fix age", "عمر إشارة GPS", "38 s", "normal < 5 s", "الطبيعي أقل من 5 ث"),
            "hospital": ("Queue time", "زمن الانتظار", "11 min", "normal < 15", "الطبيعي أقل من 15"),
            "traffic": ("Signal clock drift", "انحراف ساعة الإشارات", "1.2 s", "normal < 0.5 s", "الطبيعي أقل من 0.5 ث"),
            "alerts": ("Delivery rate", "نسبة التوصيل", "99 %", "normal > 98 %", "الطبيعي أعلى من 98 %"),
        },
    },
    "gs": {
        "en": "Cyber incident at a satellite ground station",
        "ar": "حادث سيبراني في محطة أرضية للأقمار",
        "root": {"gs": 0.10}, "info": 0.0,
        "tele": {
            "gnss": ("Timing offset", "انحراف التوقيت", "+12 ns", "normal < 50 ns", "الطبيعي أقل من 50 ns"),
            "satcom": ("Packet loss", "فقد الحزم", "48 %", "normal < 1 %", "الطبيعي أقل من 1 %"),
            "gs": ("Auth failures", "محاولات دخول فاشلة", "1,240 / min", "normal < 5", "الطبيعي أقل من 5"),
            "power": ("Phase sync alarms", "إنذارات تزامن الطور", "0 / hour", "normal 0–1", "الطبيعي 0–1"),
            "telecom": ("Handover failures", "فشل التسليم بين الأبراج", "1.6 %", "normal < 2 %", "الطبيعي أقل من 2 %"),
            "data": ("Outbound traffic", "حركة البيانات الصادرة", "+310 %", "baseline 100 %", "الأساس 100 %"),
            "dispatch": ("Location fixes", "تحديد مواقع البلاغات", "99 %", "normal > 98 %", "الطبيعي أعلى من 98 %"),
            "field": ("Radio relay errors", "أخطاء ترحيل الاتصال", "27 %", "normal < 2 %", "الطبيعي أقل من 2 %"),
            "hospital": ("Queue time", "زمن الانتظار", "9 min", "normal < 15", "الطبيعي أقل من 15"),
            "traffic": ("Signal clock drift", "انحراف ساعة الإشارات", "0.1 s", "normal < 0.5 s", "الطبيعي أقل من 0.5 ث"),
            "alerts": ("Delivery rate", "نسبة التوصيل", "97 %", "normal > 98 %", "الطبيعي أعلى من 98 %"),
        },
    },
    "compound": {
        "en": "Compound 2035: orbital + cyber + disinformation",
        "ar": "سيناريو مركّب 2035: مداري وسيبراني وتضليل",
        "root": {"gnss": 0.30, "data": 0.35}, "info": 0.35,
        "tele": {
            "gnss": ("Timing offset", "انحراف التوقيت", "+410 ns", "normal < 50 ns", "الطبيعي أقل من 50 ns"),
            "satcom": ("Packet loss", "فقد الحزم", "3.2 %", "normal < 1 %", "الطبيعي أقل من 1 %"),
            "gs": ("Link status", "حالة الوصلة", "Nominal", "", ""),
            "power": ("Phase sync alarms", "إنذارات تزامن الطور", "2 / hour", "normal 0–1", "الطبيعي 0–1"),
            "telecom": ("Handover failures", "فشل التسليم بين الأبراج", "3.4 %", "normal < 2 %", "الطبيعي أقل من 2 %"),
            "data": ("Ransomware alerts", "تنبيهات برمجيات الفدية", "17", "normal 0", "الطبيعي 0"),
            "dispatch": ("Call volume", "حجم المكالمات", "+260 %", "baseline 100 %", "الأساس 100 %"),
            "field": ("GPS fix age", "عمر إشارة GPS", "21 s", "normal < 5 s", "الطبيعي أقل من 5 ث"),
            "hospital": ("Queue time", "زمن الانتظار", "24 min", "normal < 15", "الطبيعي أقل من 15"),
            "traffic": ("Signal clock drift", "انحراف ساعة الإشارات", "0.8 s", "normal < 0.5 s", "الطبيعي أقل من 0.5 ث"),
            "alerts": ("Fake-alert reports", "بلاغات تنبيهات مزيفة", "430", "normal 0", "الطبيعي 0"),
        },
    },
}

# --------------------------------------------------------------------------
# Response actions
# --------------------------------------------------------------------------
# fx: list of (dependent, provider, factor) that multiplies the edge weight
# root: node -> health restored from T+2h; info: disinformation reduction

ACTIONS: list[dict] = [
    {"id": "ptp", "en": "Switch to terrestrial timing backup", "ar": "التحول إلى مصدر توقيت أرضي احتياطي",
     "d_en": "Fibre-based time for telecom and grid; cuts their GNSS dependence by 80 %.",
     "d_ar": "توقيت عبر الألياف للاتصالات والكهرباء؛ يخفض اعتمادهما على GNSS بنسبة 80 %.",
     "fx": [("telecom", "gnss", 0.2), ("power", "gnss", 0.2)]},
    {"id": "radio", "en": "Activate VHF/HF radio net for field units", "ar": "تفعيل شبكة الاتصال اللاسلكي للدوريات",
     "d_en": "Field units no longer rely on SATCOM or mobile for voice.",
     "d_ar": "لا تعتمد الدوريات على الاتصالات الفضائية أو المتنقلة في الاتصال الصوتي.",
     "fx": [("field", "satcom", 0.2), ("field", "telecom", 0.3)]},
    {"id": "manual", "en": "Manual dispatch with paper maps", "ar": "تشغيل البلاغات يدويًا بالخرائط الورقية",
     "d_en": "Dispatch and patrols keep working without location fixes or the data centre.",
     "d_ar": "تستمر البلاغات والدوريات دون تحديد المواقع أو مركز البيانات.",
     "fx": [("dispatch", "gnss", 0.15), ("dispatch", "data", 0.2), ("traffic", "gnss", 0.4), ("field", "gnss", 0.5)]},
    {"id": "power", "en": "Extend generator and UPS cover", "ar": "تمديد تشغيل المولدات وأنظمة الطاقة الاحتياطية",
     "d_en": "Hospitals, dispatch and the data centre ride through grid instability.",
     "d_ar": "تتجاوز المستشفيات والبلاغات ومركز البيانات عدم استقرار الشبكة.",
     "fx": [("hospital", "power", 0.3), ("dispatch", "power", 0.3), ("data", "power", 0.3)]},
    {"id": "isolate", "en": "Isolate the ground station, fail over to backup site", "ar": "عزل المحطة الأرضية والتحويل إلى الموقع البديل",
     "d_en": "Contains the intrusion; SATCOM recovers through the backup site.",
     "d_ar": "احتواء الاختراق؛ تتعافى الاتصالات الفضائية عبر الموقع البديل.",
     "fx": [("satcom", "gs", 0.25)]},
    {"id": "ir", "en": "Contain the data-centre incident, restore from backup", "ar": "احتواء حادث مركز البيانات والاستعادة من النسخ الاحتياطية",
     "d_en": "Restores government data services within hours.",
     "d_ar": "استعادة خدمات البيانات الحكومية خلال ساعات.",
     "fx": [], "root": {"data": 0.75}},
    {"id": "comms", "en": "Verified public statement on several channels", "ar": "بيان رسمي موثّق عبر قنوات متعددة",
     "d_en": "Counters disinformation and lowers panic calls to dispatch.",
     "d_ar": "يواجه التضليل ويقلل مكالمات الذعر إلى غرفة البلاغات.",
     "fx": [("alerts", "telecom", 0.5)], "info": 0.25},
]
ACTION = {a["id"]: a for a in ACTIONS}
MAX_ACTIONS = 3

# --------------------------------------------------------------------------
# Model
# --------------------------------------------------------------------------


def jsround(x: float) -> int:
    """Round half up (matches the web simulator and the facilitator key)."""
    import math
    return int(math.floor(x + 0.5))


def _clamp(v: float, lo: float = 0.0, hi: float = 1.0) -> float:
    return max(lo, min(hi, v))


def health(scenario: str, t: int, actions: set[str] | frozenset[str] = frozenset()) -> dict[str, float]:
    """Health (0-1) of every node at T+t hours, given the chosen actions."""
    sc = SCENARIOS[scenario]
    w = {(a, b): wt for a, b, wt, _ in EDGES}
    root = dict(sc["root"])

    for aid in actions:
        a = ACTION[aid]
        for x, y, f in a["fx"]:
            w[(x, y)] *= f
        for k, v in a.get("root", {}).items():
            if k in root and t >= 2:
                root[k] = max(root[k], v)
    if "isolate" in actions and "gs" in root and t >= 1:
        root["gs"] = max(root["gs"], 0.7)

    h: dict[str, float] = {}
    for _ in range(2):
        for nid in ORDER:
            deg = 0.0
            for a, b, _wt, backup in EDGES:
                if a != nid:
                    continue
                hb = h.get(b, 1.0)
                ramp = _clamp((t - backup + 1) / 2)
                deg = max(deg, w[(a, b)] * (1 - hb) * ramp)
            v = 1 - deg
            if nid in root:
                v = min(v, root[nid])
            h[nid] = v

    info = sc["info"]
    for aid in actions:
        info = max(0.0, info - ACTION[aid].get("info", 0.0))
    if info > 0 and t >= 1:
        h["alerts"] = min(h["alerts"], 1 - info * 1.6)
        h["dispatch"] = min(h["dispatch"], 1 - info * 0.9)

    return {k: _clamp(v) for k, v in h.items()}


def status(v: float) -> str:
    """'ok' | 'warn' | 'bad'"""
    return "ok" if v >= 0.8 else "warn" if v >= 0.5 else "bad"


def continuity(h: dict[str, float]) -> int:
    """Criticality-weighted average health of public services, 0-100."""
    num = sum(n.crit * h[n.id] for n in SERVICES)
    den = sum(n.crit for n in SERVICES)
    return jsround(100 * num / den)


def risk_table(scenario: str, t: int = 6) -> list[dict]:
    """Risk per public service at T+t with no action, highest first."""
    h = health(scenario, t)
    w = {(a, b): wt for a, b, wt, _ in EDGES}
    rows = []
    for n in SERVICES:
        deps = [(b, w[(a, b)], bk, h[b]) for a, b, _wt, bk in EDGES if a == n.id]
        deps.sort(key=lambda d: d[1] * (1 - d[3]), reverse=True)
        risk = jsround(n.crit * (1 - h[n.id]) * 20)
        level = "high" if risk >= 40 else "medium" if risk >= 20 else "low"
        rows.append({"id": n.id, "risk": risk, "level": level, "driver": deps[0][0], "weight": deps[0][1], "backup": deps[0][2]})
    rows.sort(key=lambda r: r["risk"], reverse=True)
    return rows


def first_degraded(scenario: str, horizon: int = 12) -> dict[str, int]:
    """Hour at which each node first leaves the 'ok' state (no action)."""
    out: dict[str, int] = {}
    for t in range(horizon + 1):
        for k, v in health(scenario, t).items():
            if k not in out and status(v) != "ok":
                out[k] = t
    return out


def best_plans(scenario: str, top: int = 3) -> list[tuple[int, tuple[str, ...]]]:
    """Best combinations of up to MAX_ACTIONS actions by continuity at T+6."""
    res = [(continuity(health(scenario, 6, set(c))), c) for c in combinations([a["id"] for a in ACTIONS], MAX_ACTIONS)]
    res.sort(key=lambda r: (-r[0], r[1]))
    return res[:top]
