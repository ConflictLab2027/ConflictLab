"""Plain SVG figures with direct labels, usable offline and in print."""
from html import escape

from .metrics import DETECTORS, ARMS

NAMES = {"git":"Git textual", "ast":"AST", "slm_only":"SLM only", "ast_assisted":"AST-assisted"}
COLORS = ("#325895", "#007965")


def pct(value):
    return f"{100*value:.1f}%" if value is not None else "N/A"


def chart(title, groups, methods, note):
    height = 118 + 78*len(groups)
    out = [f'<svg xmlns="http://www.w3.org/2000/svg" width="760" height="{height}" '
           f'viewBox="0 0 760 {height}" role="img" aria-label="{escape(title)}">',
           f'<title>{escape(title)}</title><rect width="100%" height="100%" fill="#fff"/>',
           '<g font-family="Arial, sans-serif" font-size="15" fill="#192d46">',
           f'<text x="18" y="30" font-size="20" font-weight="bold">{escape(title)}</text>']
    for i, m in enumerate(methods):
        x = 200+i*178
        out.append(f'<rect x="{x}" y="46" width="15" height="12" fill="{COLORS[i]}"/>'
                   f'<text x="{x+22}" y="58">{NAMES[m]}</text>')
    for j, (group, values) in enumerate(groups):
        y = 77+j*78
        out.append(f'<text x="18" y="{y+27}">{escape(group)}</text>')
        for i, value in enumerate(values):
            top = y+i*25
            out.append(f'<rect x="200" y="{top}" width="460" height="18" fill="#edf1f5"/>')
            if value is not None:
                out.append(f'<rect x="200" y="{top}" width="{460*value:.3f}" height="18" fill="{COLORS[i]}"/>')
            out.append(f'<text x="738" y="{top+15}" text-anchor="end">{pct(value)}</text>')
    out.append(f'<text x="18" y="{height-17}" font-size="13">{escape(note)}</text></g></svg>')
    return "".join(out)


def figures(summary):
    scores = summary["detection"]
    groups = [(name.upper() if name=="f1" else name.title(), [scores[m][name] for m in DETECTORS])
              for name in ("precision", "recall", "f1", "accuracy")]
    categories = [(family.replace("_"," ").capitalize(),
                   [data["detection"][m]["accuracy"] for m in DETECTORS])
                  for family, data in summary["families"].items()]
    methods = summary["resolution"]
    arms = [(title, [methods[m][key] for m in ARMS]) for title, key in
            (("Reference AST", "static_rate"), ("Resolution success", "success_rate"),
             ("Tests passed", "test_pass_rate"), ("Both tasks", "both"))]
    return {"detection.svg": chart("Detection on frozen pilot cases", groups, DETECTORS,
                                   "One decision per case. AI-reviewed labels. Human verification pending."),
            "families.svg": chart("Accuracy by scenario family", categories, DETECTORS,
                                  "Synthetic Python cases. Repeated observations are counted once."),
            "resolution.svg": chart("Resolution outcomes", arms, ARMS,
                                    "Structural matches are separate from behavioral checks. N/A means unmeasured.")}
