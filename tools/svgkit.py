"""Tiny SVG helper used to draw the architecture diagrams in diagrams/ (python3 tools/make_diagrams.py)."""
from xml.sax.saxutils import escape

COL = {  # fill, stroke  (AWS-like categories, soft colours)
    "compute": ("#fff4e5", "#e07b00"), "network": ("#f1ecfb", "#7c4dbd"), "storage": ("#eaf6ec", "#2e8b3d"),
    "database": ("#e9f0fd", "#2f5bd3"), "integration": ("#fdebf3", "#c2185b"), "security": ("#fdecec", "#c62828"),
    "mgmt": ("#e8f6f8", "#00838f"), "user": ("#f3f4f6", "#4b5563"), "devops": ("#eef2ff", "#3949ab"),
}


class Svg:
    def __init__(self, w, h, title=None):
        self.w, self.h, self.parts = w, h, []
        if title:
            self.text(24, 38, title, size=22, weight=700)

    def text(self, x, y, s, size=13, weight=400, anchor="start", color="#1d2433", italic=False):
        st = ' font-style="italic"' if italic else ""
        self.parts.append(f'<text x="{x}" y="{y}" font-size="{size}" font-weight="{weight}" text-anchor="{anchor}" '
                          f'fill="{color}"{st}>{escape(s)}</text>')

    def group(self, x, y, w, h, label, color="#6b7280", dash="6 4", fill="none", size=13):
        self.parts.append(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="10" fill="{fill}" stroke="{color}" '
                          f'stroke-width="1.6" stroke-dasharray="{dash}"/>')
        self.text(x + 10, y + 19, label, size=size, weight=600, color=color)

    def node(self, x, y, w, h, title, sub="", cat="compute", num=None):
        fill, stroke = COL[cat]
        self.parts.append(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="8" fill="{fill}" stroke="{stroke}" stroke-width="2"/>')
        lines = sub.split("\n") if sub else []
        top = y + h / 2 - (len(lines) * 8) + 4
        self.text(x + w / 2, top, title, size=14, weight=700, anchor="middle", color="#111827")
        for i, ln in enumerate(lines):
            self.text(x + w / 2, top + 17 + i * 15, ln, size=11.5, anchor="middle", color="#374151")
        if num is not None:
            self.badge(x - 9, y - 9, num)   # on the corner, never over the title
        return (x, y, w, h)

    def badge(self, x, y, num):
        self.parts.append(f'<circle cx="{x + 9}" cy="{y + 9}" r="10" fill="#1d2433"/>')
        self.text(x + 9, y + 13.5, str(num), size=11.5, weight=700, anchor="middle", color="#ffffff")

    def arrow(self, pts, label=None, color="#374151", dash=None, lx=None, ly=None, both=False):
        d = "M " + " L ".join(f"{px} {py}" for px, py in pts)
        da = f' stroke-dasharray="{dash}"' if dash else ""
        ms = ' marker-start="url(#ah)"' if both else ""
        self.parts.append(f'<path d="{d}" fill="none" stroke="{color}" stroke-width="1.8"{da} marker-end="url(#ah)"{ms}/>')
        if label:
            if lx is None:
                (x1, y1), (x2, y2) = pts[len(pts) // 2 - 1], pts[len(pts) // 2]
                lx, ly = (x1 + x2) / 2, (y1 + y2) / 2 - 6
            w = 7 * len(label) + 10
            self.parts.append(f'<rect x="{lx - w / 2}" y="{ly - 13}" width="{w}" height="18" rx="4" fill="#ffffff" opacity="0.92"/>')
            self.text(lx, ly, label, size=11.5, anchor="middle", color="#374151")

    def legend(self, x, y, w, items, title="Why each component is there", line_h=17, wrap=None):
        wrap = wrap or int(w / 7.4)
        lines = []
        for num, txt in items:
            words, cur, first = txt.split(), "", True
            for wd in words:
                if len(cur) + len(wd) + 1 > wrap:
                    lines.append((num if first else None, cur)); cur, first = wd, False
                else:
                    cur = (cur + " " + wd).strip()
            lines.append((num if first else None, cur))
            lines.append((None, ""))
        h = 40 + len(lines) * line_h
        self.parts.append(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="10" fill="#fafafa" stroke="#d1d5db"/>')
        self.text(x + 14, y + 26, title, size=15, weight=700)
        cy = y + 50
        for num, ln in lines:
            if num is not None:
                self.badge(x + 10, cy - 13, num)
            self.text(x + 38, cy, ln, size=12)
            cy += line_h
        return h

    def save(self, path):
        head = (f'<svg xmlns="http://www.w3.org/2000/svg" width="{self.w}" height="{self.h}" viewBox="0 0 {self.w} {self.h}" '
                f'font-family="DejaVu Sans, Arial, sans-serif"><defs><marker id="ah" viewBox="0 0 10 10" refX="9" refY="5" '
                f'markerWidth="8" markerHeight="8" orient="auto-start-reverse"><path d="M0,0 L10,5 L0,10 z" fill="#374151"/>'
                f'</marker></defs><rect width="100%" height="100%" fill="#ffffff"/>')
        open(path, "w").write(head + "\n".join(self.parts) + "</svg>")
