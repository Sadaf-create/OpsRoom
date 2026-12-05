"""SVG drawing of the service dependency board."""
from html import escape

from .model import EDGES, NODE, NODES, status

COLORS = {"ok": "#4CC38A", "warn": "#E8B14A", "bad": "#E5675A", "unknown": "#6B7C93"}
BW, BH = 176, 64


def draw_board(h: dict[str, float] | None, lang: str, layers: tuple[str, str, str], status_words: dict[str, str],
               guess: str | None = None, readings: dict[str, str] | None = None) -> str:
    """Return an SVG string. h=None means health is not yet known (Observe stage)."""
    known = h is not None
    parts = [
        '<svg viewBox="0 0 960 640" xmlns="http://www.w3.org/2000/svg" role="img" aria-label="Service dependency board" '
        'direction="ltr" style="direction:ltr;width:100%;height:auto;background:#0F1B2E;border-radius:12px;font-family:Tahoma,Arial,sans-serif">',
        '<defs><marker id="ah" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="6" markerHeight="6" orient="auto">'
        '<path d="M0 0L10 5L0 10z" fill="#4A6286"/></marker></defs>',
    ]
    lx, anchor = (948, "end") if lang == "ar" else (12, "start")
    for label, y in zip(layers, (40, 236, 470)):
        parts.append(f'<text x="{lx}" y="{y}" fill="#6F86A8" font-size="14" text-anchor="{anchor}" letter-spacing="1">{escape(label)}</text>')

    for a, b, wt, _ in EDGES:
        p, q = NODE[a], NODE[b]
        hot = known and h[b] < 0.8 and h[a] < 0.95
        style = (f'fill="none" stroke="{"#C27B4E" if hot else "#2F4566"}" stroke-width="{1 + wt * 2:.1f}" '
                 f'marker-end="url(#ah)" opacity="{0.95 if hot else 0.7}"')
        if p.y == q.y:
            # same row: curve around the boxes in between (below for the top row, above otherwise)
            s = 1 if p.kind == "space" else -1
            y1 = p.y + s * BH / 2
            y2 = q.y + s * (BH / 2 + 6)
            cy = p.y + s * (BH / 2 + 70)
            parts.append(f'<path d="M{p.x} {y1} Q{(p.x + q.x) / 2} {cy} {q.x} {y2}" {style}/>')
        else:
            parts.append(f'<line x1="{p.x}" y1="{p.y - BH / 2}" x2="{q.x}" y2="{q.y + BH / 2 + 6}" {style}/>')

    for n in NODES:
        st = status(h[n.id]) if known else "unknown"
        col = COLORS[st]
        sel = guess == n.id
        name = n.ar if lang == "ar" else n.en
        sub = f"{status_words[st]} · {round(h[n.id] * 100)}%" if known else (readings or {}).get(n.id, "")
        rtl_name = ' direction="rtl"' if lang == "ar" else ""
        rtl_sub = ' direction="rtl"' if lang == "ar" and known else ""
        parts.append(
            f'<g><rect x="{n.x - BW / 2}" y="{n.y - BH / 2}" width="{BW}" height="{BH}" rx="10" fill="#0B1524" '
            f'stroke="{"#D4AF5A" if sel else col}" stroke-width="{4 if sel else 2}"/>'
            f'<circle cx="{n.x - BW / 2 + 14}" cy="{n.y - BH / 2 + 15}" r="6" fill="{col}"/>'
            f'<text x="{n.x + 6}" y="{n.y - 6}" fill="#EEF2F7" font-size="13" font-weight="bold" text-anchor="middle"{rtl_name}>{escape(name)}</text>'
            f'<text x="{n.x}" y="{n.y + 18}" fill="#A9B7CA" font-size="12" text-anchor="middle"{rtl_sub}>{escape(sub)}</text></g>'
        )
    parts.append("</svg>")
    return "".join(parts)
