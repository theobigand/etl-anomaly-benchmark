"""Authoring kit for the defence deck ('Signal Poster'). Pure string builders; no external resources.

Step vocabulary (read by engine/engine.js):
  data-s=k   element appears at step k        data-u=k   element is hidden again from step k (transient layer)
  data-tr    "k:x,y;k:x,y" translate track     data-hl=k  class 'on' from step k (CSS highlight)
  data-txt   "k:text;k:text" text swap         a-<kind>   entrance motion: rise left right pop gy gx draw fade
"""
import html, math

W, H = 1600, 900
ROLES = ("data", "fault", "ok", "alt", "fg")


def esc(s):
    return html.escape(str(s), quote=False)


def _attrs(k=None, a="rise", u=None, d=0, tr=None, extra="", cls=""):
    c = "st " if (k is not None or u is not None) else ""
    out = f'class="{c}a-{a} {cls}"'.replace("  ", " ")
    if k is not None:
        out += f' data-s="{k}"'
    if u is not None:
        out += f' data-u="{u}"'
    if d:
        out += f' style="transition-delay:{d}ms"'
    return out + (" " + extra if extra else "")


def G(inner, k=None, a="rise", u=None, d=0, extra="", cls=""):
    """SVG group that appears at step k."""
    if k is None and u is None:
        return f"<g {extra}>{inner}</g>" if extra else inner
    return f"<g {_attrs(k, a, u, d, extra=extra, cls=cls)}>{inner}</g>"


def D(inner, k=None, a="rise", u=None, d=0, style="", cls="", extra=""):
    """HTML block (absolutely positioned via style) that appears at step k."""
    at = _attrs(k, a, u, d, extra=extra, cls=cls)
    if style:
        if 'style="' in at:
            at = at.replace('style="', f'style="{style};')
        else:
            at += f' style="{style}"'
    return f"<div {at}>{inner}</div>"


def T(x, y, s, size=26, cls="", anchor="start", w=None, extra=""):
    a = f' text-anchor="{anchor}"' if anchor != "start" else ""
    wt = f' font-weight="{w}"' if w else ""
    return f'<text x="{x}" y="{y}" font-size="{size}" class="{cls}"{a}{wt} {extra}>{esc(s)}</text>'


def TL(x, y, lines, size=26, lh=None, cls="", anchor="start", w=None):
    lh = lh or round(size * 1.3)
    return "".join(T(x, y + i * lh, s, size, cls, anchor, w) for i, s in enumerate(lines))


def shape(kind, x, y, r, role="data", hollow=False, extra=""):
    """Category glyphs. Shape plus label carry identity; colour is redundant."""
    st = (f'class="k s-{role} f-none" ' if hollow else f'class="f-{role}" ') + extra
    if kind == "c":
        return f'<circle cx="{x}" cy="{y}" r="{r}" {st}/>'
    if kind == "s":
        return f'<rect x="{x-r}" y="{y-r}" width="{2*r}" height="{2*r}" {st}/>'
    if kind == "t":
        return f'<path d="M{x} {y-r*1.2:.1f}L{x+r*1.2:.1f} {y+r*.9:.1f}L{x-r*1.2:.1f} {y+r*.9:.1f}Z" {st}/>'
    if kind == "d":
        return f'<path d="M{x} {y-r*1.3:.1f}L{x+r*1.3:.1f} {y}L{x} {y+r*1.3:.1f}L{x-r*1.3:.1f} {y}Z" {st}/>'
    pts = " ".join(f"{x+r*1.15*math.cos(math.pi/3*i):.1f},{y+r*1.15*math.sin(math.pi/3*i):.1f}" for i in range(6))
    return f'<polygon points="{pts}" {st}/>'


def cross(x, y, r, role="bg", sw=4):
    return (f'<path d="M{x-r} {y-r}L{x+r} {y+r}M{x+r} {y-r}L{x-r} {y+r}" class="k" '
            f'style="stroke:var(--{ "bg" if role=="bg" else role});stroke-width:{sw}"/>')


def rect(x, y, w, h, role="data", hollow=False, rx=0, extra="", dash=False, sw=4):
    c = f"k s-{role} f-none" if hollow else f"f-{role}"
    if dash:
        c += " dash"
    st = f' style="stroke-width:{sw}"' if hollow else ""
    return f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{rx}" class="{c}"{st} {extra}/>'


def line(x1, y1, x2, y2, role="fg", dash=False, sw=4, extra=""):
    c = f"k s-{role}" + (" dash" if dash else "")
    return f'<path d="M{x1} {y1}L{x2} {y2}" class="{c}" style="stroke-width:{sw}" {extra}/>'


def path(d, role="fg", dash=False, sw=4, extra="", pl=False):
    c = f"k s-{role}" + (" dash" if dash else "")
    p = ' pathLength="1"' if pl else ""
    return f'<path d="{d}" class="{c}" style="stroke-width:{sw}"{p} {extra}/>'


def arrow(x1, y1, x2, y2, role="fg", sw=4, dash=False, extra=""):
    a = math.atan2(y2 - y1, x2 - x1)
    s = 14
    hx, hy = x2 - s * math.cos(a), y2 - s * math.sin(a)
    px, py = -math.sin(a) * s * .55, math.cos(a) * s * .55
    ln = f'<path d="M{x1} {y1}L{hx:.1f} {hy:.1f}" class="k s-{role}{" dash" if dash else ""}" style="stroke-width:{sw}" {extra}/>'
    hd = f'<path d="M{x2} {y2}L{hx+px:.1f} {hy+py:.1f}L{hx-px:.1f} {hy-py:.1f}Z" class="f-{role}"/>'
    return ln + hd


def wrap(s, n):
    out, cur = [], ""
    for w in s.split():
        if cur and len(cur) + 1 + len(w) > n:
            out.append(cur); cur = w
        else:
            cur = (cur + " " + w).strip()
    return out + ([cur] if cur else [])


def TW(x, y, s, size=26, n=60, cls="", anchor="start", lh=None, w=None):
    """Wrapped text block; n is the maximum characters per line."""
    return TL(x, y, wrap(s, n), size, lh, cls, anchor, w)


def pill(x, y, w, h, label, role="data", size=26, sub=None, fill=True):
    """Labelled rounded node. Filled nodes use the on-fill ink of the theme; long labels shrink to fit."""
    r = h / 2
    while size > 18 and len(label) * size * 0.58 > w - 28:
        size -= 1
    b = f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{r}" ' + (f'class="f-{role}"' if fill else f'class="k s-{role} f-none"') + "/>"
    st = "fill:var(--onfill)" if fill else ""
    ty = y + h / 2 + (size * .35 if not sub else -2)
    t = f'<text x="{x+w/2}" y="{ty:.1f}" font-size="{size}" text-anchor="middle" style="{st}">{esc(label)}</text>'
    if sub:
        t += f'<text x="{x+w/2}" y="{y+h/2+size*.8:.1f}" font-size="{max(18, size-6)}" text-anchor="middle" class="tx" style="{st if fill else "fill:var(--mut)"}">{esc(sub)}</text>'
    return b + t


def svg(w, h, inner, label, left=0, top=0, extra=""):
    """label is the accessible name."""
    return (f'<svg class="abs" width="{w}" height="{h}" viewBox="0 0 {w} {h}" style="left:{left}px;top:{top}px" role="img" '
            f'aria-label="{html.escape(label, quote=True)}" {extra}>{inner}</svg>')


def tr(steps_map):
    """Attribute string for a translate track: {step:(x,y)}."""
    return 'data-tr="' + ";".join(f"{k}:{a},{b}" for k, (a, b) in sorted(steps_map.items())) + '"'


SHARED_DEFS = """<svg width="0" height="0" style="position:absolute" aria-hidden="true"><defs>
<pattern id="hatch-fg" width="14" height="14" patternUnits="userSpaceOnUse" patternTransform="rotate(45)"><line y2="14" stroke="currentColor" stroke-width="4"/></pattern>
<pattern id="hatch-white" width="14" height="14" patternUnits="userSpaceOnUse" patternTransform="rotate(45)"><rect width="14" height="14" fill="#2326c9"/><line y2="14" stroke="#fff" stroke-width="4"/></pattern>
<pattern id="hatch-ink" width="14" height="14" patternUnits="userSpaceOnUse" patternTransform="rotate(45)"><rect width="14" height="14" fill="#fbfbff"/><line y2="14" stroke="#0d0f3a" stroke-width="4"/></pattern>
<pattern id="hatch-sun" width="14" height="14" patternUnits="userSpaceOnUse" patternTransform="rotate(45)"><rect width="14" height="14" fill="#0d0f3a"/><line y2="14" stroke="#ffcf33" stroke-width="4"/></pattern>
</defs></svg>"""


class Deck:
    def __init__(self):
        self.slides = []

    def add(self, key, theme, section, title, body, notes, steps=0, frames=(), layout="", backup=False, kicker=None, small=False, status=True):
        self.slides.append(dict(key=key, theme=theme, section=section, title=title, body=body, notes=notes, steps=steps,
                                frames=list(frames), layout=layout, backup=backup, kicker=kicker, small=small, status=status))

    def render(self, css, js, deck_label, shots=None):
        main = [s for s in self.slides if not s["backup"]]
        out, mi, bi = [], 0, 0
        for s in self.slides:
            if s["backup"]:
                bi += 1
                s["num"] = f"B{bi}"
            else:
                mi += 1
                s["num"] = f"{mi}"
            foot = f'<div class="foot"><span>{esc(deck_label)}</span><span>{s["num"] if s["backup"] else str(mi) + " / " + str(len(main))}</span></div>'
            kick = f'<div class="kick">{esc(s["kicker"] or s["section"])}</div>' if s["title"] is not None or s["kicker"] else ""
            ttl = f'<h1 class="ttl{" sm" if s["small"] else ""}">{esc(s["title"])}</h1>' if s["title"] else ""
            notes = ""
            for p in s["notes"]:
                if p.startswith("[step"):
                    cue, rest = p.split("]", 1)
                    notes += f'<p><span class="cue">{esc(cue)}]</span>{esc(rest)}</p>'
                else:
                    notes += f"<p>{esc(p)}</p>"
            fr = f' data-frames="{",".join(str(f) for f in s["frames"])}"' if s["frames"] else ""
            out.append(f'<section class="slide {s["theme"]}" id="s-{s["key"]}" data-steps="{s["steps"]}" data-num="{s["num"]}" '
                       f'data-title="{html.escape(s["title"] or s["key"], quote=True)}" data-layout="{esc(s["layout"])}"{fr}{" data-intro" if s["steps"] else ""} '
                       f'data-paths="{" ".join(s.get("paths", []))}" aria-label="{html.escape(s["title"] or s["key"], quote=True)}">{kick}{ttl}{s["body"]}{foot}<aside class="notes" hidden>{notes}</aside></section>')
        bar = ('<div id="bar" role="toolbar" aria-label="Presenter controls">'
               '<button data-act="prev" title="Previous step (Left arrow)">Prev</button><span id="pos" aria-live="polite"></span>'
               '<button data-act="next" title="Next step (Right arrow or Space)">Next</button><button data-act="replay">Replay</button>'
               '<button data-act="reset">Reset</button><button data-act="overview">Overview</button><button data-act="go">Go to</button>'
               '<button data-act="notes">Notes</button><button data-act="full">Fullscreen</button></div>')
        helpbox = ('<div id="help" role="dialog" aria-label="Keyboard help"><b>Keys</b><br><kbd>Right</kbd> <kbd>Space</kbd> next step or slide · '
                   '<kbd>Left</kbd> back one step<br><kbd>PgDn</kbd> <kbd>PgUp</kbd> slide · <kbd>Home</kbd> <kbd>End</kbd> · '
                   '<kbd>R</kbd> replay · <kbd>X</kbd> reset slide<br><kbd>G</kbd> go to number (B3 for backup) · <kbd>O</kbd> overview · '
                   '<kbd>N</kbd> notes · <kbd>F</kbd> fullscreen · <kbd>?</kbd> this help · URL <code>#12</code> or <code>#12.3</code></div>')
        gt = '<div id="goto" role="dialog" aria-label="Go to slide"><label>Go to slide <input id="gin" autocomplete="off" aria-label="Slide number"></label></div>'
        return (f'<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">'
                f'<title>Thesis defence</title><style>{css}</style></head><body>{SHARED_DEFS}'
                f'<main id="stage">{"".join(out)}</main><section aria-label="Presenter tools">{bar}<div id="np" role="region" aria-label="Speaker notes"></div></section>'
                f'<div id="ov" role="dialog" aria-label="Slide overview"><div class="grid"></div></div>{gt}{helpbox}<script>{js}</script></body></html>')
