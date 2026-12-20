"""CampusAssist - Campus Complaint & Maintenance Management System (desktop GUI).

Presentation layer only. All data operations live in services.py / database.py.
Dashboard-style interface built with standard-library Tkinter (see ui.py).
"""
from __future__ import annotations

import tkinter as tk
from datetime import datetime

import ui
from ui import (BG, WHITE, TEXT, MUTED, BORDER, SOFT, PRIMARY, PRIMARY_DARK, PRIMARY_LIGHT, F,
                Card, RoundButton, Badge, Avatar, GradientCard, AlertBox, TextField, Dropdown,
                TextArea, DonutChart, CategoryBars, ProgressBar, NavItem, DataTable, ScrollFrame,
                category_icon, fmt_dt, fmt_short, blend, round_rect, draw_icon,
                SIDEBAR, SIDEBAR_HOVER, SIDEBAR_END, ACCENT, BannerHeader, load_image,
                BLUE, BLUE_DARK, BLUE_LIGHT, GOLD, GREEN, LILAC, PanelHeader, GradientStrip, blend)
from tkinter import messagebox

from database import DB_CONFIG, DatabaseError, initialize_database
from services import (
    CATEGORIES, STATUSES, ValidationError, authenticate, submit_complaint,
    get_student_complaints, get_all_complaints, update_complaint_status, get_summary,
)

APP_NAME = "CampusAssist"


# --------------------------------------------------------------------------- #
# Complaint detail panel (shared by student + admin pages)
# --------------------------------------------------------------------------- #
class DetailPanel(Card):
    def __init__(self, parent, admin: bool = False, on_save=None):
        super().__init__(parent, title="Complaint details", pad=(0, 0))
        self.admin, self.on_save = admin, on_save
        self.fix_width(350)
        self.scroll = ScrollFrame(self.body, bg=WHITE)
        self.scroll.pack(fill="both", expand=True)
        self.current = None
        self.clear()

    def _reset(self):
        for child in self.scroll.inner.winfo_children():
            child.destroy()
        self.scroll.scroll_top()

    def clear(self):
        self.current = None
        self._reset()
        box = tk.Frame(self.scroll.inner, bg=WHITE)
        box.pack(fill="x", pady=(70, 0), padx=30)
        c = tk.Canvas(box, width=72, height=72, bg=WHITE, highlightthickness=0)
        c.pack()
        c.create_oval(0, 0, 72, 72, fill=PRIMARY_LIGHT, outline="")
        draw_icon(c, "file", 36, 36, 30, PRIMARY, w=2.2)
        tk.Label(box, text="No complaint selected", bg=WHITE, fg=TEXT, font=F(12, "bold")).pack(pady=(16, 4))
        tk.Label(box, text="Choose a complaint from the list\nto see its full details here.", bg=WHITE,
                 fg=MUTED, font=F(9), justify="center").pack()

    def show(self, row: dict):
        self.current = row
        self._reset()
        wrap = tk.Frame(self.scroll.inner, bg=WHITE)
        wrap.pack(fill="x", padx=22, pady=(8, 22))
        top = tk.Frame(wrap, bg=WHITE)
        top.pack(fill="x", pady=(4, 14))
        category_icon(top, row["category"], 48).pack(side="left")
        titles = tk.Frame(top, bg=WHITE)
        titles.pack(side="left", padx=14)
        tk.Label(titles, text=f"Complaint #{row['id']}", bg=WHITE, fg=TEXT, font=F(13, "bold")).pack(anchor="w")
        tk.Label(titles, text=row["category"], bg=WHITE, fg=MUTED, font=F(9)).pack(anchor="w", pady=(2, 0))
        Badge(wrap, row["status"]).pack(anchor="w", pady=(0, 14))

        info = [("Location", row["location"])]
        if self.admin:
            info.insert(0, ("Reported by", f"{row['student_name']}  (@{row['student_username']})"))
        info += [("Submitted", fmt_dt(row["created_at"])), ("Last updated", fmt_dt(row["updated_at"]))]
        for label, value in info:
            line = tk.Frame(wrap, bg=WHITE)
            line.pack(fill="x", pady=5)
            tk.Label(line, text=label, bg=WHITE, fg=MUTED, font=F(9), width=11, anchor="w").pack(side="left", anchor="n")
            tk.Label(line, text=value, bg=WHITE, fg=TEXT, font=F(9, "bold"), anchor="w", justify="left",
                     wraplength=196).pack(side="left", fill="x", expand=True)

        tk.Frame(wrap, bg=BORDER, height=1).pack(fill="x", pady=(10, 12))
        tk.Label(wrap, text="DESCRIPTION", bg=WHITE, fg=MUTED, font=F(8, "bold")).pack(anchor="w", pady=(0, 8))
        desc = tk.Frame(wrap, bg=SOFT)
        desc.pack(fill="x")
        tk.Label(desc, text=row["description"], bg=SOFT, fg=TEXT, font=F(10), justify="left", anchor="w",
                 wraplength=262).pack(fill="x", padx=14, pady=12)

        if self.admin:
            tk.Frame(wrap, bg=BORDER, height=1).pack(fill="x", pady=(18, 14))
            tk.Label(wrap, text="UPDATE STATUS", bg=WHITE, fg=MUTED, font=F(8, "bold")).pack(anchor="w", pady=(0, 8))
            self.alert = AlertBox(wrap, wrap=250)
            self.alert.pack(fill="x")
            self.status_dd = Dropdown(wrap, "", STATUSES)
            self.status_dd.set(row["status"])
            self.status_dd.pack(fill="x", pady=(0, 12))
            RoundButton(wrap, "Save status", command=self._save, kind="primary", icon="check").pack(fill="x")

    def _save(self):
        if self.current and self.on_save:
            self.on_save(self.current["id"], self.status_dd.get())

    def notify(self, kind: str, message: str):
        if getattr(self, "alert", None) is not None and self.alert.winfo_exists():
            self.alert.show(kind, message, auto_hide_ms=5000)


# --------------------------------------------------------------------------- #
# Main application window
# --------------------------------------------------------------------------- #
class CampusComplaintApp(tk.Tk):
    def __init__(self):
        super().__init__()
        try:
            initialize_database(DB_CONFIG)
        except (DatabaseError, OSError) as exc:
            messagebox.showerror(
                "Database server not running",
                "CampusAssist could not connect to the local MongoDB server.\n\n"
                "1. Press Windows + R, type  services.msc  and press Enter.\n"
                "2. Find 'MongoDB Server', right-click it and choose Start.\n"
                "3. Check the address in db_config.ini (default mongodb://localhost:27017).\n"
                "4. Run this application again.\n\n"
                f"Details: {exc}")
            self.destroy()
            raise SystemExit(1)
        ui.init_fonts(self)
        ui.init_styles(self)
        ui.install_wheel(self)
        self.title("CampusAssist | Complaint Management")
        sw, sh = self.winfo_screenwidth(), self.winfo_screenheight()
        w, h = min(1280, sw - 40), min(800, sh - 80)
        self.geometry(f"{w}x{h}+{(sw - w) // 2}+{max(0, (sh - h) // 2 - 20)}")
        self.minsize(1240, 660)
        self.configure(bg=BG)
        self.current_user = None
        self.nav_items: dict[str, NavItem] = {}
        self.show_login()

    # ------------------------------------------------------------------ utils
    def clear(self):
        for child in self.winfo_children():
            child.destroy()

    def clear_main(self):
        for child in self.main.winfo_children():
            child.destroy()

    def page_header(self, parent, title: str, icon: str, crumb: str):
        banner = BannerHeader(parent, title, crumb, icon)
        banner.pack(fill="x", pady=(0, 24))
        return banner.right

    def stat_row(self, parent, tiles, height: int = 122, pady=(0, 22)):
        row = tk.Frame(parent, bg=BG)
        row.pack(fill="x", padx=30, pady=pady)
        cards = []
        for i, (title, value, caption, palette, icon) in enumerate(tiles):
            row.grid_columnconfigure(i * 2, weight=1, uniform="stat")
            if i:
                row.grid_columnconfigure(i * 2 - 1, minsize=20)
            card = GradientCard(row, title, value, caption, palette, icon, height=height)
            card.grid(row=0, column=i * 2, sticky="ew")
            cards.append(card)
        return cards

    # ----------------------------------------------------------------- login
    def _login_card(self, parent, role: str):
        """One login card (Student panel or Admin panel). Returns the card frame."""
        student = role == "Student"
        colors = ("#1250B0", "#3AA3F2") if student else ("#2B1659", "#7B4DD8")
        accent = BLUE if student else PRIMARY
        card = tk.Frame(parent, bg=WHITE, highlightthickness=1, highlightbackground=LILAC)
        PanelHeader(card, "Student Panel" if student else "Admin Panel",
                    "Submit and track your complaints" if student else "Manage complaints and view the summary",
                    "cap" if student else "shield", colors).pack(fill="x")
        tk.Frame(card, bg=GOLD, height=3).pack(fill="x")
        body = tk.Frame(card, bg=WHITE)
        body.pack(fill="x", padx=32, pady=(18, 26))

        slot = tk.Frame(body, bg=WHITE, height=62)          # message area: hint text or error
        slot.pack(fill="x")
        slot.pack_propagate(False)
        info = tk.Label(slot, bg=WHITE, fg=MUTED, font=F(9), justify="left", anchor="nw", wraplength=330,
                        text=("Sign in with your registration number and password to open your student dashboard."
                              if student else
                              "Sign in with your admin ID and password to open the administrator dashboard."))
        info.place(x=0, y=2, relwidth=1)
        alert = AlertBox(slot, wrap=310)

        user_field = TextField(body, "Registration number" if student else "Admin ID", accent=accent,
                               placeholder="e.g. FA23-BSE-001" if student else "e.g. admin",
                               icon="user")
        user_field.pack(fill="x", pady=(0, 14))
        pass_field = TextField(body, "Password", show="●", accent=accent, placeholder=None, icon="lock")
        pass_field.pack(fill="x", pady=(0, 20))

        def show_error(message: str):
            info.place_forget()
            alert.place(x=0, y=0, relwidth=1)
            alert.show("error", message)

        def clear_error():
            alert.hide()
            alert.place_forget()
            info.place(x=0, y=2, relwidth=1)

        def submit():
            username, password = user_field.get().strip(), pass_field.get()
            label = "registration number" if student else "admin ID"
            if not username or not password:
                show_error(f"Please enter your {label} and password.")
                return
            user = authenticate(username, password, DB_CONFIG, role=role)
            if not user:
                other = authenticate(username, password, DB_CONFIG)
                if other:
                    show_error("These details belong to an administrator account. Please use the Admin Panel."
                               if student else
                               "These details belong to a student account. Please use the Student Panel.")
                else:
                    show_error(f"Incorrect {label} or password. Please check and try again.")
                return
            self.current_user = user
            self.show_shell()

        RoundButton(body, "Sign in as student" if student else "Sign in as admin", command=submit,
                    kind="blue" if student else "primary", icon="check", height=46,
                    font=F(11, "bold")).pack(fill="x")
        user_field.entry.bind("<Return>", lambda _e: pass_field.focus())
        pass_field.entry.bind("<Return>", lambda _e: submit())
        user_field.entry.bind("<Key>", lambda _e: clear_error() if alert.winfo_children() else None)
        pass_field.entry.bind("<Key>", lambda _e: clear_error() if alert.winfo_children() else None)

        demo = tk.Frame(body, bg=BLUE_LIGHT if student else PRIMARY_LIGHT)
        demo.pack(fill="x", pady=(18, 0))
        tk.Label(demo, text="Demo login", bg=demo["bg"], fg=accent, font=F(8, "bold")).pack(side="left", padx=(14, 8), pady=10)
        tk.Label(demo, text=("FA23-BSE-001  /  student123" if student else "admin  /  admin123"), bg=demo["bg"],
                 fg=TEXT, font=F(9, "bold")).pack(side="left", pady=10)
        card.user_field = user_field
        return card

    def show_login(self):
        self.current_user = None
        self.clear()
        stage = tk.Canvas(self, bg=PRIMARY_DARK, highlightthickness=0, bd=0)
        stage.pack(fill="both", expand=True)
        bg_img = load_image("login_bg.png")
        logo = load_image("logo_96.png")

        student_card = self._login_card(stage, "Student")
        admin_card = self._login_card(stage, "Admin")
        for card in (student_card, admin_card):
            card.configure(highlightcolor=LILAC)
            card.update_idletasks()
            card.configure(width=430, height=card.winfo_reqheight())
            card.pack_propagate(False)
        card_h = student_card.winfo_reqheight()
        left_win = stage.create_window(0, 0, window=student_card, anchor="ne")
        right_win = stage.create_window(0, 0, window=admin_card, anchor="nw")

        def layout(_e=None):
            w, h = max(stage.winfo_width(), 200), max(stage.winfo_height(), 200)
            stage.delete("scene")
            if bg_img:
                stage.create_image(w / 2, h, image=bg_img, anchor="s", tags="scene")
            if logo:
                stage.create_image(48, 52, image=logo, anchor="w", tags="scene")
            stage.create_text(162, 40, text="COMSATS University Islamabad", anchor="w", fill=WHITE,
                              font=F(14, "bold"), tags="scene")
            stage.create_text(162, 64, text="Sahiwal Campus  ·  Department of Computer Science", anchor="w",
                              fill=LILAC, font=F(10), tags="scene")
            top = max(168, (h - card_h) // 2 + 36)
            stage.create_text(w / 2, top - 62, text="Welcome to CampusAssist", fill=WHITE, font=F(24, "bold"),
                              tags="scene")
            stage.create_text(w / 2, top - 28, text="Campus complaint and maintenance management  -  choose your panel to sign in",
                              fill=LILAC, font=F(10), tags="scene")
            chip_w = 262
            stage.create_rectangle(w - 48 - chip_w, 36, w - 48, 68, fill=GOLD, outline="", tags="scene")
            stage.create_text(w - 48 - chip_w / 2, 52, text="CSE-494  ·  Software Project Management",
                              fill=PRIMARY_DARK, font=F(9, "bold"), tags="scene")
            stage.tag_lower("scene")
            stage.coords(left_win, w / 2 - 20, top)
            stage.coords(right_win, w / 2 + 20, top)
        stage.bind("<Configure>", layout)
        self.after(150, lambda: student_card.user_field.focus())

    # ----------------------------------------------------------------- shell
    def show_shell(self):
        self.clear()
        user = self.current_user
        is_student = user["role"] == "Student"
        role_color = BLUE if is_student else PRIMARY
        top = tk.Frame(self, bg=WHITE, height=68)
        top.pack(fill="x")
        top.pack_propagate(False)
        GradientStrip(self, height=4).pack(fill="x")

        brand = tk.Frame(top, bg=WHITE, width=250)
        brand.pack(side="left", fill="y")
        brand.pack_propagate(False)
        logo = load_image("logo_44.png")
        if logo:
            tk.Label(brand, image=logo, bg=WHITE).pack(side="left", padx=(24, 10))
        tk.Label(brand, text=APP_NAME, bg=WHITE, fg=PRIMARY, font=F(15, "bold")).pack(side="left")
        tk.Frame(top, bg=BORDER, width=1).pack(side="left", fill="y")

        tk.Label(top, text=datetime.now().strftime("%A, %d %B %Y"), bg=WHITE, fg=MUTED, font=F(9)).pack(side="left", padx=26)
        RoundButton(top, "Sign out", command=self.show_login, kind="outline", icon="logout", height=38,
                    font=F(9, "bold")).pack(side="right", padx=(10, 26))
        who = tk.Frame(top, bg=WHITE)
        who.pack(side="right", padx=(0, 6))
        Avatar(who, user["full_name"], 38, fill=role_color).pack(side="right", padx=(12, 0))
        txt = tk.Frame(who, bg=WHITE)
        txt.pack(side="right")
        tk.Label(txt, text=user["full_name"], bg=WHITE, fg=TEXT, font=F(10, "bold")).pack(anchor="e")
        sub = f"Student  ·  {user['username'].upper()}" if is_student else "Administrator"
        tk.Label(txt, text=sub, bg=WHITE, fg=role_color, font=F(8, "bold")).pack(anchor="e")

        body = tk.Frame(self, bg=BG)
        body.pack(fill="both", expand=True)
        sidebar = tk.Frame(body, bg=SIDEBAR, width=250)
        sidebar.pack(side="left", fill="y")
        sidebar.pack_propagate(False)
        tk.Frame(body, bg=BORDER, width=1).pack(side="left", fill="y")
        self.main = tk.Frame(body, bg=BG)
        self.main.pack(side="left", fill="both", expand=True)

        # sidebar background: purple that fades into COMSATS blue, with the seal watermark at the bottom
        side_bg = tk.Canvas(sidebar, bg=SIDEBAR, highlightthickness=0, bd=0)
        side_bg.place(x=0, y=0, relwidth=1, relheight=1)
        side_img = load_image("sidebar.png")

        def paint_sidebar(_e=None):
            w, h = max(side_bg.winfo_width(), 10), max(side_bg.winfo_height(), 10)
            side_bg.delete("all")
            start_y = int(h * .42)
            for y in range(start_y, h, 4):
                side_bg.create_rectangle(0, y, w, y + 4, fill=blend(SIDEBAR, SIDEBAR_END, (y - start_y) / max(1, h - start_y)),
                                         outline="")
            if side_img:
                side_bg.create_image(w / 2, h, image=side_img, anchor="s")
            side_bg.create_text(w / 2, h - 22, text="CampusAssist v1.0", fill=LILAC, font=F(8))
        side_bg.bind("<Configure>", paint_sidebar)

        profile = tk.Frame(sidebar, bg=SIDEBAR)
        profile.pack(fill="x", padx=24, pady=(26, 22))
        Avatar(profile, user["full_name"], 48, online=True, fill=role_color if not is_student else BLUE,
               ring=GOLD).pack(side="left")
        who2 = tk.Frame(profile, bg=SIDEBAR)
        who2.pack(side="left", padx=12)
        tk.Label(who2, text=user["full_name"], bg=SIDEBAR, fg=WHITE, font=F(10, "bold"), wraplength=130,
                 justify="left").pack(anchor="w")
        tk.Label(who2, text=(user["username"].upper() if is_student else "Administrator"), bg=SIDEBAR, fg=GOLD,
                 font=F(8, "bold")).pack(anchor="w", pady=(2, 0))
        tk.Frame(sidebar, bg=SIDEBAR_HOVER, height=1).pack(fill="x", padx=24, pady=(0, 18))
        tk.Label(sidebar, text="NAVIGATION", bg=SIDEBAR, fg=LILAC, font=F(8, "bold")).pack(anchor="w", padx=28, pady=(0, 8))
        nav = tk.Frame(sidebar, bg=SIDEBAR)
        nav.pack(fill="x")

        self.nav_items = {}
        if user["role"] == "Student":
            entries = [("new", "Submit Complaint", "plus", self.student_new),
                       ("mine", "My Complaints", "list", self.student_list)]
        else:
            entries = [("manage", "Manage Complaints", "list", self.admin_manage),
                       ("summary", "Complaint Summary", "chart", self.admin_summary)]
        for key, label, icon, cmd in entries:
            item = NavItem(nav, label, icon, lambda k=key, c=cmd: self.navigate(k, c))
            item.pack(fill="x", pady=2)
            self.nav_items[key] = item
        first_key, _l, _i, first_cmd = entries[0]
        self.navigate(first_key, first_cmd)

    def navigate(self, key, command):
        for k, item in self.nav_items.items():
            item.set_active(k == key)
        self.clear_main()
        command()

    # ------------------------------------------------- MODULE 1: student pages
    def _student_counts(self):
        rows = get_student_complaints(self.current_user["id"], DB_CONFIG)
        counts = {s: sum(1 for r in rows if r["status"] == s) for s in STATUSES}
        return rows, counts

    def _student_tiles(self, rows, counts):
        return [("My complaints", len(rows), "All complaints you have submitted", "purple", "file"),
                ("Pending", counts["Pending"], "Waiting for review", "amber", "clock"),
                ("In Progress", counts["In Progress"], "Being worked on", "blue", "progress"),
                ("Resolved", counts["Resolved"], "Fixed and closed", "green", "check")]

    def student_new(self):
        page = ScrollFrame(self.main, bg=BG)
        page.pack(fill="both", expand=True)
        root = page.inner
        self.page_header(root, "Submit a Complaint", "plus", "Submit Complaint")
        rows, counts = self._student_counts()
        self.stat_cards = self.stat_row(root, self._student_tiles(rows, counts))

        grid = tk.Frame(root, bg=BG)
        grid.pack(fill="x", padx=30, pady=(0, 30))
        grid.grid_columnconfigure(0, weight=3, uniform="cols")
        grid.grid_columnconfigure(1, weight=2, uniform="cols")

        form_card = Card(grid, title="New complaint", subtitle="Tell us what is wrong and where it is.", pad=(24, 18))
        form_card.grid(row=0, column=0, sticky="nsew", padx=(0, 10))
        f = form_card.body
        f.grid_columnconfigure(0, weight=1, uniform="f")
        f.grid_columnconfigure(1, weight=1, uniform="f")
        self.f_category = Dropdown(f, "Facility category", CATEGORIES)
        self.f_category.grid(row=0, column=0, sticky="ew", padx=(0, 9), pady=(4, 18))
        self.f_location = TextField(f, "Location")
        self.f_location.grid(row=0, column=1, sticky="ew", padx=(9, 0), pady=(4, 18))
        self.f_details = TextArea(f, "Complaint details", height=7)
        self.f_details.grid(row=1, column=0, columnspan=2, sticky="ew", pady=(0, 18))
        self.f_alert = AlertBox(f, wrap=520)
        self.f_alert.grid(row=2, column=0, columnspan=2, sticky="ew")
        actions = tk.Frame(f, bg=WHITE)
        actions.grid(row=3, column=0, columnspan=2, sticky="w")
        RoundButton(actions, "Submit complaint", command=self.submit, icon="check", height=42).pack(side="left")
        RoundButton(actions, "Clear form", command=self.clear_form, kind="outline", height=42).pack(side="left", padx=12)

        self.recent_card = Card(grid, title="Recent complaints", subtitle="Your latest submissions", pad=(22, 8))
        self.recent_card.grid(row=0, column=1, sticky="nsew", padx=(10, 0))
        link = tk.Label(self.recent_card.header_right, text="View all  →", bg=WHITE, fg=PRIMARY, font=F(9, "bold"),
                        cursor="hand2")
        link.pack()
        link.bind("<Button-1>", lambda _e: self.navigate("mine", self.student_list))
        self.recent_list = tk.Frame(self.recent_card.body, bg=WHITE)
        self.recent_list.pack(fill="both", expand=True)
        self.render_recent(rows)

    def render_recent(self, rows):
        for child in self.recent_list.winfo_children():
            child.destroy()
        if not rows:
            tk.Label(self.recent_list, text="No complaints yet", bg=WHITE, fg=TEXT, font=F(11, "bold")).pack(pady=(50, 4))
            tk.Label(self.recent_list, text="Submit your first complaint using the form.", bg=WHITE, fg=MUTED,
                     font=F(9)).pack(pady=(0, 40))
            return
        for r in rows[:5]:
            item = tk.Frame(self.recent_list, bg=WHITE)
            item.pack(fill="x", pady=9)
            category_icon(item, r["category"], 42).pack(side="left")
            Badge(item, r["status"]).pack(side="right")
            mid = tk.Frame(item, bg=WHITE)
            mid.pack(side="left", padx=12, fill="x", expand=True)
            loc = r["location"] if len(r["location"]) <= 20 else r["location"][:19] + "…"
            tk.Label(mid, text=loc, bg=WHITE, fg=TEXT, font=F(10, "bold"), anchor="w").pack(anchor="w")
            tk.Label(mid, text=f"{fmt_short(r['created_at'])}", bg=WHITE, fg=MUTED,
                     font=F(8), anchor="w").pack(anchor="w", pady=(2, 0))
            tk.Frame(self.recent_list, bg="#F0EEF6", height=1).pack(fill="x")

    def clear_form(self):
        self.f_category.set(CATEGORIES[0])
        self.f_location.clear()
        self.f_details.clear()
        self.f_alert.hide()

    def submit(self):
        try:
            complaint_id = submit_complaint(self.current_user["id"], self.f_category.get(),
                                            self.f_location.get(), self.f_details.get(), DB_CONFIG)
        except ValidationError as exc:
            self.f_alert.show("error", str(exc))
            return
        self.clear_form()
        self.f_alert.show("success", f"Complaint #{complaint_id} was submitted successfully. "
                                     "You can follow its progress under My Complaints.", auto_hide_ms=6000)
        rows, counts = self._student_counts()
        for card, tile in zip(self.stat_cards, self._student_tiles(rows, counts)):
            card.set(tile[1], tile[2])
        self.render_recent(rows)

    def student_list(self):
        self.page_header(self.main, "My Complaints", "list", "My Complaints")
        body = tk.Frame(self.main, bg=BG)
        body.pack(fill="both", expand=True, padx=30, pady=(0, 28))
        body.grid_columnconfigure(0, weight=1)
        body.grid_rowconfigure(0, weight=1)
        detail = DetailPanel(body)
        detail.grid(row=0, column=1, sticky="nsew", padx=(20, 0))
        card = Card(body, title="Complaint history", subtitle="Click a complaint to see its details", pad=(0, 0))
        card.grid(row=0, column=0, sticky="nsew")
        table = DataTable(card.body, [
            {"key": "id", "title": "ID", "w": 56, "kind": "id"},
            {"key": "category", "title": "Category", "w": 204, "kind": "category"},
            {"key": "location", "title": "Location", "w": 130, "kind": "text"},
            {"key": "status", "title": "Status", "w": 116, "kind": "status"},
            {"key": "created_at", "title": "Submitted", "w": 104, "kind": "datetime"},
        ], on_select=detail.show, empty_text="Complaints you submit will appear here.")
        table.pack(fill="both", expand=True, pady=(12, 0))

        def load():
            table.set_rows(get_student_complaints(self.current_user["id"], DB_CONFIG))
            if table.selected_id is None:
                detail.clear()
        RoundButton(card.header_right, "Refresh", command=load, kind="secondary", height=36, font=F(9, "bold")).pack()
        load()

    def _admin_tiles(self, data):
        total, st = data["total"], data["statuses"]
        return [("Total complaints", total, "From all students", "purple", "file"),
                ("Pending", st["Pending"], "Waiting for review", "amber", "clock"),
                ("In Progress", st["In Progress"], "Being worked on", "blue", "progress"),
                ("Resolved", st["Resolved"], "Fixed and closed", "green", "check")]

    # ----------------------------------------------- MODULE 2: admin management
    def admin_manage(self):
        self.page_header(self.main, "Manage Complaints", "list", "Manage Complaints")
        data = get_summary(DB_CONFIG)
        self.manage_cards = self.stat_row(self.main, self._admin_tiles(data), height=88, pady=(0, 18))
        body = tk.Frame(self.main, bg=BG)
        body.pack(fill="both", expand=True, padx=30, pady=(0, 28))
        body.grid_columnconfigure(0, weight=1)
        body.grid_rowconfigure(0, weight=1)

        def save(complaint_id: int, status: str):
            try:
                update_complaint_status(complaint_id, status, DB_CONFIG)
            except ValidationError as exc:
                detail.notify("error", str(exc))
                return
            load()
            for card, tile in zip(self.manage_cards, self._admin_tiles(get_summary(DB_CONFIG))):
                card.set(tile[1], tile[2])
            row = next((r for r in table.rows if r["id"] == complaint_id), None)
            if row:
                detail.show(row)
                detail.notify("success", f"Complaint #{complaint_id} is now marked as {status}.")

        detail = DetailPanel(body, admin=True, on_save=save)
        detail.grid(row=0, column=1, sticky="nsew", padx=(20, 0))
        card = Card(body, title="All complaints", subtitle="Review reports and update their status", pad=(0, 0))
        card.grid(row=0, column=0, sticky="nsew")
        table = DataTable(card.body, [
            {"key": "id", "title": "ID", "w": 56, "kind": "id"},
            {"key": "student_name", "title": "Student", "w": 106, "kind": "text"},
            {"key": "category", "title": "Category", "w": 204, "kind": "category"},
            {"key": "location", "title": "Location", "w": 126, "kind": "text"},
            {"key": "status", "title": "Status", "w": 116, "kind": "status"},
        ], on_select=detail.show, empty_text="Student complaints will appear here once they are submitted.")
        table.pack(fill="both", expand=True, pady=(12, 0))

        def load():
            table.set_rows(get_all_complaints(DB_CONFIG))
        RoundButton(card.header_right, "Refresh list", command=lambda: (load(), detail.clear() if table.selected_id is None else None),
                    kind="secondary", height=36, font=F(9, "bold")).pack()
        load()

    # ------------------------------------------------- MODULE 3: summary
    def admin_summary(self):
        page = ScrollFrame(self.main, bg=BG)
        page.pack(fill="both", expand=True)
        root = page.inner
        right = self.page_header(root, "Complaint Summary", "chart", "Complaint Summary")
        RoundButton(right, "Refresh summary", command=lambda: self.navigate("summary", self.admin_summary),
                    kind="banner", icon="progress", height=38, font=F(9, "bold")).pack(side="right")

        data = get_summary(DB_CONFIG)
        total, st = data["total"], data["statuses"]

        def pct(n):
            return f"{(n / total * 100):.0f}% of all complaints" if total else "No complaints yet"

        self.stat_row(root, [
            ("Total complaints", total, "Reported by students", "purple", "file"),
            ("Pending", st["Pending"], pct(st["Pending"]), "amber", "clock"),
            ("In Progress", st["In Progress"], pct(st["In Progress"]), "blue", "progress"),
            ("Resolved", st["Resolved"], pct(st["Resolved"]), "green", "check"),
        ])

        grid = tk.Frame(root, bg=BG)
        grid.pack(fill="x", padx=30, pady=(0, 20))
        grid.grid_columnconfigure(0, weight=2, uniform="s")
        grid.grid_columnconfigure(1, weight=3, uniform="s")

        donut_card = Card(grid, title="Complaints by status", subtitle="Current distribution", pad=(24, 18))
        donut_card.grid(row=0, column=0, sticky="nsew", padx=(0, 10))
        items = [(s, st[s], ui.STATUS_STYLE[s]["chart"]) for s in STATUSES]
        donut = DonutChart(donut_card.body, size=220, thickness=28)
        donut.pack(pady=(6, 14))
        donut.set_data(items, total)
        for name, value, color in items:
            line = tk.Frame(donut_card.body, bg=WHITE)
            line.pack(fill="x", pady=5)
            dot = tk.Canvas(line, width=12, height=12, bg=WHITE, highlightthickness=0)
            dot.pack(side="left")
            dot.create_oval(1, 1, 11, 11, fill=color, outline=color)
            tk.Label(line, text=name, bg=WHITE, fg=TEXT, font=F(10), anchor="w").pack(side="left", padx=10)
            share = f"{value / total * 100:.0f}%" if total else "0%"
            tk.Label(line, text=f"{value}   ·   {share}", bg=WHITE, fg=MUTED, font=F(9)).pack(side="right")

        bars_card = Card(grid, title="Complaints by facility category", subtitle="Where problems are reported most", pad=(24, 18))
        bars_card.grid(row=0, column=1, sticky="nsew", padx=(10, 0))
        bars = CategoryBars(bars_card.body)
        bars.pack(fill="x", pady=(6, 0))
        counts = {c["category"]: c["total"] for c in data["categories"]}
        ordered = sorted(counts.items(), key=lambda kv: (-kv[1], kv[0]))
        bars.set_data(ordered, total)

        rate_card = Card(root, title="Resolution rate", subtitle="Share of complaints that are resolved", pad=(24, 18))
        rate_card.pack(fill="x", padx=30, pady=(0, 30))
        resolved = st["Resolved"]
        rate = (resolved / total) if total else 0
        head = tk.Frame(rate_card.body, bg=WHITE)
        head.pack(fill="x", pady=(2, 10))
        tk.Label(head, text=f"{rate * 100:.0f}%", bg=WHITE, fg=TEXT, font=F(24, "bold")).pack(side="left")
        tk.Label(head, text=f"{resolved} of {total} complaints resolved", bg=WHITE, fg=MUTED, font=F(10)).pack(side="left", padx=14, pady=(10, 0))
        bar = ProgressBar(rate_card.body, color=GREEN)
        bar.pack(fill="x")
        bar.set(rate)


if __name__ == "__main__":
    app = CampusComplaintApp()
    app.mainloop()
