"""Interactive SDR / HDR checks. No changes to Windows, the driver, or MPC."""

import ctypes as c
import sys
import time
from pathlib import Path
import tkinter as tk
from tkinter import messagebox

sys.path.insert(0, str(Path(__file__).resolve().parent))
from dx11 import Surface

BG = "#10151d"
PANEL = "#202b38"
ACCENT = "#75e1cb"
TEXT = "#f1f5fc"
MUTE = "#b4c4d7"
TITLES = ["Scene", "Light steps", "Color", "Tone curve", "White"]
NOTES = [
    "Look at the sunlight on the water and the chrome sphere. Shadow detail should stay visible.",
    "Source levels in nits. Compare neighboring columns in each row. The thin strip at the bottom is a continuous gradient.",
    "Red, green and blue pairs. Upper row sRGB, lower row Display P3. Each pair shares luminance. Compare the right edges at 100%.",
    "Input 0–6× paper white, output 0–peak. Orange is the SDR shoulder, mint is HDR. Below are the corresponding ramps.",
    "Left and center should blend. Right is your paper white. Press D to match, R for the original reference. Compare in person.",
]


def white_level(device):
    """Match the DXGI output to its active DisplayConfig source, then read SDR_WHITE_LEVEL."""
    user = c.windll.user32
    U = c.c_uint32
    count, modecount = U(), U()
    if user.GetDisplayConfigBufferSizes(2, c.byref(count), c.byref(modecount)):
        return None
    paths = (U * (18 * count.value))()
    modes = (U * (16 * modecount.value))()
    if user.QueryDisplayConfig(
        2, c.byref(count), paths, c.byref(modecount), modes, None
    ):
        return None
    for n in range(count.value):
        path = paths[18 * n : 18 * n + 18]
        source = (U * 21)(1, 84, *path[:3])
        if user.DisplayConfigGetDeviceInfo(source):
            continue
        if c.wstring_at(c.addressof(source) + 20) != device:
            continue
        white = (U * 6)(11, 24, *path[5:8])
        if not user.DisplayConfigGetDeviceInfo(white) and white[5]:
            return round(white[5] * 0.08)
    return None


class Lab:
    def __init__(self, root):
        self.root = root
        root.title("Display Lab   /   Direct3D 11")
        root.configure(bg=BG)
        root.geometry(
            f"{min(1760,int(root.winfo_screenwidth()*.85))}x{min(1020,int(root.winfo_screenheight()*.85))}"
        )
        root.minsize(970, 600)
        self.mode = 0
        self.page = 0
        self.clock = 0
        self.playing = False
        self.surfaces = {}
        self.frames = {}
        self.dirty = True
        self.last = 0
        self.last_check = 0
        self.full = False

        def row():
            bar = tk.Frame(root, bg=BG)
            bar.pack(fill="x", padx=18, pady=6)
            return bar

        def label(parent, name, color=TEXT, size=10):
            item = tk.Label(parent, text=name, fg=color, bg=BG, font=("Segoe UI", size))
            item.pack(side="left", padx=(0, 14))
            return item

        def button(parent, name, action):
            item = tk.Button(
                parent,
                text=name,
                command=action,
                font=("Segoe UI", 10),
                padx=12,
                pady=5,
                relief="flat",
                bg=PANEL,
                fg=TEXT,
                activebackground=ACCENT,
                activeforeground=BG,
                cursor="hand2",
                takefocus=False,
            )
            item.pack(side="left", padx=(0, 5))
            return item

        bar = row()
        label(bar, "DISPLAY LAB", ACCENT, 13)
        self.signal = label(bar, "", MUTE)
        bar = row()
        self.mode_buttons = [
            button(bar, t, lambda i=i: self.choose(i))
            for i, t in enumerate(["S   SDR", "H   HDR", "B   Split"])
        ]
        label(bar, "   ")
        self.page_buttons = [
            button(bar, f"{i+1}   {t}", lambda i=i: self.select(i))
            for i, t in enumerate(TITLES)
        ]
        self.play = button(bar, "▶  Play", self.motion)
        self.hint = tk.Label(root, fg=TEXT, bg=BG, font=("Segoe UI", 10), pady=3)
        self.hint.pack(fill="x")
        self.top = tk.Frame(root, bg=BG)
        self.bottom = tk.Frame(root, bg=BG)
        for strip, levels in [
            (self.top, [0, 0.01, 0.03, 0.1, 0.2, 0.5, 1, 2, 4, 8]),
            (self.bottom, [50, 80, 100, 150, 203, 300, 400, 500, 600, 1000]),
        ]:
            for level in levels:
                tk.Label(
                    strip,
                    width=6,
                    text=f"{level:g}",
                    font=("Segoe UI", 10),
                    bg=BG,
                    fg=TEXT,
                ).pack(side="left", expand=True, fill="x", ipady=2)
        self.panel = tk.Frame(root, bg="#000000")
        self.panel.pack(fill="both", expand=True, padx=18, pady=4)
        self.patch = tk.Frame(
            self.panel, bg="white", borderwidth=0, highlightthickness=0
        )
        self.white = None
        self.panel.bind("<Configure>", lambda e: self.invalidate())
        self.note = tk.Label(
            root, fg=MUTE, bg=BG, font=("Segoe UI", 10), wraplength=1250, justify="left"
        )
        self.note.pack(padx=18, anchor="w")
        bar = row()
        self.sliders = []
        for name, a, b, step in [
            ("Paper white", 80, 480, 1),
            ("HDR peak", 300, 1500, 25),
            ("Color %", 0, 150, 5),
        ]:
            label(bar, name)
            slider = tk.Scale(
                bar,
                from_=a,
                to=b,
                resolution=step,
                orient="horizontal",
                length=155,
                command=lambda _: self.invalidate(),
                bg=BG,
                fg=TEXT,
                highlightthickness=0,
                troughcolor=PANEL,
                activebackground=ACCENT,
                sliderrelief="flat",
                takefocus=False,
            )
            slider.pack(side="left", padx=(0, 20), expand=True, fill="x")
            self.sliders.append(slider)
        self.match = button(bar, "D   Match white", self.match_white)
        button(bar, "R   Reset", self.reset)
        self.keys = label(
            row(),
            "Space   SDR / HDR        F   Fullscreen        Esc   Exit        •        Controls change this demo only",
            MUTE,
        )
        self.reset()
        root.update_idletasks()
        self.choose(0)
        if self.info.space == 12:
            self.choose(2)
        root.bind("<KeyPress>", self.key)
        root.protocol("WM_DELETE_WINDOW", root.destroy)
        self.tick()

    def key(self, event):
        key = event.keysym.lower()
        if key in ("1", "2", "3", "4", "5"):
            self.select(int(key) - 1)
        elif key in ("s", "h", "b"):
            self.choose("shb".index(key))
        elif key == "space":
            self.choose(1 if self.mode == 0 else 0)
        elif key == "p":
            self.motion()
        elif key == "d":
            self.match_white()
        elif key == "r":
            self.reset()
        elif key == "f" or (key == "escape" and self.full):
            self.full = not self.full
            self.root.attributes("-fullscreen", self.full)
        elif key == "escape":
            self.root.destroy()

    def invalidate(self):
        self.dirty = True

    def match_white(self):
        if self.white and 80 <= self.white <= 480:
            self.sliders[0].configure(state="normal")
            self.sliders[0].set(self.white)
            self.invalidate()

    def reset(self):
        for item in self.sliders:
            item.configure(state="normal")
        for item, value in zip(self.sliders, [150, 600, 100]):
            item.set(value)
        self.clock = 0
        self.playing = False
        self.play.configure(text="▶  Play")
        self.invalidate()

    def select(self, page):
        if page and self.mode == 2:
            self.choose(1)
        self.page = page
        if page == 1:
            self.top.pack(before=self.panel, fill="x", padx=18)
            self.bottom.pack(after=self.panel, fill="x", padx=18)
        else:
            self.top.pack_forget()
            self.bottom.pack_forget()
        self.invalidate()

    def motion(self):
        self.playing = not self.playing
        self.play.configure(text="Ⅱ  Pause" if self.playing else "▶  Play")
        self.select(0)

    def choose(self, mode):
        hdr = bool(mode)
        if (
            hdr
            and self.surfaces
            and self.surfaces[bool(self.mode)].output().space != 12
        ):
            self.hint.configure(
                text="Enable Windows HDR on this screen before selecting HDR or Split."
            )
            return
        if hdr not in self.surfaces:
            frame = tk.Frame(self.panel, bg="black")
            frame.place(x=0, y=0, relwidth=1, relheight=1)
            self.root.update_idletasks()
            self.frames[hdr] = frame
            self.surfaces[hdr] = Surface(frame.winfo_id(), hdr)
        self.mode = mode
        if mode == 2:
            self.select(0)
        self.frames[hdr].lift()
        self.info = self.surfaces[hdr].output()
        self.last_check = 0
        self.invalidate()

    def render(self):
        w, h = self.panel.winfo_width(), self.panel.winfo_height()
        if min(w, h) < 2:
            return
        paper, peak, sat = [item.get() for item in self.sliders]
        if peak < paper:
            peak = 25 * ((paper + 24) // 25)
            self.sliders[1].configure(state="normal")
            self.sliders[1].set(peak)
        if self.page == 4:
            self.patch.place(relx=0.125, rely=0.25, relwidth=0.25, relheight=0.5)
            self.patch.lift()
        else:
            self.patch.place_forget()
        self.match.configure(
            state="normal" if self.white and 80 <= self.white <= 480 else "disabled"
        )
        for group, index in [
            (self.mode_buttons, self.mode),
            (self.page_buttons, self.page),
        ]:
            for i, item in enumerate(group):
                item.configure(
                    bg=ACCENT if i == index else PANEL, fg=BG if i == index else TEXT
                )
        self.sliders[0].configure(
            state="disabled" if self.page == 1 and self.mode else "normal"
        )
        self.sliders[1].configure(state="normal" if self.page in (0, 3) else "disabled")
        self.sliders[2].configure(state="normal" if self.page in (0, 2) else "disabled")
        desc = self.info
        desktop = "HDR" if desc.space == 12 else "SDR"
        fmt = "FP16 scRGB" if self.mode else "8-bit sRGB"
        level = f"{self.white} nits" if self.white else "unavailable"
        self.signal.configure(
            text=f"Direct3D 11    /    {fmt}    •    Windows {desktop}    /    {desc.bpc} bpc    •    Peak {desc.peak:.0f} nits    •    SDR white {level}"
        )
        msg = [
            "SDR swap chain   •   Windows controls white brightness. Scene highlights roll off near white.",
            "HDR swap chain   •   Scene controls are in nits. Light steps bypass tone mapping.",
            f"LEFT    SDR reference   /   {paper} nits                           RIGHT    HDR   /   {peak} nits",
        ][self.mode]
        if self.page == 1 and self.mode == 0:
            msg = f"SDR simulation   •   {paper} maps to SDR white. Higher steps clip. Windows sets actual output."
        if self.page == 3:
            msg = f"Curve preview   /   0 to {paper*6} nits in   •   0 to {peak} nits out   •   Ramps clip at SDR white in S mode."
        if self.page == 2:
            msg = "Saturation increases left to right. Outside-sRGB values clip in SDR."
        if self.page == 4:
            msg = f"Windows white               /               Direct3D white   {level}               /               Paper   {paper} nits"
            if not self.white:
                msg = "SDR desktop or unknown white level. Comparing white codes only."
        self.hint.configure(text=msg)
        self.note.configure(text=NOTES[self.page], wraplength=w - 12)
        self.surfaces[bool(self.mode)].draw(
            w,
            h,
            self.mode,
            self.page,
            peak,
            paper,
            sat / 100,
            (self.white or paper) if self.page == 4 else self.clock,
        )
        self.dirty = False

    def tick(self):
        now = time.monotonic()
        if now - self.last_check > 2:
            self.info = self.surfaces[bool(self.mode)].output()
            self.white = white_level(self.info.name) if self.info.space == 12 else None
            if self.mode and self.info.space != 12:
                self.choose(0)
            self.last_check = now
            self.invalidate()
        if self.playing and not self.page and self.root.state() != "iconic":
            self.clock += min(0.1, now - self.last)
            self.invalidate()
        self.last = now
        if self.dirty:
            self.render()
        self.root.after(30, self.tick)

    def close(self):
        for s in self.surfaces.values():
            s.close()


if __name__ == "__main__":
    c.windll.user32.SetProcessDPIAware()
    root = tk.Tk()
    app = None

    def fail(t, e, tb):
        messagebox.showerror("Display Lab", str(e), parent=root)
        root.destroy()

    root.report_callback_exception = fail
    try:
        app = Lab(root)
        root.mainloop()
    except Exception as e:
        if sys.stderr is not None:
            raise
        messagebox.showerror("Display Lab", str(e))
    finally:
        if app:
            app.close()
