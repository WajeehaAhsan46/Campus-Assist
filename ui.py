"""Dashboard-style widget toolkit for CampusAssist.

Pure Tkinter / ttk (standard library only). Everything here is presentation:
cards, gradient stat tiles, status badges, charts, a styled table and form
fields. No business logic and no database access lives in this file.
"""
from __future__ import annotations

import os
import tkinter as tk
import tkinter.font as tkfont
from datetime import datetime
from tkinter import ttk

# --------------------------------------------------------------------------- #
# Theme
# --------------------------------------------------------------------------- #
PRIMARY = "#4B2A8C"          # COMSATS purple
PRIMARY_DARK = "#2B1659"
PRIMARY_LIGHT = "#EEE8FA"
PRIMARY_ACTIVE = "#5C37AB"
BLUE = "#1F6FD1"             # COMSATS blue (seal globe)
BLUE_DARK = "#144E9E"
BLUE_LIGHT = "#E1EDFC"
GOLD = "#F5B82E"             # highlight colour
GOLD_DARK = "#D99A0B"
GREEN = "#17A862"
BG = "#F4F2FB"
WHITE = "#FFFFFF"
TEXT = "#1F1836"
MUTED = "#756E8E"
SOFT = "#F8F6FD"
BORDER = "#E4DEF0"
SHADOW = "#DAD2EC"
NAV_TEXT = "#DCD2F5"         # sidebar text
SIDEBAR = "#2B1659"
SIDEBAR_HOVER = "#3A2275"
SIDEBAR_END = "#173E8F"      # sidebar fades from purple to blue
ACCENT = GOLD                # bars / rings on dark surfaces
LILAC = "#D8CCF5"            # light text on dark surfaces
ROW_SELECTED = "#E9E2FA"

# every status has its own colour: amber -> blue -> green
STATUS_STYLE = {
    "Pending": {"fg": "#9A5B00", "bg": "#FFF0D1", "dot": "#F5A524", "chart": "#F5A524"},
    "In Progress": {"fg": "#0F4C9C", "bg": "#DDEBFF", "dot": "#2F80ED", "chart": "#2F80ED"},
    "Resolved": {"fg": "#0B6B3A", "bg": "#D8F4E5", "dot": "#17A862", "chart": "#17A862"},
}

GRADIENTS = {
    "purple": ("#3B1F78", "#7B4DD8"),
    "amber": ("#E8731A", "#F7B034"),
    "blue": ("#1250B0", "#3AA3F2"),
    "green": ("#0B8553", "#3FCB8E"),
}

CATEGORY_STYLE = {
    "Classroom": ("#6A3FC4", "board"),
    "Laboratory": ("#0E9AA7", "flask"),
    "Furniture": ("#E07B24", "furniture"),
    "Electricity": ("#D9A000", "bolt"),
    "Internet Connectivity": ("#2F80ED", "wifi"),
    "Other": ("#D6459A", "dots"),
}

_FAMILY = "Helvetica"


def init_fonts(root: tk.Misc) -> str:
    """Pick the best available UI font (Segoe UI on Windows)."""
    global _FAMILY
    available = set(tkfont.families(root))
    for name in ("Segoe UI", "SF Pro Text", "Helvetica Neue", "Roboto", "Noto Sans", "DejaVu Sans", "Arial"):
        if name in available:
            _FAMILY = name
            break
    return _FAMILY


def F(size: int = 10, weight: str = "normal"):
    return (_FAMILY, size, weight)



# --------------------------------------------------------------------------- #
# Images (PNG files in ./assets, loaded with Tk's built-in PhotoImage)
# --------------------------------------------------------------------------- #
ASSETS = os.path.join(os.path.dirname(os.path.abspath(__file__)), "assets")
_IMAGES: dict = {}


def load_image(name: str):
    """Return a cached tk.PhotoImage from assets/, or None if it is missing."""
    if name not in _IMAGES:
        try:
            _IMAGES[name] = tk.PhotoImage(file=os.path.join(ASSETS, name))
        except tk.TclError:
            _IMAGES[name] = None
    return _IMAGES[name]


class BannerHeader(tk.Canvas):
    """Page title banner: purple-to-blue gradient, campus overlay, title, breadcrumb and right-side widgets."""

    def __init__(self, parent, title: str, crumb: str, icon: str, height: int = 100):
        super().__init__(parent, height=height, highlightthickness=0, bd=0, bg=SIDEBAR)
        self.title, self.crumb, self.icon, self.h = title, crumb, icon, height
        self.right = tk.Frame(self, bg=PRIMARY)
        self._right_win = self.create_window(0, 0, window=self.right, anchor="e", tags="right")
        self.bind("<Configure>", lambda _e: self._draw())

    def _draw(self):
        self.delete("bg")
        w, h = max(self.winfo_width(), 100), self.h
        step = 6
        for x in range(0, w, step):
            t = x / w
            color = blend(SIDEBAR, PRIMARY, t * 1.6) if t < .625 else blend(PRIMARY, BLUE, (t - .625) / .375)
            self.create_rectangle(x, 0, x + step, h, fill=color, outline="", tags="bg")
        self.create_rectangle(0, h - 4, w, h, fill=GOLD, outline="", tags="bg")
        img = load_image("banner.png")
        if img:
            self.create_image(w, 0, image=img, anchor="ne", tags="bg")
        round_rect(self, 30, h / 2 - 24, 78, h / 2 + 20, 14, fill=GOLD, outline="", tags="bg")
        draw_icon(self, self.icon, 54, h / 2 - 2, 20, PRIMARY_DARK, w=2.2, tag="bg")
        self.create_text(98, h / 2 - 11, text=self.title, anchor="w", fill=WHITE, font=F(18, "bold"), tags="bg")
        self.create_text(99, h / 2 + 15, text=f"Dashboard  /  {self.crumb}", anchor="w", fill=LILAC, font=F(9), tags="bg")
        # the right-hand frame sits on the gradient: give it the colour under it
        under = blend(PRIMARY, BLUE, .8)
        self.right.configure(bg=under)
        for child in self.right.winfo_children():
            try:
                child.configure(bg=under)
            except tk.TclError:
                pass
        self.coords(self._right_win, w - 30, h / 2 - 2)
        self.tag_lower("bg")

# --------------------------------------------------------------------------- #
# Helpers
# --------------------------------------------------------------------------- #
def _rgb(color: str):
    color = color.lstrip("#")
    return tuple(int(color[i:i + 2], 16) for i in (0, 2, 4))


def blend(a: str, b: str, t: float) -> str:
    ra, rb = _rgb(a), _rgb(b)
    return "#%02x%02x%02x" % tuple(round(x + (y - x) * t) for x, y in zip(ra, rb))


def round_rect(c: tk.Canvas, x1, y1, x2, y2, r, **kw):
    pts = [x1 + r, y1, x2 - r, y1, x2, y1, x2, y1 + r, x2, y2 - r, x2, y2,
           x2 - r, y2, x1 + r, y2, x1, y2, x1, y2 - r, x1, y1 + r, x1, y1]
    return c.create_polygon(pts, smooth=True, **kw)


def fmt_dt(value: str) -> str:
    try:
        return datetime.strptime(value, "%Y-%m-%d %H:%M:%S").strftime("%d %b %Y, %H:%M")
    except (TypeError, ValueError):
        return str(value)


def fmt_short(value: str) -> str:
    try:
        return datetime.strptime(value, "%Y-%m-%d %H:%M:%S").strftime("%d %b, %H:%M")
    except (TypeError, ValueError):
        return str(value)


def initials(name: str) -> str:
    parts = [p for p in name.split() if p]
    if not parts:
        return "?"
    if len(parts) == 1:
        return parts[0][0].upper()
    return (parts[0][0] + parts[-1][0]).upper()


def draw_icon(c: tk.Canvas, name: str, cx: float, cy: float, size: float, color: str, w: float = 2, tag: str = "icon"):
    """Draw a small line icon on a canvas (no image files needed)."""
    s = size / 2
    line = dict(fill=color, width=w, tags=tag, capstyle="round", joinstyle="round")
    solid = dict(fill=color, outline=color, tags=tag)
    ring = dict(outline=color, width=w, fill="", tags=tag)
    if name == "grid":
        g = s * 0.18
        for x1, x2 in ((cx - s, cx - g), (cx + g, cx + s)):
            for y1, y2 in ((cy - s, cy - g), (cy + g, cy + s)):
                c.create_rectangle(x1, y1, x2, y2, **solid)
    elif name == "plus":
        c.create_line(cx - s * .75, cy, cx + s * .75, cy, **line)
        c.create_line(cx, cy - s * .75, cx, cy + s * .75, **line)
    elif name == "list":
        for dy in (-s * .65, 0, s * .65):
            c.create_oval(cx - s * .95, cy + dy - 1.4, cx - s * .65, cy + dy + 1.4, **solid)
            c.create_line(cx - s * .3, cy + dy, cx + s * .9, cy + dy, **line)
    elif name == "chart":
        for i, hgt in enumerate((.9, 1.7, 1.3)):
            x = cx - s * 1.05 + i * s * .85
            c.create_rectangle(x, cy + s * .9 - hgt * s, x + s * .5, cy + s * .9, **solid)
    elif name == "clock":
        c.create_oval(cx - s, cy - s, cx + s, cy + s, **ring)
        c.create_line(cx, cy, cx, cy - s * .55, **line)
        c.create_line(cx, cy, cx + s * .45, cy + s * .2, **line)
    elif name == "check":
        c.create_line(cx - s * .65, cy, cx - s * .15, cy + s * .5, cx + s * .7, cy - s * .5, **line)
    elif name == "file":
        c.create_rectangle(cx - s * .68, cy - s, cx + s * .68, cy + s, **ring)
        for dy in (-.4, .05, .5):
            c.create_line(cx - s * .32, cy + s * dy, cx + s * .32, cy + s * dy, **line)
    elif name == "progress":
        c.create_arc(cx - s, cy - s, cx + s, cy + s, start=50, extent=270, style="arc", outline=color, width=w, tags=tag)
        c.create_polygon(cx + s * .15, cy - s * 1.15, cx + s * .15, cy - s * .55, cx + s * .65, cy - s * .85, **solid)
    elif name == "logout":
        c.create_line(cx, cy - s * .85, cx - s * .85, cy - s * .85, cx - s * .85, cy + s * .85, cx, cy + s * .85, **line)
        c.create_line(cx - s * .25, cy, cx + s * .9, cy, **line)
        c.create_line(cx + s * .45, cy - s * .4, cx + s * .9, cy, cx + s * .45, cy + s * .4, **line)
    elif name == "bolt":
        c.create_polygon(cx + s * .25, cy - s, cx - s * .6, cy + s * .15, cx - s * .05, cy + s * .15,
                         cx - s * .25, cy + s, cx + s * .6, cy - s * .2, cx + s * .05, cy - s * .2, **solid)
    elif name == "wifi":
        oy = cy + s * .75
        for r in (s * .55, s * 1.0, s * 1.45):
            c.create_arc(cx - r, oy - r, cx + r, oy + r, start=45, extent=90, style="arc", outline=color, width=w, tags=tag)
        c.create_oval(cx - 1.8, oy - 1.8, cx + 1.8, oy + 1.8, **solid)
    elif name == "board":
        c.create_rectangle(cx - s, cy - s * .7, cx + s, cy + s * .45, **ring)
        c.create_line(cx - s * .45, cy - s * .15, cx + s * .45, cy - s * .15, **line)
        c.create_line(cx - s * .55, cy + s * .85, cx + s * .55, cy + s * .85, **line)
    elif name == "flask":
        c.create_polygon(cx - s * .3, cy - s, cx + s * .3, cy - s, cx + s * .3, cy - s * .2, cx + s * .85, cy + s * .85,
                         cx - s * .85, cy + s * .85, cx - s * .3, cy - s * .2, **ring)
    elif name == "furniture":
        c.create_line(cx - s, cy - s * .2, cx + s, cy - s * .2, fill=color, width=w + 1, tags=tag, capstyle="round")
        c.create_line(cx - s * .72, cy - s * .2, cx - s * .72, cy + s * .85, **line)
        c.create_line(cx + s * .72, cy - s * .2, cx + s * .72, cy + s * .85, **line)
    elif name == "dots":
        for dx in (-s * .7, 0, s * .7):
            c.create_oval(cx + dx - 2.4, cy - 2.4, cx + dx + 2.4, cy + 2.4, **solid)
    elif name == "shield":
        c.create_polygon(cx, cy - s, cx + s * .85, cy - s * .62, cx + s * .85, cy + s * .1, cx, cy + s,
                         cx - s * .85, cy + s * .1, cx - s * .85, cy - s * .62, **ring)
        c.create_line(cx - s * .38, cy, cx - s * .08, cy + s * .32, cx + s * .42, cy - s * .3, **line)
    elif name == "cap":
        c.create_polygon(cx, cy - s * .8, cx + s * 1.05, cy - s * .2, cx, cy + s * .4, cx - s * 1.05, cy - s * .2, **ring)
        c.create_line(cx - s * .6, cy + s * .05, cx - s * .6, cy + s * .7, cx, cy + s * 1.0, cx + s * .6, cy + s * .7,
                      cx + s * .6, cy + s * .05, **line)
    elif name == "lock":
        c.create_rectangle(cx - s * .7, cy - s * .1, cx + s * .7, cy + s * .9, **ring)
        c.create_arc(cx - s * .45, cy - s * 1.0, cx + s * .45, cy + s * .2, start=0, extent=180, style="arc",
                     outline=color, width=w, tags=tag)
    elif name == "user":
        c.create_oval(cx - s * .42, cy - s * .95, cx + s * .42, cy - s * .1, **ring)
        c.create_arc(cx - s * .95, cy + s * .25, cx + s * .95, cy + s * 1.85, start=0, extent=180, style="arc",
                     outline=color, width=w, tags=tag)


# --------------------------------------------------------------------------- #
# ttk styling + mouse-wheel routing
# --------------------------------------------------------------------------- #
def init_styles(root: tk.Misc) -> None:
    style = ttk.Style(root)
    style.theme_use("clam")
    style.configure("Dash.TCombobox", padding=(10, 9), fieldbackground=WHITE, background=WHITE,
                    foreground=TEXT, bordercolor=WHITE, lightcolor=WHITE, darkcolor=WHITE,
                    arrowcolor=PRIMARY, arrowsize=14, relief="flat")
    style.map("Dash.TCombobox",
              fieldbackground=[("readonly", WHITE)],
              selectbackground=[("readonly", WHITE)],
              selectforeground=[("readonly", TEXT)],
              foreground=[("readonly", TEXT)],
              background=[("active", WHITE), ("readonly", WHITE)])
    style.layout("Dash.Vertical.TScrollbar", [
        ("Vertical.Scrollbar.trough", {"sticky": "ns", "children": [
            ("Vertical.Scrollbar.thumb", {"expand": "1", "sticky": "nswe"})]})])
    style.configure("Dash.Vertical.TScrollbar", troughcolor=WHITE, background="#DDD4EE",
                    bordercolor=WHITE, lightcolor="#DDD4EE", darkcolor="#DDD4EE", width=8, gripcount=0)
    style.map("Dash.Vertical.TScrollbar", background=[("active", "#C3B6E0")])
    root.option_add("*TCombobox*Listbox.font", F(10))
    root.option_add("*TCombobox*Listbox.selectBackground", PRIMARY)
    root.option_add("*TCombobox*Listbox.selectForeground", WHITE)


_SCROLLABLES: set = set()


def install_wheel(root: tk.Misc) -> None:
    """Route the mouse wheel to whichever scrollable area is under the pointer."""
    def handler(event):
        try:
            widget = root.winfo_containing(event.x_root, event.y_root)
        except (KeyError, tk.TclError):
            return
        while widget is not None and widget not in _SCROLLABLES:
            widget = getattr(widget, "master", None)
        if widget is None:
            return
        lo, hi = widget.yview()
        if lo <= 0 and hi >= 1:
            return
        if getattr(event, "num", None) == 4:
            step = -2
        elif getattr(event, "num", None) == 5:
            step = 2
        else:
            step = -2 if event.delta > 0 else 2
        widget.yview_scroll(step, "units")

    root.bind_all("<MouseWheel>", handler)
    root.bind_all("<Button-4>", handler)
    root.bind_all("<Button-5>", handler)


class ScrollFrame(tk.Frame):
    """A vertically scrollable frame. Put children into `.inner`."""

    def __init__(self, parent, bg: str = BG):
        super().__init__(parent, bg=bg)
        self.canvas = tk.Canvas(self, bg=bg, highlightthickness=0, bd=0, yscrollincrement=30)
        self.bar = ttk.Scrollbar(self, orient="vertical", command=self.canvas.yview,
                                 style="Dash.Vertical.TScrollbar")
        self.canvas.configure(yscrollcommand=self._on_scroll)
        self.canvas.pack(side="left", fill="both", expand=True)
        self.inner = tk.Frame(self.canvas, bg=bg)
        self._win = self.canvas.create_window(0, 0, window=self.inner, anchor="nw")
        self.inner.bind("<Configure>", lambda _e: self.canvas.configure(scrollregion=self.canvas.bbox("all")))
        self.canvas.bind("<Configure>", lambda e: self.canvas.itemconfigure(self._win, width=e.width))
        _SCROLLABLES.add(self.canvas)
        self.canvas.bind("<Destroy>", lambda _e: _SCROLLABLES.discard(self.canvas))

    def _on_scroll(self, lo, hi):
        self.bar.set(lo, hi)
        if float(lo) <= 0.0 and float(hi) >= 1.0:
            self.bar.pack_forget()
        elif not self.bar.winfo_ismapped():
            self.bar.pack(side="right", fill="y", before=self.canvas)

    def scroll_top(self):
        self.canvas.yview_moveto(0)


# --------------------------------------------------------------------------- #
# Basic widgets
# --------------------------------------------------------------------------- #
class Card(tk.Frame):
    """White card with a soft border/shadow, optional title row."""

    def __init__(self, parent, title: str | None = None, subtitle: str | None = None, pad=(22, 18)):
        super().__init__(parent, bg=SHADOW)
        self.inner = tk.Frame(self, bg=WHITE)
        self.inner.pack(fill="both", expand=True, padx=1, pady=(1, 3))
        self.header_right = None
        if title:
            head = tk.Frame(self.inner, bg=WHITE)
            head.pack(fill="x", padx=22, pady=(18, 4))
            left = tk.Frame(head, bg=WHITE)
            left.pack(side="left")
            tk.Label(left, text=title, bg=WHITE, fg=TEXT, font=F(12, "bold")).pack(anchor="w")
            if subtitle:
                tk.Label(left, text=subtitle, bg=WHITE, fg=MUTED, font=F(9)).pack(anchor="w", pady=(2, 0))
            self.header_right = tk.Frame(head, bg=WHITE)
            self.header_right.pack(side="right")
        self.body = tk.Frame(self.inner, bg=WHITE)
        self.body.pack(fill="both", expand=True, padx=pad[0], pady=pad[1])

    def fix_width(self, width: int):
        self.configure(width=width)
        self.pack_propagate(False)


class RoundButton(tk.Canvas):
    KINDS = {
        "primary": dict(bg=PRIMARY, hover=PRIMARY_DARK, fg=WHITE, border=None),
        "blue": dict(bg=BLUE, hover=BLUE_DARK, fg=WHITE, border=None),
        "gold": dict(bg=GOLD, hover=GOLD_DARK, fg=PRIMARY_DARK, border=None),
        "secondary": dict(bg=PRIMARY_LIGHT, hover="#E1D6F5", fg=PRIMARY_DARK, border=None),
        "outline": dict(bg=WHITE, hover=SOFT, fg=TEXT, border=BORDER),
        "banner": dict(bg=WHITE, hover="#EEE8FA", fg=PRIMARY_DARK, border=None),
    }

    def __init__(self, parent, text, command=None, kind="primary", icon=None, width=None, height=40, radius=9,
                 font=None):
        super().__init__(parent, bg=parent.cget("bg"), height=height, highlightthickness=0, bd=0, cursor="hand2")
        self.text, self.command, self.kind, self.icon, self.radius = text, command, kind, icon, radius
        self._font = tkfont.Font(font=font or F(10, "bold"))
        self._hover = False
        self._h = height
        icon_w = 24 if icon else 0
        self.configure(width=width or self._font.measure(text) + icon_w + 40)
        self.bind("<Configure>", lambda _e: self._draw())
        self.bind("<Enter>", lambda _e: self._set_hover(True))
        self.bind("<Leave>", lambda _e: self._set_hover(False))
        self.bind("<ButtonRelease-1>", self._release)

    def _set_hover(self, value):
        self._hover = value
        self._draw()

    def _release(self, event):
        if 0 <= event.x <= self.winfo_width() and 0 <= event.y <= self._h and self.command:
            self.command()

    def _draw(self):
        self.delete("all")
        w = max(self.winfo_width(), 4)
        h = self._h
        k = self.KINDS[self.kind]
        fill = k["hover"] if self._hover else k["bg"]
        round_rect(self, 1, 1, w - 1, h - 1, self.radius, fill=fill, outline=k["border"] or fill)
        icon_w = 24 if self.icon else 0
        text_w = self._font.measure(self.text)
        x = (w - (icon_w + text_w)) / 2
        if self.icon:
            draw_icon(self, self.icon, x + 8, h / 2, 14, k["fg"], w=1.8)
        self.create_text(x + icon_w, h / 2, text=self.text, anchor="w", fill=k["fg"], font=self._font)


class Badge(tk.Canvas):
    """Rounded status pill with a coloured dot."""

    def __init__(self, parent, status: str, bg: str | None = None):
        st = STATUS_STYLE.get(status, STATUS_STYLE["Pending"])
        font = tkfont.Font(font=F(8, "bold"))
        w, h = font.measure(status) + 34, 24
        super().__init__(parent, width=w, height=h, bg=bg or parent.cget("bg"), highlightthickness=0, bd=0)
        round_rect(self, 1, 1, w - 1, h - 1, 11, fill=st["bg"], outline=st["bg"])
        self.create_oval(10, h / 2 - 3, 16, h / 2 + 3, fill=st["dot"], outline=st["dot"])
        self.create_text(22, h / 2, text=status, anchor="w", fill=st["fg"], font=font)


class Avatar(tk.Canvas):
    def __init__(self, parent, name: str, size: int = 40, online: bool = False, fill: str = PRIMARY,
                 ring: str | None = None):
        super().__init__(parent, width=size, height=size, bg=parent.cget("bg"), highlightthickness=0, bd=0)
        pad = 2 if online else 0
        self.create_oval(pad, pad, size - pad, size - pad, fill=fill, outline=ring or fill, width=2 if ring else 1)
        self.create_text(size / 2, size / 2, text=initials(name), fill=WHITE, font=F(max(8, int(size * 0.3)), "bold"))
        if online:
            r = size * 0.14
            self.create_oval(size - 3 * r, size - 3 * r, size - r + 1, size - r + 1, fill=GREEN,
                             outline=parent.cget("bg"), width=2)


def category_icon(parent, category: str, size: int = 40) -> tk.Canvas:
    color, icon = CATEGORY_STYLE.get(category, CATEGORY_STYLE["Other"])
    c = tk.Canvas(parent, width=size, height=size, bg=parent.cget("bg"), highlightthickness=0, bd=0)
    round_rect(c, 0, 0, size, size, size * 0.28, fill=blend(color, WHITE, .86), outline="")
    draw_icon(c, icon, size / 2, size / 2, size * 0.44, color, w=max(1.5, size / 22))
    return c


class GradientCard(tk.Canvas):
    """Coloured statistic tile (title, big number, caption, icon)."""

    def __init__(self, parent, title: str, value, caption: str, palette: str, icon: str, height: int = 122):
        super().__init__(parent, height=height, highlightthickness=0, bd=0, bg=parent.cget("bg"))
        self.compact = height < 100
        self.title, self.value, self.caption = title, value, caption
        self.c1, self.c2 = GRADIENTS[palette]
        self.icon = icon
        self.bind("<Configure>", lambda _e: self._draw())

    def set(self, value, caption: str):
        self.value, self.caption = value, caption
        self._draw()

    def _draw(self):
        self.delete("all")
        w, h = max(self.winfo_width(), 10), int(self.cget("height"))
        step = 4
        for x in range(0, w, step):
            self.create_rectangle(x, 0, x + step, h, fill=blend(self.c1, self.c2, x / w), outline="")
        for cx, cy, r, t in ((w * .90, h * 1.02, h * .95, .09), (w * .70, h * -.05, h * .62, .07), (w * .98, h * .12, h * .40, .05)):
            base = blend(self.c1, self.c2, min(1, cx / w))
            self.create_oval(cx - r, cy - r, cx + r, cy + r, fill=blend(base, WHITE, t), outline="")
        ix = w - 46
        base = blend(self.c1, self.c2, ix / w)
        if self.compact:
            self.create_oval(ix - 20, h / 2 - 20, ix + 20, h / 2 + 20, fill=blend(base, WHITE, .24), outline="")
            draw_icon(self, self.icon, ix, h / 2, 20, WHITE, w=2)
            self.create_text(18, 20, text=self.title, anchor="w", fill=WHITE, font=F(9, "bold"))
            self.create_text(18, 46, text=str(self.value), anchor="w", fill=WHITE, font=F(22, "bold"))
            self.create_text(18, h - 14, text=self.caption, anchor="w", fill=blend(WHITE, self.c2, .12), font=F(8))
            return
        self.create_oval(ix - 22, 28, ix + 22, 72, fill=blend(base, WHITE, .22), outline="")
        draw_icon(self, self.icon, ix, 50, 22, WHITE, w=2)
        self.create_text(22, 26, text=self.title, anchor="w", fill=WHITE, font=F(10, "bold"))
        self.create_text(22, 64, text=str(self.value), anchor="w", fill=WHITE, font=F(30, "bold"))
        self.create_text(22, h - 20, text=self.caption, anchor="w", fill=blend(WHITE, self.c2, .12), font=F(9))


class AlertBox(tk.Frame):
    """Inline alert (error / success). Collapses to nothing when empty."""
    KINDS = {
        "error": ("#FDE8EB", "#E5484D", "#B42335"),
        "success": ("#DDF6E9", "#17A862", "#0B6B3A"),
        "info": ("#E1EDFC", "#2F80ED", "#144E9E"),
    }

    def __init__(self, parent, wrap: int = 420):
        super().__init__(parent, bg=parent.cget("bg"))
        self._wrap, self._job = wrap, None

    def hide(self):
        if self._job:
            self.after_cancel(self._job)
            self._job = None
        for child in self.winfo_children():
            child.destroy()

    def show(self, kind: str, message: str, auto_hide_ms: int | None = None):
        self.hide()
        bg, accent, fg = self.KINDS[kind]
        box = tk.Frame(self, bg=bg)
        box.pack(fill="x", pady=(0, 14))
        tk.Frame(box, bg=accent, width=4).pack(side="left", fill="y")
        tk.Label(box, text=message, bg=bg, fg=fg, font=F(9, "bold"), anchor="w", justify="left",
                 wraplength=self._wrap).pack(side="left", fill="x", expand=True, padx=12, pady=10)
        if auto_hide_ms:
            self._job = self.after(auto_hide_ms, self.hide)


class GradientStrip(tk.Canvas):
    """Thin purple -> blue -> gold colour strip used under the top bar."""

    def __init__(self, parent, height: int = 4):
        super().__init__(parent, height=height, highlightthickness=0, bd=0, bg=PRIMARY)
        self.h = height
        self.bind("<Configure>", lambda _e: self._draw())

    def _draw(self):
        self.delete("all")
        w = max(self.winfo_width(), 10)
        for x in range(0, w, 4):
            t = x / w
            color = blend(PRIMARY, BLUE, t * 2) if t < .5 else blend(BLUE, GOLD, (t - .5) * 2)
            self.create_rectangle(x, 0, x + 4, self.h, fill=color, outline="")


class PanelHeader(tk.Canvas):
    """Coloured header of a login card: icon bubble, title and one-line description."""

    def __init__(self, parent, title: str, subtitle: str, icon: str, colors, height: int = 104):
        super().__init__(parent, height=height, highlightthickness=0, bd=0, bg=colors[0])
        self.title, self.subtitle, self.icon, self.c1, self.c2, self.h = title, subtitle, icon, colors[0], colors[1], height
        self.bind("<Configure>", lambda _e: self._draw())

    def _draw(self):
        self.delete("all")
        w, h = max(self.winfo_width(), 10), self.h
        for x in range(0, w, 4):
            self.create_rectangle(x, 0, x + 4, h, fill=blend(self.c1, self.c2, x / w), outline="")
        for cx, cy, r, t in ((w * .92, h * .15, h * .85, .08), (w * .70, h * 1.05, h * .62, .06)):
            self.create_oval(cx - r, cy - r, cx + r, cy + r, fill=blend(blend(self.c1, self.c2, cx / w), WHITE, t), outline="")
        self.create_oval(26, h / 2 - 30, 86, h / 2 + 30, fill=GOLD, outline="")
        draw_icon(self, self.icon, 56, h / 2, 30, PRIMARY_DARK, w=2.4)
        self.create_text(104, h / 2 - 13, text=self.title, anchor="w", fill=WHITE, font=F(17, "bold"))
        self.create_text(104, h / 2 + 12, text=self.subtitle, anchor="w", fill=LILAC, font=F(9))


# --------------------------------------------------------------------------- #
# Form fields
# --------------------------------------------------------------------------- #
class TextField(tk.Frame):
    """Single-line input. `accent` is the focus colour; `placeholder` is grey hint text;
    a password field (show="●") gets a small Show / Hide switch."""

    def __init__(self, parent, label: str, show: str | None = None, accent: str = PRIMARY,
                 placeholder: str | None = None, icon: str | None = None):
        bg = parent.cget("bg")
        super().__init__(parent, bg=bg)
        self.accent, self._show, self._placeholder, self._ph_on = accent, show or "", placeholder, False
        tk.Label(self, text=label, bg=bg, fg=TEXT, font=F(9, "bold")).pack(anchor="w", pady=(0, 6))
        self._box = tk.Frame(self, bg=BORDER)
        self._box.pack(fill="x")
        inner = tk.Frame(self._box, bg=WHITE)
        inner.pack(fill="x", padx=1, pady=1)
        if icon:
            ic = tk.Canvas(inner, width=38, height=20, bg=WHITE, highlightthickness=0, bd=0)
            ic.pack(side="left", padx=(6, 0))
            draw_icon(ic, icon, 21, 10, 15, accent, w=1.7)
        self.entry = tk.Entry(inner, relief="flat", bd=0, font=F(11), bg=WHITE, fg=TEXT,
                              insertbackground=TEXT, highlightthickness=0, show=self._show)
        if show:
            self._toggle = tk.Label(inner, text="Show", bg=WHITE, fg=accent, font=F(8, "bold"), cursor="hand2")
            self._toggle.pack(side="right", padx=(0, 12))
            self._toggle.bind("<Button-1>", lambda _e: self._flip())
        self.entry.pack(side="left", fill="x", expand=True, padx=(12 if not icon else 4, 8), ipady=9)
        self.entry.bind("<FocusIn>", self._focus_in)
        self.entry.bind("<FocusOut>", self._focus_out)
        self._focus_out()

    def _flip(self):
        self._show = "" if self._show else "●"
        self._toggle.configure(text="Hide" if not self._show else "Show")
        if not self._ph_on:
            self.entry.configure(show=self._show)

    def _focus_in(self, _e=None):
        self._box.configure(bg=self.accent)
        if self._ph_on:
            self.entry.delete(0, "end")
            self.entry.configure(fg=TEXT, show=self._show)
            self._ph_on = False

    def _focus_out(self, _e=None):
        self._box.configure(bg=BORDER)
        if self._placeholder and not self.entry.get():
            self._ph_on = True
            self.entry.configure(fg="#A9A3BC", show="")
            self.entry.insert(0, self._placeholder)

    def get(self) -> str:
        return "" if self._ph_on else self.entry.get()

    def clear(self):
        self._focus_in()
        self.entry.delete(0, "end")
        if self.focus_get() is not self.entry:
            self._focus_out()

    def focus(self):
        self.entry.focus_set()


class Dropdown(tk.Frame):
    def __init__(self, parent, label: str, values: list[str], width: int | None = None):
        bg = parent.cget("bg")
        super().__init__(parent, bg=bg)
        if label:
            tk.Label(self, text=label, bg=bg, fg=TEXT, font=F(9, "bold")).pack(anchor="w", pady=(0, 6))
        self._box = tk.Frame(self, bg=BORDER)
        self._box.pack(fill="x")
        self.var = tk.StringVar(value=values[0] if values else "")
        kw = {"width": width} if width else {}
        self.combo = ttk.Combobox(self._box, textvariable=self.var, values=values, state="readonly",
                                  style="Dash.TCombobox", font=F(10), **kw)
        self.combo.pack(fill="x", padx=1, pady=1)
        self.combo.bind("<FocusIn>", lambda _e: self._box.configure(bg=PRIMARY))
        self.combo.bind("<FocusOut>", lambda _e: self._box.configure(bg=BORDER))
        self.combo.bind("<<ComboboxSelected>>", lambda _e: self.combo.selection_clear())

    def get(self) -> str:
        return self.var.get()

    def set(self, value: str):
        self.var.set(value)


class TextArea(tk.Frame):
    def __init__(self, parent, label: str, height: int = 6, limit: int = 1000):
        bg = parent.cget("bg")
        super().__init__(parent, bg=bg)
        self.limit = limit
        head = tk.Frame(self, bg=bg)
        head.pack(fill="x", pady=(0, 6))
        tk.Label(head, text=label, bg=bg, fg=TEXT, font=F(9, "bold")).pack(side="left")
        self.counter = tk.Label(head, text=f"0 / {limit}", bg=bg, fg=MUTED, font=F(8))
        self.counter.pack(side="right")
        self._box = tk.Frame(self, bg=BORDER)
        self._box.pack(fill="both", expand=True)
        self.text = tk.Text(self._box, height=height, wrap="word", font=F(10), bg=WHITE, fg=TEXT, relief="flat",
                            bd=0, highlightthickness=0, padx=12, pady=10, insertbackground=TEXT)
        self.text.pack(fill="both", expand=True, padx=1, pady=1)
        self.text.bind("<FocusIn>", lambda _e: self._box.configure(bg=PRIMARY))
        self.text.bind("<FocusOut>", lambda _e: self._box.configure(bg=BORDER))
        self.text.bind("<KeyRelease>", lambda _e: self._count())

    def _count(self):
        n = len(self.text.get("1.0", "end-1c"))
        self.counter.configure(text=f"{n} / {self.limit}", fg="#E5484D" if n > self.limit else MUTED)

    def get(self) -> str:
        return self.text.get("1.0", "end")

    def clear(self):
        self.text.delete("1.0", "end")
        self._count()


# --------------------------------------------------------------------------- #
# Charts
# --------------------------------------------------------------------------- #
class DonutChart(tk.Canvas):
    def __init__(self, parent, size: int = 220, thickness: int = 28):
        super().__init__(parent, width=size, height=size, bg=parent.cget("bg"), highlightthickness=0, bd=0)
        self.size, self.thickness = size, thickness
        self.items: list[tuple[str, int, str]] = []
        self.total = 0

    def set_data(self, items, total: int):
        self.items, self.total = items, total
        self._draw()

    def _draw(self):
        self.delete("all")
        s, t = self.size, self.thickness
        pad = t / 2 + 4
        box = (pad, pad, s - pad, s - pad)
        self.create_oval(*box, outline="#F0EDF7", width=t)
        if self.total:
            start = 90.0
            live = [(n, v, c) for n, v, c in self.items if v > 0]
            if len(live) == 1:
                self.create_oval(*box, outline=live[0][2], width=t)
            else:
                for _name, value, color in live:
                    extent = -360.0 * value / self.total
                    self.create_arc(*box, start=start, extent=extent + 1.5, style="arc", outline=color, width=t)
                    start += extent
        self.create_text(s / 2, s / 2 - 10, text=str(self.total), fill=TEXT, font=F(30, "bold"))
        self.create_text(s / 2, s / 2 + 22, text="Total complaints", fill=MUTED, font=F(9))


class CategoryBars(tk.Canvas):
    ROW = 52

    def __init__(self, parent):
        super().__init__(parent, bg=parent.cget("bg"), highlightthickness=0, bd=0, height=10)
        self.items: list[tuple[str, int]] = []
        self.total = 0
        self.bind("<Configure>", lambda _e: self._draw())

    def set_data(self, items, total: int):
        self.items, self.total = items, total
        self.configure(height=max(60, len(items) * self.ROW))
        self._draw()

    def _draw(self):
        self.delete("all")
        w = max(self.winfo_width(), 200)
        if not self.items:
            self.create_text(0, 30, text="No complaints have been submitted yet.", anchor="w", fill=MUTED, font=F(10))
            return
        for i, (name, count) in enumerate(self.items):
            y = i * self.ROW
            color, icon = CATEGORY_STYLE.get(name, CATEGORY_STYLE["Other"])
            round_rect(self, 0, y + 4, 38, y + 42, 11, fill=blend(color, WHITE, .86), outline="")
            draw_icon(self, icon, 19, y + 23, 17, color, w=1.8)
            pct = (count / self.total * 100) if self.total else 0
            self.create_text(54, y + 12, text=name, anchor="w", fill=TEXT, font=F(10, "bold"))
            self.create_text(w, y + 12, text=f"{count}  ·  {pct:.0f}%", anchor="e", fill=MUTED, font=F(9))
            x1, x2 = 54, w
            round_rect(self, x1, y + 28, x2, y + 38, 5, fill="#F0EDF7", outline="")
            fill_w = max(10, (x2 - x1) * count / self.total) if self.total else 10
            round_rect(self, x1, y + 28, x1 + fill_w, y + 38, 5, fill=color, outline="")


class ProgressBar(tk.Canvas):
    def __init__(self, parent, color: str = PRIMARY, height: int = 14):
        super().__init__(parent, bg=parent.cget("bg"), highlightthickness=0, bd=0, height=height)
        self.color, self.h, self.fraction = color, height, 0.0
        self.bind("<Configure>", lambda _e: self._draw())

    def set(self, fraction: float):
        self.fraction = max(0.0, min(1.0, fraction))
        self._draw()

    def _draw(self):
        self.delete("all")
        w = max(self.winfo_width(), 20)
        round_rect(self, 0, 0, w, self.h, self.h / 2, fill="#F0EDF7", outline="")
        if self.fraction > 0:
            round_rect(self, 0, 0, max(self.h, w * self.fraction), self.h, self.h / 2, fill=self.color, outline="")


# --------------------------------------------------------------------------- #
# Sidebar navigation item
# --------------------------------------------------------------------------- #
class NavItem(tk.Frame):
    """Sidebar entry (the sidebar is dark violet)."""

    def __init__(self, parent, label: str, icon: str, command):
        super().__init__(parent, bg=SIDEBAR, height=48, cursor="hand2")
        self.pack_propagate(False)
        self.icon_name, self.command, self.active = icon, command, False
        self.bar = tk.Frame(self, bg=SIDEBAR, width=4)
        self.bar.pack(side="left", fill="y")
        self.canvas = tk.Canvas(self, width=52, height=48, bg=SIDEBAR, highlightthickness=0, bd=0)
        self.canvas.pack(side="left")
        self.label = tk.Label(self, text=label, bg=SIDEBAR, fg=NAV_TEXT, font=F(10, "bold"), anchor="w")
        self.label.pack(side="left", fill="both", expand=True)
        for w in (self, self.canvas, self.label):
            w.bind("<Button-1>", lambda _e: self.command())
            w.bind("<Enter>", lambda _e: self._paint(hover=True))
            w.bind("<Leave>", lambda _e: self._paint(hover=False))
        self._paint()

    def set_active(self, value: bool):
        self.active = value
        self._paint()

    def _paint(self, hover: bool = False):
        if self.active:
            bg, fg, bar = PRIMARY_ACTIVE, WHITE, GOLD
        else:
            bg, fg, bar = (SIDEBAR_HOVER if hover else SIDEBAR), NAV_TEXT, (SIDEBAR_HOVER if hover else SIDEBAR)
        for w in (self, self.canvas, self.label):
            w.configure(bg=bg)
        self.bar.configure(bg=bar)
        self.label.configure(fg=fg)
        self.canvas.delete("all")
        draw_icon(self.canvas, self.icon_name, 26, 24, 17, fg, w=1.8)


# --------------------------------------------------------------------------- #
# Data table
# --------------------------------------------------------------------------- #
class DataTable(tk.Frame):
    """Dashboard table with badges, hover and row selection.

    columns: list of dicts {key, title, w, kind, max}
      kind: text | id | muted | datetime | status | category
    """

    def __init__(self, parent, columns, on_select=None, row_height: int = 60,
                 empty_text: str = "Nothing to show yet."):
        super().__init__(parent, bg=WHITE)
        self.columns, self.on_select, self.row_height, self.empty_text = columns, on_select, row_height, empty_text
        total = sum(c["w"] for c in columns)
        self._fracs, x = [], 0.0
        for c in columns:
            frac = c["w"] / total
            self._fracs.append((x, frac))
            x += frac
        head = tk.Frame(self, bg=SOFT, height=42)
        head.pack(fill="x")
        for col, (x0, frac) in zip(columns, self._fracs):
            cell = tk.Frame(head, bg=SOFT)
            cell.place(relx=x0, rely=0, relwidth=frac, relheight=1)
            tk.Label(cell, text=col["title"].upper(), bg=SOFT, fg=MUTED, font=F(8, "bold"),
                     anchor="w").pack(anchor="w", expand=True, padx=(20 if x0 == 0 else 8, 6))
        tk.Frame(self, bg=BORDER, height=1).pack(fill="x")
        self.scroll = ScrollFrame(self, bg=WHITE)
        self.scroll.pack(fill="both", expand=True)
        self.rows: list[dict] = []
        self.selected_id = None
        self._row_widgets: dict = {}
        self._jobs: dict = {}
        self._width = 0
        self._resize_job = None
        self._fonts = {"id": tkfont.Font(font=F(10, "bold")), "muted": tkfont.Font(font=F(9)),
                       "text": tkfont.Font(font=F(10))}
        self.bind("<Configure>", self._on_resize)

    def _on_resize(self, event):
        if abs(event.width - self._width) <= 3:
            return
        self._width = event.width
        if self._resize_job:
            self.after_cancel(self._resize_job)
        self._resize_job = self.after(60, lambda: self.set_rows(self.rows))

    def _fit(self, text: str, font: tkfont.Font, px: int) -> str:
        if not self._width or font.measure(text) <= px:
            return text
        while text and font.measure(text + "…") > px:
            text = text[:-1]
        return text.rstrip() + "…"

    # -- public -----------------------------------------------------------
    def set_rows(self, rows: list[dict], keep_selection: bool = True):
        previous = self.selected_id if keep_selection else None
        self.rows = rows
        for child in self.scroll.inner.winfo_children():
            child.destroy()
        self._row_widgets.clear()
        self.selected_id = None
        if not rows:
            tk.Label(self.scroll.inner, text="No records found", bg=WHITE, fg=TEXT, font=F(12, "bold")).pack(pady=(70, 4))
            tk.Label(self.scroll.inner, text=self.empty_text, bg=WHITE, fg=MUTED, font=F(10)).pack()
            return
        for row in rows:
            self._build_row(row)
        if previous is not None and previous in self._row_widgets:
            self.select(previous, notify=False)

    def select(self, row_id, notify: bool = True):
        if self.selected_id in self._row_widgets:
            self._paint(self.selected_id, WHITE)
        self.selected_id = row_id
        if row_id in self._row_widgets:
            self._paint(row_id, ROW_SELECTED)
        if notify and self.on_select:
            row = next((r for r in self.rows if r["id"] == row_id), None)
            if row:
                self.on_select(row)

    # -- internals --------------------------------------------------------
    def _paint(self, row_id, color):
        for widget in self._row_widgets.get(row_id, []):
            try:
                widget.configure(bg=color)
            except tk.TclError:
                pass

    def _build_row(self, row: dict):
        rid = row["id"]
        rf = tk.Frame(self.scroll.inner, bg=WHITE, height=self.row_height, cursor="hand2")
        rf.pack(fill="x")
        tk.Frame(self.scroll.inner, bg="#F0EEF6", height=1).pack(fill="x")
        widgets = [rf]
        for col, (x0, frac) in zip(self.columns, self._fracs):
            cell = tk.Frame(rf, bg=WHITE)
            cell.place(relx=x0, rely=0, relwidth=frac, relheight=1)
            widgets.append(cell)
            pad = (20 if x0 == 0 else 8, 6)
            avail = int(frac * self._width) - pad[0] - pad[1] - 4
            kind, value = col.get("kind", "text"), row.get(col["key"], "")
            if kind == "status":
                b = Badge(cell, value, bg=WHITE)
                b.pack(anchor="w", expand=True, padx=pad)
                widgets.append(b)
            elif kind == "category":
                holder = tk.Frame(cell, bg=WHITE)
                holder.pack(anchor="w", expand=True, padx=pad)
                icon = category_icon(holder, value, 32)
                icon.pack(side="left")
                lab = tk.Label(holder, text=self._fit(value, self._fonts["text"], avail - 42), bg=WHITE, fg=TEXT,
                               font=F(10), anchor="w")
                lab.pack(side="left", padx=(10, 0))
                widgets += [holder, icon, lab]
            else:
                text = fmt_short(value) if kind == "datetime" else str(value)
                if kind == "id":
                    font, fg, text, fkey = F(10, "bold"), PRIMARY, f"#{text}", "id"
                elif kind in ("muted", "datetime"):
                    font, fg, fkey = F(9), MUTED, "muted"
                else:
                    font, fg, fkey = F(10), TEXT, "text"
                text = self._fit(text, self._fonts[fkey], avail)
                lab = tk.Label(cell, text=text, bg=WHITE, fg=fg, font=font, anchor="w")
                lab.pack(anchor="w", expand=True, padx=pad)
                widgets.append(lab)
        self._row_widgets[rid] = widgets
        for w in widgets:
            w.bind("<Enter>", lambda _e, r=rid: self._hover(r, True))
            w.bind("<Leave>", lambda _e, r=rid: self._hover(r, False))
            w.bind("<Button-1>", lambda _e, r=rid: self.select(r))

    def _hover(self, rid, inside: bool):
        if inside:
            job = self._jobs.pop(rid, None)
            if job:
                self.after_cancel(job)
            if rid != self.selected_id:
                self._paint(rid, SOFT)
        else:
            def leave(r=rid):
                self._jobs.pop(r, None)
                if r in self._row_widgets and r != self.selected_id:
                    self._paint(r, WHITE)
            self._jobs[rid] = self.after(25, leave)
