import tkinter as tk
from tkinter import ttk, messagebox
from datetime import datetime, timedelta
from pathlib import Path
import sys

APP_DIR = Path(__file__).resolve().parent
VENDOR_DIR = APP_DIR / "vendor"
if VENDOR_DIR.is_dir():
    sys.path.insert(0, str(VENDOR_DIR))

try:
    from ttkbootstrap import Icon as BootstrapIcon
    from ttkbootstrap import Style as BootstrapStyle
    
except ImportError:
    BootstrapIcon = None
    BootstrapStyle = None

try:
    from PIL import Image, ImageOps, ImageTk
except ImportError:
    Image = ImageOps = ImageTk = None

import main
import authentication


# WATERWISE - WATER USAGE MONITOR


DARK_THEME = {
    "bg": "#091A33",
    "card": "#112A4B",
    "sidebar": "#0B1F3B",
    "text": "#EDF5FF",
    "muted": "#A8BDD8",
    "accent": "#4389E8",
    "button": "#19385F",
    "entry": "#122B4C",
    "danger": "#F07167",
    "success": "#54C6A3",
    "warning": "#E9B45B",
    "border": "#2B4B73"
}

LIGHT_THEME = {
    "bg": "#E9F7F6",
    "card": "#FAFFFF",
    "sidebar": "#F8FFFF",
    "text": "#123B46",
    "muted": "#5F7E86",
    "accent": "#078B8D",
    "button": "#D9F1EF",
    "entry": "#FFFFFF",
    "danger": "#C84F4F",
    "success": "#2D846D",
    "warning": "#A86B13",
    "border": "#C9E4E2"
}

theme = LIGHT_THEME
dark_mode = False

root = tk.Tk()
root.title("WaterWise - Water Usage Monitor")
root.geometry("1100x720")
root.minsize(850, 600)
root.configure(bg=theme["bg"])
root.withdraw()

current_page = None
sidebar = None
content = None
theme_button = None
water_photo = None
water_frames = []
water_animation_job = None
water_animation_token = 0


def configure_ttk_style():
    if BootstrapStyle is not None:
        try:
            return BootstrapStyle(theme="darkly" if dark_mode else "flatly")
        except (tk.TclError, TypeError):
            pass
    fallback = ttk.Style(root)
    fallback.theme_use("clam")
    return fallback


# ==========================================================
# HELPER FUNCTIONS
# ==========================================================

def today_string():
    return datetime.now().strftime("%d-%m-%Y")


def today_usage():
    total = 0

    for record in main.usage_records:
        if record.get("date") == today_string():
            total += float(record.get("usage", 0))

    return total


def money_free_number(value):
    return f"{value:,.1f}"


def clear_content():
    global current_page, water_animation_job, water_animation_token

    water_animation_token += 1
    if water_animation_job:
        try:
            root.after_cancel(water_animation_job)
        except tk.TclError:
            pass
        water_animation_job = None

    if current_page is not None:
        current_page.destroy()

    current_page = tk.Frame(content, bg=theme["bg"])
    current_page.pack(fill="both", expand=True)
    _set_live_wallpaper(current_page)


def _set_live_wallpaper(container):
    """Show a softly tinted, animated water image behind the active page."""
    if Image is None or ImageTk is None:
        return

    gif_path = APP_DIR / "assets" / "water-ripple-background.gif"
    try:
        animation = Image.open(gif_path)
        frame_count = getattr(animation, "n_frames", 1)
    except (OSError, ValueError):
        return

    wallpaper = tk.Canvas(container, bg=theme["bg"], highlightthickness=0, bd=0)
    wallpaper.place(x=0, y=0, relwidth=1, relheight=1)
    # Canvas.lower() targets canvas items, so use Tk's window stacking command
    # to keep this background beneath the opaque cards and page controls.
    wallpaper.tk.call("lower", wallpaper._w)
    image_item = wallpaper.create_image(0, 0, anchor="nw")
    container._wallpaper_canvas = wallpaper
    container._wallpaper_gif = animation

    def draw_frame(index=0):
        if not container.winfo_exists() or not wallpaper.winfo_exists():
            return
        width = wallpaper.winfo_width()
        height = wallpaper.winfo_height()
        if width <= 1 or height <= 1:
            container.after(100, lambda: draw_frame(index))
            return
        try:
            animation.seek(index)
            frame = ImageOps.fit(
                animation.convert("RGB"),
                (width, height),
                method=Image.Resampling.LANCZOS
            )
            base = theme["bg"].lstrip("#")
            tint = tuple(int(base[i:i + 2], 16) for i in (0, 2, 4))
            overlay = Image.new("RGB", frame.size, tint)
            blend = .62 if not dark_mode else .48
            frame = Image.blend(frame, overlay, blend)
            photo = ImageTk.PhotoImage(frame, master=container)
            wallpaper.itemconfigure(image_item, image=photo)
            wallpaper._wallpaper_photo = photo
            container.after(167, lambda: draw_frame((index + 1) % frame_count))
        except (tk.TclError, OSError, ValueError):
            return

    container.after(80, draw_frame)


def page_heading(title, subtitle=""):
    tk.Label(
        current_page,
        text=title,
        font=("Segoe UI", 23, "bold"),
        bg=theme["bg"],
        fg=theme["text"]
    ).pack(anchor="w", pady=(0, 5))

    if subtitle:
        tk.Label(
            current_page,
            text=subtitle,
            font=("Segoe UI", 10),
            bg=theme["bg"],
            fg=theme["muted"]
        ).pack(anchor="w", pady=(0, 20))


def _mix_hex(start, end, amount):
    start = start.lstrip("#")
    end = end.lstrip("#")
    values = []
    for index in (0, 2, 4):
        first = int(start[index:index + 2], 16)
        second = int(end[index:index + 2], 16)
        values.append(round(first + (second - first) * amount))
    return "#" + "".join(f"{value:02X}" for value in values)


def _bind_hover_tween(widget, base_color):
    widget._tween_base_color = base_color
    widget._hover_tween_job = None

    def animate_to(destination):
        try:
            if not widget.winfo_exists():
                return
            if widget._hover_tween_job:
                widget.after_cancel(widget._hover_tween_job)
            start_color = widget.cget("background")
        except tk.TclError:
            return

        steps = 6

        def frame(index=1):
            try:
                if not widget.winfo_exists():
                    return
                eased = 1 - (1 - index / steps) ** 3
                widget.configure(background=_mix_hex(start_color, destination, eased))
                if index < steps:
                    widget._hover_tween_job = widget.after(16, lambda: frame(index + 1))
                else:
                    widget._hover_tween_job = None
            except tk.TclError:
                widget._hover_tween_job = None

        frame()

    widget.bind(
        "<Enter>",
        lambda _event: animate_to(_mix_hex(widget._tween_base_color, "#FFFFFF", .09)),
        add="+"
    )
    widget.bind("<Leave>", lambda _event: animate_to(widget._tween_base_color), add="+")


def make_button(parent, text, command, color=None):
    base_color = color or theme["button"]
    button = tk.Button(
        parent,
        text=text,
        command=command,
        font=("Segoe UI", 10, "bold"),
        bg=base_color,
        fg="#FFFFFF" if color else theme["text"],
        activebackground=base_color,
        activeforeground="#FFFFFF",
        relief="flat",
        bd=0,
        cursor="hand2",
        padx=14,
        pady=10
    )
    _bind_hover_tween(button, base_color)
    return button


def animate_progress(progressbar, target, duration=420):
    steps = 24
    progressbar.configure(value=0)

    def frame(index=1):
        if not progressbar.winfo_exists():
            return
        eased = 1 - (1 - index / steps) ** 3
        progressbar.configure(value=target * eased)
        if index < steps:
            progressbar.after(max(1, duration // steps), lambda: frame(index + 1))

    progressbar.after(35, frame)


def load_water_assets():
    """Load the local Pexels image and the small, opt-in Tk GIF preview."""
    global water_photo, water_frames

    if water_photo is None:
        try:
            source = tk.PhotoImage(master=root, file=str(APP_DIR / "assets" / "water-ripple-card.png"))
            water_photo = source.subsample(2, 2)
        except (tk.TclError, OSError):
            water_photo = None

    if not water_frames:
        gif_path = APP_DIR / "assets" / "water-ripple-loop.gif"
        try:
            index = 0
            while True:
                water_frames.append(tk.PhotoImage(
                    master=root,
                    file=str(gif_path),
                    format=f"gif -index {index}"
                ))
                index += 1
        except (tk.TclError, OSError):
            if not water_frames:
                water_frames = []


def play_water_preview(image_label, play_button):
    """Toggle the small, local water loop in the dashboard hero."""
    global water_animation_job, water_animation_token

    if not water_frames:
        return

    if water_animation_job is not None:
        water_animation_token += 1
        try:
            root.after_cancel(water_animation_job)
        except tk.TclError:
            pass
        water_animation_job = None
        if water_photo is not None:
            image_label.configure(image=water_photo)
        play_button.configure(text="▶  Resume ripples", state="normal")
        return

    water_animation_token += 1
    token = water_animation_token
    play_button.configure(text="Ⅱ  Pause ripples", state="normal")

    def show_frame(index=0):
        global water_animation_job
        if token != water_animation_token or not image_label.winfo_exists():
            return
        image_label.configure(image=water_frames[index % len(water_frames)])
        water_animation_job = root.after(
            125, lambda: show_frame((index + 1) % len(water_frames))
        )

    show_frame()


def show_opening_video():
    """Play a skip-ready local water intro after successful sign-in."""
    opening = tk.Toplevel(root)
    opening.title("WaterWise")
    opening.configure(bg="#0D6E82")
    opening.resizable(False, False)
    opening.overrideredirect(True)

    width, height = 680, 400
    x = (opening.winfo_screenwidth() - width) // 2
    y = (opening.winfo_screenheight() - height) // 2
    opening.geometry(f"{width}x{height}+{x}+{y}")

    video_surface = tk.Label(opening, bg="#0D6E82", bd=0, highlightthickness=0)
    video_surface.place(relx=0, rely=0, relwidth=1, relheight=1)
    opening_gif = None
    frame_count = 0
    if Image is not None and ImageTk is not None:
        try:
            opening_gif = Image.open(APP_DIR / "assets" / "water-ripple-background.gif")
            frame_count = getattr(opening_gif, "n_frames", 1)
        except (OSError, ValueError):
            opening_gif = None
    if opening_gif is None:
        load_water_assets()
        if water_photo is not None:
            video_surface.configure(image=water_photo)

    shade = tk.Frame(opening, bg="#0A3545")
    shade.place(relx=0, rely=.64, relwidth=1, relheight=.36)
    tk.Label(shade, text="WaterWise", font=("Segoe UI", 22, "bold"),
             bg="#0A3545", fg="#FFFFFF").pack(anchor="w", padx=22, pady=(12, 0))
    tk.Label(shade, text="A calmer view of water at home", font=("Segoe UI", 10),
             bg="#0A3545", fg="#D8EEF0").pack(anchor="w", padx=23, pady=(2, 0))
    skip = tk.Button(
        opening, text="Skip intro", command=lambda: finish_opening(),
        font=("Segoe UI", 9, "bold"), bg="#FFFFFF", fg="#15536A",
        activebackground="#E5F4F5", activeforeground="#15536A",
        relief="flat", bd=0, cursor="hand2", padx=11, pady=7
    )
    skip.place(relx=.96, rely=.08, anchor="ne")

    opening_job = None

    def finish_opening():
        nonlocal opening_job
        if opening_job is not None:
            try:
                opening.after_cancel(opening_job)
            except tk.TclError:
                pass
            opening_job = None
        if opening.winfo_exists():
            opening.destroy()

    if opening_gif is not None:
        def play_intro(index=0):
            nonlocal opening_job
            if not opening.winfo_exists():
                return
            if index >= frame_count:
                finish_opening()
                return
            try:
                opening_gif.seek(index)
                frame = ImageOps.fit(
                    opening_gif.convert("RGB"),
                    (width, height),
                    method=Image.Resampling.LANCZOS
                )
                photo = ImageTk.PhotoImage(frame, master=opening)
                video_surface.configure(image=photo)
                video_surface._opening_photo = photo
                opening_job = opening.after(167, lambda: play_intro(index + 1))
            except (tk.TclError, OSError, ValueError):
                finish_opening()

        play_intro()
    else:
        opening_job = opening.after(1500, finish_opening)


class RoundedCard(tk.Frame):
    """A Tkinter card with a rounded canvas surface and inset content area."""

    def __init__(self, parent, fill=None, border=None, radius=16,
                 content_padding=8):
        outside = parent.cget("bg")
        self.fill = fill or theme["card"]
        self.border = border or theme["border"]
        self.radius = radius
        super().__init__(parent, bg=outside, bd=0, highlightthickness=0)

        self.surface = tk.Canvas(self, bg=outside, bd=0,
                                 highlightthickness=0, takefocus=0)
        self.surface.place(x=0, y=0, relwidth=1, relheight=1)
        self.surface.tk.call("lower", self.surface._w)
        self.shape = self.surface.create_polygon(
            0, 0, 0, 0, 0, 0, smooth=True, splinesteps=24,
            fill=self.fill, outline=self.border, width=1
        )

        inset = max(6, radius // 2)
        self.content = tk.Frame(self, bg=self.fill, bd=0,
                                padx=content_padding, pady=content_padding)
        # Pack the content so its requested height propagates to this card.
        # Place would position it visually, but leaves cards at Tk's 1px default
        # requested height when they are used in vertically packed lists.
        self.content.pack(fill="both", expand=True,
                          padx=inset, pady=inset)
        self.bind("<Configure>", self._draw_surface, add="+")

    def _draw_surface(self, event=None):
        width, height = self.winfo_width(), self.winfo_height()
        if width < 2 or height < 2:
            return
        r = min(self.radius, width // 2, height // 2)
        points = (
            r, 0, width - r, 0, width, 0, width, r,
            width, height - r, width, height, width - r, height,
            r, height, 0, height, 0, height - r, 0, r, 0, 0
        )
        self.surface.coords(self.shape, *points)
        self.surface.itemconfigure(self.shape, fill=self.fill,
                                   outline=self.border)


def make_card(parent, title, value, description, accent=None):
    card = RoundedCard(parent, content_padding=10)
    body = card.content

    tk.Label(
        body,
        text=title,
        font=("Segoe UI", 10),
        bg=theme["card"],
        fg=theme["muted"]
    ).pack(anchor="w")

    tk.Label(
        body,
        text=value,
        font=("Segoe UI", 23, "bold"),
        bg=theme["card"],
        fg=accent or theme["text"]
    ).pack(anchor="w", pady=(8, 5))

    tk.Label(
        body,
        text=description,
        font=("Segoe UI", 9),
        bg=theme["card"],
        fg=theme["muted"]
    ).pack(anchor="w")

    return card


def make_entry(parent, label, default=""):
    tk.Label(
        parent,
        text=label,
        font=("Segoe UI", 10, "bold"),
        bg=theme["bg"],
        fg=theme["text"]
    ).pack(anchor="w", pady=(10, 5))

    entry = tk.Entry(
        parent,
        font=("Segoe UI", 11),
        bg=theme["entry"],
        fg=theme["text"],
        insertbackground=theme["text"],
        relief="flat",
        bd=0
    )
    entry.pack(fill="x", ipady=9)

    if default:
        entry.insert(0, default)

    return entry


def show_result(title, text):
    messagebox.showinfo(title, text, parent=root)


# ==========================================================
# DASHBOARD
# ==========================================================

# ==========================================================
# DASHBOARD
# ==========================================================

def _usage_by_day(days):
    today = datetime.now().date()
    totals = {}
    for offset in range(days - 1, -1, -1):
        day = today - timedelta(days=offset)
        totals[day] = 0.0

    for record in main.usage_records:
        try:
            day = datetime.strptime(record.get("date", ""), "%d-%m-%Y").date()
            if day in totals:
                totals[day] += float(record.get("usage", 0))
        except (TypeError, ValueError):
            continue
    return totals


def _draw_usage_chart(canvas, days=7):
    previous_job = getattr(canvas, "_animation_job", None)
    if previous_job:
        try:
            canvas.after_cancel(previous_job)
        except tk.TclError:
            pass

    canvas.delete("all")
    canvas.update_idletasks()
    width = max(canvas.winfo_width(), 520)
    height = max(canvas.winfo_height(), 215)
    left, right, top, bottom = 48, width - 16, 18, height - 34
    totals = _usage_by_day(days)
    values = list(totals.values())
    target = float(main.daily_target or 0)
    peak = max(values + ([target] if target > 0 else []) + [10.0])
    ceiling = peak * 1.2
    plot_height = bottom - top

    for fraction in (0, .25, .5, .75, 1):
        y = bottom - fraction * plot_height
        amount = ceiling * fraction
        canvas.create_line(left, y, right, y, fill=theme["border"], width=1)
        canvas.create_text(left - 9, y, text=f"{amount:.0f}", anchor="e",
                           fill=theme["muted"], font=("Segoe UI", 8))

    if target > 0:
        y = bottom - (target / ceiling) * plot_height
        canvas.create_line(left, y, right, y, fill=theme["warning"],
                           width=1, dash=(4, 4))
        canvas.create_text(right, y - 7, text=f"Target {target:g} L",
                           anchor="e", fill=theme["warning"],
                           font=("Segoe UI", 8, "bold"))

    slot = (right - left) / max(days, 1)
    bar_width = min(28, slot * .48)
    bars = []
    for index, (day, amount) in enumerate(totals.items()):
        x = left + slot * (index + .5)
        final_height = (amount / ceiling) * plot_height
        fill = theme["accent"] if index < days - 1 else theme["success"]
        if target and amount > target:
            fill = theme["danger"]
        rectangle = canvas.create_rectangle(
            x - bar_width / 2, bottom, x + bar_width / 2, bottom,
            fill=fill, outline=""
        )
        value_label = None
        if amount > 0:
            value_label = canvas.create_text(
                x, bottom - 10, text=f"{amount:g}", fill=theme["text"],
                font=("Segoe UI", 8), state="hidden"
            )
        label = day.strftime("%a") if days <= 7 else day.strftime("%d")
        canvas.create_text(x, bottom + 15, text=label, fill=theme["muted"],
                           font=("Segoe UI", 8))
        bars.append((rectangle, value_label, x, bottom, final_height))

    steps = 22

    def animate(frame=0):
        try:
            if not canvas.winfo_exists():
                return
            progress = min(frame / steps, 1)
            eased = 1 - (1 - progress) ** 3
            for rectangle, value_label, x, baseline, final_height in bars:
                animated_height = final_height * eased
                canvas.coords(rectangle, x - bar_width / 2,
                              baseline - animated_height,
                              x + bar_width / 2, baseline)
                if value_label is not None:
                    canvas.coords(value_label, x, baseline - animated_height - 10)
                    if frame > 2:
                        canvas.itemconfigure(value_label, state="normal")
            if frame < steps:
                canvas._animation_job = canvas.after(16, lambda: animate(frame + 1))
            else:
                canvas._animation_job = None
        except tk.TclError:
            canvas._animation_job = None

    canvas.after(35, animate)


def show_dashboard():
    clear_content()
    today_total = today_usage()
    target = float(main.daily_target or 0)
    today_key = today_string()
    today_wastage = sum(
        float(record.get("wastage", 0))
        for record in main.wastage_records
        if record.get("date") == today_key
    )
    remaining = max(target - today_total, 0) if target > 0 else 0

    # Living Water hero: a calm, image-led welcome with an optional short motion preview.
    load_water_assets()
    hero = tk.Frame(current_page, bg="#0D6E82", padx=24, pady=18)
    hero.pack(fill="x", pady=(0, 13))
    hero_copy = tk.Frame(hero, bg="#0D6E82")
    hero_copy.pack(side="left", fill="both", expand=True)
    tk.Label(hero_copy, text="Your home, in balance.",
             font=("Segoe UI", 22, "bold"), bg="#0D6E82",
             fg="#FFFFFF").pack(anchor="w", pady=(2, 2))
    tk.Label(hero_copy, text="A clear view of where your water goes.",
             font=("Segoe UI", 10), bg="#0D6E82",
             fg="#D7F0F1").pack(anchor="w")
    hero_usage = tk.Frame(hero_copy, bg="#0D6E82")
    hero_usage.pack(anchor="w", pady=(14, 0))
    tk.Label(hero_usage, text=f"{today_total:,.1f}",
             font=("Segoe UI", 27, "bold"), bg="#0D6E82",
             fg="#FFFFFF").pack(side="left")
    tk.Label(hero_usage, text=" L used today",
             font=("Segoe UI", 11), bg="#0D6E82",
             fg="#D7F0F1").pack(side="left", pady=(8, 0))

    media = tk.Frame(hero, bg="#0D6E82", width=320, height=180)
    media.pack(side="right", padx=(18, 0))
    media.pack_propagate(False)
    if water_photo is not None:
        media_image = tk.Label(media, image=water_photo, bg="#0D6E82",
                               bd=0, highlightthickness=0)
        media_image.pack(fill="both", expand=True)
        if water_frames:
            play_button = tk.Button(
                media, text="▶  Preview ripples",
                command=lambda: play_water_preview(media_image, play_button),
                font=("Segoe UI", 9, "bold"), bg="#F6FCFC", fg="#15536A",
                activebackground="#E5F4F5", activeforeground="#15536A",
                relief="flat", bd=0, cursor="hand2", padx=10, pady=7
            )
            play_button.place(relx=.5, rely=.82, anchor="center")
    else:
        # A simple fallback keeps the dashboard attractive if the optional photo is missing.
        ripple_canvas = tk.Canvas(media, bg="#105B70", highlightthickness=0)
        ripple_canvas.pack(fill="both", expand=True)
        ripple_canvas.create_oval(80, 26, 270, 170, outline="#5DB9C4", width=2)
        ripple_canvas.create_oval(112, 47, 238, 147, outline="#7BCBD1", width=2)
        ripple_canvas.create_oval(143, 70, 207, 125, outline="#A5E1DF", width=2)

    summary = tk.Frame(current_page, bg=theme["bg"])
    summary.pack(fill="x", pady=(0, 14))
    for column in range(3):
        summary.grid_columnconfigure(column, weight=1, uniform="summary")

    week_total = sum(_usage_by_day(7).values())
    make_card(summary, "DAILY TARGET",
              f"{target:,.1f} L" if target > 0 else "Not set",
              f"{remaining:,.1f} L remaining" if target > 0 else "Choose a daily limit",
              theme["success"]).grid(
                  row=0, column=0, sticky="nsew", padx=(0, 8))
    make_card(summary, "THIS WEEK", f"{week_total:,.1f} L",
              "Recorded over the last 7 days", theme["accent"]).grid(
                  row=0, column=1, sticky="nsew", padx=8)
    make_card(summary, "WATER TO REVIEW", f"{today_wastage:,.1f} L",
              "Possible waste logged today", theme["warning"]).grid(
                  row=0, column=2, sticky="nsew", padx=(8, 0))

    middle = tk.Frame(current_page, bg=theme["bg"])
    middle.pack(fill="both", expand=True, pady=(0, 14))
    middle.grid_columnconfigure(0, weight=3)
    middle.grid_columnconfigure(1, weight=2)
    middle.grid_rowconfigure(0, weight=1)

    chart_card = RoundedCard(middle, content_padding=14)
    chart_card.grid(row=0, column=0, sticky="nsew", padx=(0, 8))
    chart_body = chart_card.content
    chart_header = tk.Frame(chart_body, bg=theme["card"])
    chart_header.pack(fill="x")
    heading = tk.Frame(chart_header, bg=theme["card"])
    heading.pack(side="left")
    tk.Label(heading, text="Recent water use", font=("Segoe UI", 14, "bold"),
             bg=theme["card"], fg=theme["text"]).pack(anchor="w")
    tk.Label(heading, text="Daily totals · litres", font=("Segoe UI", 9),
             bg=theme["card"], fg=theme["muted"]).pack(anchor="w", pady=(2, 0))

    range_choice = tk.StringVar(value="7 days")
    chart = tk.Canvas(chart_body, height=190, bg=theme["card"],
                      highlightthickness=0)
    chart.pack(fill="both", expand=True, pady=(8, 0))

    def choose_range(days, label):
        range_choice.set(label)
        _draw_usage_chart(chart, days)

    range_buttons = tk.Frame(chart_header, bg=theme["card"])
    range_buttons.pack(side="right")
    for days, label in ((7, "7 days"), (30, "30 days")):
        tk.Radiobutton(
            range_buttons, text=label, variable=range_choice, value=label,
            command=lambda d=days, l=label: choose_range(d, l),
            indicatoron=False, padx=9, pady=5, relief="flat", bd=0,
            font=("Segoe UI", 8, "bold"),
            bg=theme["button"], fg=theme["muted"],
            selectcolor=theme["accent"], activebackground=theme["button"],
            activeforeground=theme["text"]
        ).pack(side="left", padx=2)

    def redraw_chart(event=None):
        _draw_usage_chart(chart, 7 if range_choice.get() == "7 days" else 30)
    chart.bind("<Configure>", redraw_chart)
    _draw_usage_chart(chart, 7)

    side_card = RoundedCard(middle, content_padding=14)
    side_card.grid(row=0, column=1, sticky="nsew", padx=(8, 0))
    side_body = side_card.content
    tk.Label(side_body, text="Today’s progress", font=("Segoe UI", 14, "bold"),
             bg=theme["card"], fg=theme["text"]).pack(anchor="w")
    tk.Label(side_body, text="Your use compared with your daily target",
             font=("Segoe UI", 9), bg=theme["card"],
             fg=theme["muted"]).pack(anchor="w", pady=(3, 13))

    if target > 0:
        status = "On track" if today_total <= target else "Target exceeded"
        status_color = theme["success"] if today_total <= target else theme["danger"]
        percentage = min(today_total / target * 100, 999)
        target_message = f"{today_total:,.1f} of {target:,.1f} L"
    else:
        status = "No target set"
        status_color = theme["muted"]
        percentage = 0
        target_message = "Set a daily target to start tracking progress"

    tk.Label(side_body, text=status, font=("Segoe UI", 17, "bold"),
             bg=theme["card"], fg=status_color).pack(anchor="w")
    tk.Label(side_body, text=target_message, font=("Segoe UI", 10),
             bg=theme["card"], fg=theme["muted"]).pack(anchor="w", pady=(5, 0))

    progress = ttk.Progressbar(side_body, maximum=100, value=0,
                               mode="determinate")
    progress.pack(fill="x", pady=13)
    animate_progress(progress, min(percentage, 100))
    tk.Label(side_body,
             text=f"{percentage:.0f}% of target used" if target > 0 else "Choose Set Target to begin",
             font=("Segoe UI", 9, "bold"), bg=theme["card"],
             fg=status_color).pack(anchor="w")

    tk.Label(side_body, text="Recent entries", font=("Segoe UI", 11, "bold"),
             bg=theme["card"], fg=theme["text"]).pack(anchor="w", pady=(14, 6))
    recent = sorted(
        main.usage_records,
        key=lambda record: datetime.strptime(record.get("date", "01-01-1900"), "%d-%m-%Y")
        if record.get("date") else datetime.min,
        reverse=True
    )[:3]
    if not recent:
        tk.Label(side_body, text="No usage entries yet.", font=("Segoe UI", 9),
                 bg=theme["card"], fg=theme["muted"]).pack(anchor="w", pady=6)
    else:
        for record in recent:
            row = tk.Frame(side_body, bg=theme["card"])
            row.pack(fill="x", pady=5)
            tk.Label(row, text=record.get("category", "Other"),
                     font=("Segoe UI", 9, "bold"), bg=theme["card"],
                     fg=theme["text"]).pack(side="left")
            tk.Label(row, text=f"{float(record.get('usage', 0)):,.1f} L",
                     font=("Segoe UI", 9), bg=theme["card"],
                     fg=theme["muted"]).pack(side="right")
            tk.Frame(side_body, bg=theme["border"], height=1).pack(fill="x")

    actions = tk.Frame(current_page, bg=theme["bg"])
    actions.pack(fill="x", pady=(0, 3))
    make_button(actions, "＋  Add water usage", add_usage_page, theme["accent"]).pack(side="left", padx=(0, 8))
    make_button(actions, "Set daily target", target_page).pack(side="left", padx=4)
    make_button(actions, "View usage history", view_usage_page).pack(side="left", padx=4)


# ADD WATER USAGE


def add_usage_page():
    clear_content()
    page_heading("Add Water Usage", "Record your water consumption.")

    date_entry = make_entry(current_page, "Date (DD-MM-YYYY)", today_string())

    tk.Label(
        current_page,
        text="Category",
        font=("Segoe UI", 10, "bold"),
        bg=theme["bg"],
        fg=theme["text"]
    ).pack(anchor="w", pady=(12, 5))

    category = tk.StringVar(value="Bathing")

    category_box = ttk.Combobox(
        current_page,
        textvariable=category,
        values=[
            "Bathing", "Kitchen", "Laundry", "Toilet",
            "Gardening", "Cleaning", "Other"
        ],
        state="readonly",
        font=("Segoe UI", 11)
    )
    category_box.pack(fill="x", ipady=5)

    usage_entry = make_entry(current_page, "Water Used (Litres)")

    def save_usage():
        date = date_entry.get().strip()

        try:
            datetime.strptime(date, "%d-%m-%Y")
            amount = float(usage_entry.get())
            if amount <= 0:
                raise ValueError
        except ValueError:
            messagebox.showerror(
                "Invalid Input",
                "Enter a valid date and a water amount greater than zero.",
                parent=root
            )
            return

        record = {
            "date": date,
            "category": category.get(),
            "usage": amount
        }

        main.usage_records.append(record)
        main.save_record(record)

        messagebox.showinfo(
            "Saved",
            "Water usage recorded successfully.",
            parent=root
        )
        show_dashboard()

    make_button(
        current_page,
        "Save Usage",
        save_usage,
        theme["accent"]
    ).pack(anchor="w", pady=20)


# ==========================================================
# VIEW WATER USAGE
# ==========================================================

def view_usage_page():
    clear_content()
    page_heading("Water Usage Records", "Your saved consumption history.")

    table_frame = tk.Frame(current_page, bg=theme["bg"])
    table_frame.pack(fill="both", expand=True)

    columns = ("date", "category", "usage")
    table = ttk.Treeview(
        table_frame,
        columns=columns,
        show="headings"
    )

    table.heading("date", text="Date")
    table.heading("category", text="Category")
    table.heading("usage", text="Usage (Litres)")

    table.column("date", width=150)
    table.column("category", width=180)
    table.column("usage", width=150)

    scrollbar = ttk.Scrollbar(
        table_frame,
        orient="vertical",
        command=table.yview
    )
    table.configure(yscrollcommand=scrollbar.set)

    table.pack(side="left", fill="both", expand=True)
    scrollbar.pack(side="right", fill="y")

    for record in reversed(main.usage_records):
        table.insert(
            "",
            "end",
            values=(
                record.get("date", ""),
                record.get("category", ""),
                record.get("usage", 0)
            )
        )

    tk.Label(
        current_page,
        text=f"Total recorded usage: {main.calculate_total():,.1f} L",
        font=("Segoe UI", 12, "bold"),
        bg=theme["bg"],
        fg=theme["accent"]
    ).pack(anchor="w", pady=12)


# ==========================================================
# TOTAL USAGE
# ==========================================================

def total_usage_page():
    clear_content()
    page_heading("Total Water Usage", "Combined usage from all saved records.")

    total = main.calculate_total()

    make_card(
        current_page,
        "TOTAL RECORDED CONSUMPTION",
        f"{total:,.1f} L",
        f"Across {len(main.usage_records)} records",
        theme["accent"]
    ).pack(fill="x", pady=10)


# ==========================================================
# USAGE ANALYSIS
# ==========================================================

def analysis_page():
    clear_content()
    page_heading("Water Usage Analysis", "Compare consumption across categories.")

    category_totals, highest_category, highest_usage = main.analyze_usage()

    if not category_totals:
        tk.Label(
            current_page,
            text="No usage records available. Add a record first.",
            font=("Segoe UI", 12),
            bg=theme["bg"],
            fg=theme["muted"]
        ).pack(anchor="w", pady=20)
        return

    table = ttk.Treeview(
        current_page,
        columns=("category", "amount"),
        show="headings",
        height=8
    )
    table.heading("category", text="Category")
    table.heading("amount", text="Total Usage (Litres)")
    table.column("category", width=200)
    table.column("amount", width=220)

    table.pack(fill="x", pady=10)

    for category_name, amount in category_totals.items():
        table.insert(
            "",
            "end",
            values=(category_name, f"{amount:,.1f}")
        )

    tk.Label(
        current_page,
        text=f"Highest Usage Category: {highest_category}",
        font=("Segoe UI", 13, "bold"),
        bg=theme["bg"],
        fg=theme["accent"]
    ).pack(anchor="w", pady=(12, 5))

    tk.Label(
        current_page,
        text=f"Recorded usage: {highest_usage:,.1f} litres",
        font=("Segoe UI", 11),
        bg=theme["bg"],
        fg=theme["text"]
    ).pack(anchor="w")


# ==========================================================
# SET DAILY TARGET
# ==========================================================

def target_page():
    clear_content()
    page_heading("Daily Water Target", "Set your preferred daily consumption limit.")

    target_entry = make_entry(
        current_page,
        "Daily Target (Litres)",
        str(main.daily_target)
    )

    def save_target():
        try:
            value = float(target_entry.get())
            if value <= 0:
                raise ValueError
        except ValueError:
            messagebox.showerror(
                "Invalid Target",
                "Enter a number greater than zero.",
                parent=root
            )
            return

        main.daily_target = value
        main.save_target()

        messagebox.showinfo(
            "Target Saved",
            f"Your daily target is now {value:,.1f} litres.",
            parent=root
        )
        show_dashboard()

    make_button(
        current_page,
        "Save Daily Target",
        save_target,
        theme["accent"]
    ).pack(anchor="w", pady=20)


# ==========================================================
# TARGET STATUS
# ==========================================================

def target_status_page():
    clear_content()
    page_heading("Daily Target Status", "Check today's usage against your target.")

    target = float(main.daily_target or 0)
    used = today_usage()

    if target <= 0:
        message = "You have not set a daily target yet."
        color = theme["muted"]
    elif used <= target:
        message = f"{target - used:,.1f} litres remaining within your target."
        color = theme["accent"]
    else:
        message = f"You are {used - target:,.1f} litres above your target."
        color = theme["danger"]

    make_card(
        current_page,
        "TODAY'S USAGE",
        f"{used:,.1f} L",
        f"Daily target: {target:,.1f} L"
    ).pack(fill="x", pady=10)

    tk.Label(
        current_page,
        text=message,
        font=("Segoe UI", 13, "bold"),
        bg=theme["bg"],
        fg=color
    ).pack(anchor="w", pady=15)


# ==========================================================
# TRACK WATER WASTAGE
# ==========================================================

def add_wastage_page():
    clear_content()
    page_heading("Track Water Wastage", "Record water wasted and its cause.")

    date_entry = make_entry(current_page, "Date (DD-MM-YYYY)", today_string())

    tk.Label(
        current_page,
        text="Reason",
        font=("Segoe UI", 10, "bold"),
        bg=theme["bg"],
        fg=theme["text"]
    ).pack(anchor="w", pady=(12, 5))

    reason = tk.StringVar(value="Leakage")

    ttk.Combobox(
        current_page,
        textvariable=reason,
        values=["Leakage", "Tap left running", "Overflow", "Other"],
        state="readonly",
        font=("Segoe UI", 11)
    ).pack(fill="x", ipady=5)

    amount_entry = make_entry(current_page, "Estimated Wastage (Litres)")

    def save_wastage():
        date = date_entry.get().strip()

        try:
            datetime.strptime(date, "%d-%m-%Y")
            amount = float(amount_entry.get())
            if amount <= 0:
                raise ValueError
        except ValueError:
            messagebox.showerror(
                "Invalid Input",
                "Enter a valid date and an amount greater than zero.",
                parent=root
            )
            return

        record = {
            "date": date,
            "reason": reason.get(),
            "wastage": amount
        }

        main.wastage_records.append(record)
        main.save_wastage(record)

        messagebox.showinfo(
            "Saved",
            "Water wastage recorded successfully.",
            parent=root
        )
        show_dashboard()

    make_button(
        current_page,
        "Save Wastage",
        save_wastage,
        theme["accent"]
    ).pack(anchor="w", pady=20)


# ==========================================================
# VIEW WATER WASTAGE
# ==========================================================

def view_wastage_page():
    clear_content()
    page_heading("Water Wastage Records", "Review your recorded water wastage.")

    table = ttk.Treeview(
        current_page,
        columns=("date", "reason", "amount"),
        show="headings"
    )

    table.heading("date", text="Date")
    table.heading("reason", text="Reason")
    table.heading("amount", text="Wastage (Litres)")

    table.column("date", width=150)
    table.column("reason", width=200)
    table.column("amount", width=180)

    table.pack(fill="both", expand=True)

    for record in reversed(main.wastage_records):
        table.insert(
            "",
            "end",
            values=(
                record.get("date", ""),
                record.get("reason", ""),
                record.get("wastage", 0)
            )
        )


# ==========================================================
# WATER-SAVING SUGGESTIONS
# ==========================================================

def suggestions_page():
    clear_content()
    page_heading("Water Saving Suggestions", "Practical ways to reduce consumption.")

    suggestions = []

    if main.usage_records:
        totals = {}

        for record in main.usage_records:
            category_name = record["category"]
            totals[category_name] = (
                totals.get(category_name, 0) + float(record["usage"])
            )

        highest = max(totals, key=totals.get)

        suggestions.append(
            f"Your highest recorded usage category is {highest}."
        )

        tips = {
            "Bathing": [
                "Take shorter showers or baths.",
                "Turn off the tap while using soap."
            ],
            "Kitchen": [
                "Avoid leaving the tap running.",
                "Reuse suitable water for cleaning plants."
            ],
            "Laundry": [
                "Wash full loads when possible.",
                "Avoid unnecessary washing cycles."
            ],
            "Toilet": [
                "Check for leaking toilet tanks.",
                "Avoid unnecessary flushing."
            ],
            "Gardening": [
                "Water plants during cooler hours.",
                "Avoid overwatering."
            ],
            "Cleaning": [
                "Use only the water you need.",
                "Reuse suitable water where possible."
            ],
            "Other": [
                "Review other activities for avoidable water use."
            ]
        }

        suggestions.extend(tips.get(highest, tips["Other"]))

    for record in main.wastage_records:
        reason = record.get("reason")

        if reason == "Leakage":
            suggestions.append("Repair leaking taps and pipes.")
        elif reason == "Tap left running":
            suggestions.append("Turn off taps immediately after use.")
        elif reason == "Overflow":
            suggestions.append("Avoid overfilling tanks and containers.")
        elif reason == "Other":
            suggestions.append("Identify and prevent the cause of wastage.")

    if not suggestions:
        suggestions.append(
            "Add water usage or wastage records to receive tailored suggestions."
        )

    for index, suggestion in enumerate(suggestions, start=1):
        card = RoundedCard(current_page, content_padding=12)
        card.pack(fill="x", pady=5)

        tk.Label(
            card.content,
            text=f"{index}.  {suggestion}",
            font=("Segoe UI", 10),
            bg=theme["card"],
            fg=theme["text"],
            wraplength=750,
            justify="left"
        ).pack(anchor="w")


# ==========================================================
# THEME
# ==========================================================

def change_theme():
    global theme, dark_mode

    dark_mode = not dark_mode
    theme = DARK_THEME if dark_mode else LIGHT_THEME

    build_dashboard()


# ==========================================================
# MAIN DASHBOARD LAYOUT
# ==========================================================

def build_dashboard():
    global sidebar, content, theme_button, current_page

    for widget in root.winfo_children():
        widget.destroy()

    root.configure(bg=theme["bg"])
    root.minsize(980, 680)

    style = configure_ttk_style()

    shell = tk.Frame(root, bg=theme["bg"])
    shell.pack(fill="both", expand=True)
    _set_live_wallpaper(shell)

    header = tk.Frame(shell, bg=theme["card"], padx=22, pady=10,
                      highlightthickness=0)
    header.pack(fill="x")
    brand = tk.Frame(header, bg=theme["card"])
    brand.pack(side="left")
    if BootstrapIcon is not None:
        brand_icon = BootstrapIcon("droplet-fill", size=22, color=theme["accent"])
        tk.Label(brand, image=brand_icon, bg=theme["card"]).pack(side="left", padx=(0, 8))
    else:
        tk.Label(brand, text="◉", font=("Segoe UI Symbol", 17, "bold"),
                 bg=theme["card"], fg=theme["accent"]).pack(side="left", padx=(0, 8))
    tk.Label(brand, text="WaterWise", font=("Segoe UI", 16, "bold"),
             bg=theme["card"], fg=theme["text"]).pack(side="left")
    tk.Label(brand, text="  WATER USE MONITOR", font=("Segoe UI", 8, "bold"),
             bg=theme["card"], fg=theme["muted"]).pack(side="left", pady=(4, 0))

    right_tools = tk.Frame(header, bg=theme["card"])
    right_tools.pack(side="right")
    tk.Label(right_tools, text=datetime.now().strftime("%d %B %Y"),
             font=("Segoe UI", 9), bg=theme["card"],
             fg=theme["muted"]).pack(side="left", padx=(0, 12))
    theme_button = make_button(
        right_tools, "☾  Dark mode" if not dark_mode else "☀  Light mode",
        change_theme
    )
    theme_button.pack(side="left", padx=(0, 7))
    make_button(right_tools, "Log out", show_login).pack(side="left")

    navigation = [
        ("Overview", show_dashboard, "house"),
        ("Add usage", add_usage_page, "plus-lg"),
        ("History", view_usage_page, "clock-history"),
        ("Analysis", analysis_page, "bar-chart-line"),
        ("Target", target_page, "bullseye"),
        ("Status", target_status_page, "check-circle"),
        ("Wastage", add_wastage_page, "droplet"),
        ("Waste log", view_wastage_page, "clipboard-data"),
        ("Tips", suggestions_page, "lightbulb")
    ]
    nav = tk.Frame(shell, bg=theme["card"], padx=16, pady=6,
                   highlightthickness=1, highlightbackground=theme["border"])
    nav.pack(fill="x")
    nav_buttons = []

    def mark_active(active_button):
        for nav_button in nav_buttons:
            selected = nav_button is active_button
            base_color = theme["accent"] if selected else theme["card"]
            nav_button._tween_base_color = base_color
            if BootstrapIcon is not None:
                nav_icon = BootstrapIcon(
                    nav_button._icon_name, size=15,
                    color="#FFFFFF" if selected else theme["muted"]
                )
                nav_button._icon_image = nav_icon
                nav_button.configure(image=nav_icon)
            nav_button.configure(
                bg=base_color,
                fg="#FFFFFF" if selected else theme["muted"],
                font=("Segoe UI", 9, "bold" if selected else "normal")
            )

    for index, (label, action, icon_name) in enumerate(navigation):
        nav_icon = (BootstrapIcon(
            icon_name, size=15,
            color="#FFFFFF" if index == 0 else theme["muted"]
        ) if BootstrapIcon is not None else None)
        button = tk.Button(
            nav, text=label,
            command=action,
            image=nav_icon or "",
            compound="left" if nav_icon else "none",
            font=("Segoe UI", 9, "bold" if index == 0 else "normal"),
            bg=theme["accent"] if index == 0 else theme["card"],
            fg="#FFFFFF" if index == 0 else theme["muted"],
            activebackground=theme["button"], activeforeground=theme["text"],
            relief="flat", bd=0, cursor="hand2", padx=7, pady=8
        )
        button._icon_name = icon_name
        button._icon_image = nav_icon
        nav_buttons.append(button)
        button.configure(command=lambda a=action, b=button: (mark_active(b), a()))
        _bind_hover_tween(button, theme["accent"] if index == 0 else theme["card"])
        button.pack(side="left", fill="x", expand=True, padx=2)

    main_area = tk.Frame(shell, bg=theme["bg"])
    main_area.pack(fill="both", expand=True)
    content = tk.Frame(main_area, bg=theme["bg"], padx=24, pady=16)
    content.pack(fill="both", expand=True)

    style.configure(
        "Horizontal.TProgressbar",
        troughcolor=theme["button"],
        background=theme["success"],
        bordercolor=theme["button"],
        lightcolor=theme["success"],
        darkcolor=theme["success"],
        thickness=9
    )
    style.configure(
        "Treeview",
        background=theme["card"],
        fieldbackground=theme["card"],
        foreground=theme["text"],
        rowheight=34,
        borderwidth=0,
        font=("Segoe UI", 9)
    )
    style.configure(
        "Treeview.Heading",
        background=theme["button"],
        foreground=theme["text"],
        font=("Segoe UI", 9, "bold"),
        relief="flat"
    )
    style.map("Treeview",
              background=[("selected", theme["accent"])],
              foreground=[("selected", "#FFFFFF")])
    style.configure("TCombobox", padding=7, fieldbackground=theme["entry"],
                    foreground=theme["text"])
    style.map("TCombobox",
              fieldbackground=[("readonly", theme["entry"])],
              foreground=[("readonly", theme["text"])])

    show_dashboard()


# LOGIN SCREEN
# ==========================================================

def show_login():
    global login_window

    configure_ttk_style()
    root.withdraw()

    login_window = tk.Toplevel(root)
    login_window.title("WaterWise | Login")
    login_window.geometry("440x520")
    login_window.minsize(380, 450)
    login_window.configure(bg=theme["sidebar"])
    login_window.resizable(True, True)

    login_window.update_idletasks()
    screen_width = login_window.winfo_screenwidth()
    screen_height = login_window.winfo_screenheight()
    x = (screen_width - 440) // 2
    y = (screen_height - 520) // 2
    login_window.geometry(f"440x520+{x}+{y}")

    panel = tk.Frame(
        login_window,
        bg=theme["card"],
        padx=35,
        pady=30
    )
    panel.pack(fill="both", expand=True, padx=25, pady=25)

    if BootstrapIcon is not None:
        login_icon = BootstrapIcon("droplet-fill", size=42, color=theme["accent"])
        tk.Label(panel, image=login_icon, bg=theme["card"]).pack(pady=(10, 0))
    else:
        tk.Label(
            panel,
            text="◉",
            font=("Segoe UI Symbol", 38),
            bg=theme["card"],
            fg=theme["accent"]
        ).pack(pady=(10, 0))

    tk.Label(
        panel,
        text="WaterWise",
        font=("Segoe UI", 25, "bold"),
        bg=theme["card"],
        fg=theme["text"]
    ).pack(pady=(0, 5))

    tk.Label(
        panel,
        text="Water Usage Monitor",
        font=("Segoe UI", 11),
        bg=theme["card"],
        fg=theme["muted"]
    ).pack(pady=(0, 25))

    tk.Label(
        panel,
        text="Username",
        font=("Segoe UI", 10, "bold"),
        bg=theme["card"],
        fg=theme["text"]
    ).pack(anchor="w")

    username_entry = tk.Entry(
        panel,
        font=("Segoe UI", 12),
        bg=theme["entry"],
        fg=theme["text"],
        insertbackground=theme["text"],
        relief="flat",
        highlightthickness=1,
        highlightbackground=theme["border"],
        highlightcolor=theme["accent"]
    )
    username_entry.pack(fill="x", ipady=10, pady=(7, 15))

    tk.Label(
        panel,
        text="Password",
        font=("Segoe UI", 10, "bold"),
        bg=theme["card"],
        fg=theme["text"]
    ).pack(anchor="w")

    password_entry = tk.Entry(
        panel,
        font=("Segoe UI", 12),
        bg=theme["entry"],
        fg=theme["text"],
        insertbackground=theme["text"],
        show="*",
        relief="flat",
        highlightthickness=1,
        highlightbackground=theme["border"],
        highlightcolor=theme["accent"]
    )
    password_entry.pack(fill="x", ipady=10, pady=(7, 20))

    def attempt_login(event=None):
        username = username_entry.get().strip()
        password = password_entry.get()

        if authentication.verify_login(username, password):
            login_window.destroy()
            build_dashboard()
            root.deiconify()
            root.state("zoomed")
            root.lift()
            root.focus_force()
            show_opening_video()
        else:
            messagebox.showerror(
                "Login Failed",
                "Incorrect username or password.",
                parent=login_window
            )
            password_entry.delete(0, tk.END)
            password_entry.focus_set()

    tk.Button(
        panel,
        text="LOGIN",
        command=attempt_login,
        font=("Segoe UI", 11, "bold"),
        bg=theme["accent"],
        fg="#FFFFFF",
        activebackground=theme["accent"],
        activeforeground="#FFFFFF",
        relief="flat",
        cursor="hand2",
        pady=12
    ).pack(fill="x")

    tk.Label(
        panel,
        text="Secure access to your WaterWise dashboard",
        font=("Segoe UI", 8),
        bg=theme["card"],
        fg=theme["muted"]
    ).pack(pady=(18, 0))

    username_entry.focus_set()
    login_window.bind("<Return>", attempt_login)

    login_window.protocol(
        "WM_DELETE_WINDOW",
        lambda: close_application()
    )


def close_application():
    try:
        root.destroy()
    except tk.TclError:
        pass


#Application Starter

show_login()
root.mainloop()

