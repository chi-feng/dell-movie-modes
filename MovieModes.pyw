import ctypes as c, sys, time

u = c.windll.user32
I = c.c_uint32


def api(v):
    if v:
        raise OSError(v, "Display configuration error")


def display():
    n, m = I(), I()
    api(u.GetDisplayConfigBufferSizes(2, c.byref(n), c.byref(m)))
    p = (I * (18 * n.value))()
    modes = (I * (16 * m.value))()
    api(u.QueryDisplayConfig(2, c.byref(n), p, c.byref(m), modes, None))
    if n.value != 1:
        raise RuntimeError("Only one active display supported")
    t = p[5:8]
    info = (I * 105)(2, 420, *t)
    api(u.DisplayConfigGetDeviceInfo(info))
    if "U4025QW" not in c.wstring_at(c.addressof(info) + 36, 64):
        raise RuntimeError("Dell U4025QW required")
    return t, p[2]


def target():
    return display()[0]


def status():
    a = (I * 9)(15, 36, *target())
    api(u.DisplayConfigGetDeviceInfo(a))

    return a[8]


import winreg as reg, subprocess as sp, os
from ctypes import wintypes as w
from pathlib import Path
from tkinter import Tk, Label, Button, filedialog, messagebox

player = Path(r"C:\Program Files (x86)\K-Lite Codec Pack\MPC-HC64\mpc-hc64.exe")
vr = r"Software\MPC-BE Filters\MPC Video Renderer"


def idle():
    if (
        b"mpc-hc64.exe"
        in sp.check_output(
            ["tasklist.exe", "/fi", "imagename eq mpc-hc64.exe"],
            creationflags=sp.CREATE_NO_WINDOW,
        ).lower()
    ):
        raise RuntimeError("Close MPC-HC first, then try again.")


def renderer_selected():
    try:
        with reg.OpenKey(
            reg.HKEY_CURRENT_USER, r"Software\MPC-HC\MPC-HC\Settings"
        ) as k:
            return reg.QueryValueEx(k, "DSVidRen")[0] == 14
    except OSError:
        return False


MODES = {"hdr": (1, 0), "auto": (1, 2), "p3": (0, 0)}


def policy():
    with reg.OpenKey(reg.HKEY_CURRENT_USER, vr) as k:
        pair = tuple(
            reg.QueryValueEx(k, name)[0]
            for name in ("HdrPassthrough", "HdrToggleDisplay")
        )
    return next((key for key, value in MODES.items() if value == pair), "custom")


def factory():
    t, source = display()
    luid = c.c_ulonglong(t[0] + (t[1] << 32))
    g = c.windll.mscms
    scope = I()
    api(g.ColorProfileGetDisplayUserScope(luid, source, c.byref(scope)))
    if scope.value != 1:
        raise RuntimeError("Enable per-user display profiles first.")

    def current():
        s = c.c_wchar_p()
        api(g.ColorProfileGetDisplayDefault(1, luid, source, 0, 8, c.byref(s)))
        try:
            return s.value
        finally:
            c.windll.kernel32.LocalFree(c.cast(s, c.c_void_p))

    name = "Dell_U4025QW_HDR_v4_MHC2.icm"
    if current() != name:
        api(g.ColorProfileSetDisplayDefaultAssociation(1, name, 0, 8, luid, source))
        if current() != name:
            raise RuntimeError("Check the Dell factory HDR profile in Windows.")


def renderer(mode):
    hdr, toggle = MODES[mode]
    with reg.CreateKeyEx(reg.HKEY_CURRENT_USER, vr, 0, reg.KEY_SET_VALUE) as k:
        for name, v in dict(
            HdrPassthrough=int(hdr),
            HdrToggleDisplay=toggle,
            DisplayNits=90,
            UseD3D11=1,
            HdrPreferDoVi=0,
            ConvertToSdr=1,
        ).items():
            reg.SetValueEx(k, name, 0, reg.REG_DWORD, v)


def switch(kind, on):
    api(u.DisplayConfigSetDeviceInfo((I * 6)(kind, 24, *target(), int(on))))
    time.sleep(1.8)


def preset():
    target()
    d = c.windll.dxva2
    u.MonitorFromPoint.restype = w.HANDLE

    class PM(c.Structure):
        _fields_ = [("handle", w.HANDLE), ("desc", c.c_wchar * 128)]

    pm = PM()
    if not d.GetPhysicalMonitorsFromHMONITOR(
        w.HANDLE(u.MonitorFromPoint(w.POINT(0, 0), 1)), 1, c.byref(pm)
    ):
        raise RuntimeError("Enable Dell DDC/CI.")
    h = w.HANDLE(pm.handle)
    try:
        value = 61

        def read():
            v = I()
            for retry in range(6):
                if d.GetVCPFeatureAndVCPFeatureReply(
                    h, 226, None, c.byref(v), c.byref(I())
                ):
                    break
                time.sleep(0.5)
            else:
                raise RuntimeError("Unable to read Dell color preset.")
            return v.value

        if read() != value:
            if not d.SetVCPFeature(h, 240, 161):
                raise RuntimeError("Choose the Dell color preset manually.")
            time.sleep(2.2)
            if read() != value:
                raise RuntimeError("Check Dell color preset in Display Manager.")
    finally:
        d.DestroyPhysicalMonitor(h)

    class Dev(c.Structure):
        _fields_ = [
            ("size", w.DWORD),
            ("name", c.c_wchar * 32),
            ("desc", c.c_wchar * 128),
            ("flags", w.DWORD),
            ("id", c.c_wchar * 128),
            ("key", c.c_wchar * 128),
        ]

    a = Dev()
    a.size = c.sizeof(a)
    if (
        not u.EnumDisplayDevicesW(r"\\.\DISPLAY1", 0, c.byref(a), 0)
        or "U4025QW" not in a.desc
    ):
        raise RuntimeError("Check the primary display.")
    icm = "Dell_U4025QW_DisplayP3_V2.icm"
    if not c.windll.mscms.WcsSetDefaultColorProfile(1, a.key, 0, 0, 0, icm):
        raise RuntimeError("Check the Dell ICC profile in Windows.")


def configure(mode):
    if mode not in MODES:
        raise ValueError(mode)
    use_mpc = renderer_selected()
    if mode == "auto" and not use_mpc:
        raise RuntimeError(
            "Auto requires MPC Video Renderer. Select it in MPC-HC under "
            "Options > Playback > Output, then exit MPC-HC. "
            "Always HDR and Display P3 also work without it."
        )
    if use_mpc:
        idle()
    before = status()
    if mode != "p3":
        factory()
    try:
        if mode == "hdr":
            if before != 2:
                switch(16, True)
            if status() != 2:
                raise RuntimeError("Check Dell Smart HDR and Windows HDR support.")
        else:
            if before == 2:
                switch(16, False)
            if status() == 2:
                raise RuntimeError("Turn off Windows HDR first.")
            preset()
            if status() != 1:
                switch(17, True)
            if status() != 1:
                raise RuntimeError("Check Windows automatic color management.")
        if use_mpc:
            renderer(mode)
    except Exception:
        if (status() == 2) != (before == 2):
            switch(16, before == 2)
        if before != 2 and status() != before:
            switch(17, before == 1)
        raise


def movie(path):
    idle()
    if not player.is_file() or not Path(path).is_file():
        raise RuntimeError("Movie or MPC-HC unavailable.")
    sp.Popen([str(player), "/new", "/open", str(path)])


BASE = Path(__file__).resolve().parent
REPO = "https://github.com/chi-feng/dell-movie-modes"


def resource(name):
    path = BASE / name
    if not path.is_file():
        raise FileNotFoundError(f"Keep {name} beside MovieModes.pyw.")
    return path


def launch_lab():
    for name in ("dx11.py", "lab.hlsl"):
        resource(name)
    sp.Popen([sys.executable, "-I", str(resource("DisplayLab.pyw"))])


def video_options():
    with reg.OpenKey(reg.HKEY_CURRENT_USER, vr) as key:

        def value(name):
            try:
                return reg.QueryValueEx(key, name)[0]
            except FileNotFoundError:
                return 0

        return value("VPSuperResolution"), value("VPRTXVideoHDR")


def set_video_options(vsr, hdr):
    if vsr not in range(5) or hdr not in (0, 1):
        raise ValueError("Unknown renderer settings")
    idle()
    if not renderer_selected():
        raise RuntimeError("Select MPC Video Renderer in MPC-HC first.")
    with reg.OpenKey(reg.HKEY_CURRENT_USER, vr, 0, reg.KEY_SET_VALUE) as key:
        reg.SetValueEx(key, "VPSuperResolution", 0, reg.REG_DWORD, vsr)
        reg.SetValueEx(key, "VPRTXVideoHDR", 0, reg.REG_DWORD, hdr)


def gui():
    import tkinter as tk

    root = Tk()
    root.title("Movie Modes")
    bg = "#101c27"
    root.configure(bg=bg, padx=24, pady=18)
    root.resizable(False, False)

    def label(t, size=10, color="#b4c8d7", gap=4):
        a = Label(
            root, text=t, bg=bg, fg=color, font=("Segoe UI", size), justify="left"
        )
        a.pack(anchor="w", pady=(gap, 3))
        return a

    label("DELL U4025QW    /    MPC-HC", 10, "#83dfcc")
    state = label("Checking display...", 18, "white")

    label("Choose your Smart HDR preset on the Dell. Close MPC-HC to switch.")
    player_state = label("")

    def update():
        try:
            signal = ["SDR", "Wide gamut SDR", "HDR"][status()]
            state.config(text=f"Windows   /   {signal} signal", fg="white")
        except Exception:
            state.config(text="Display unavailable", fg="#ffbd86")
        if not renderer_selected():
            player_state.config(
                text="Display only   /   Auto requires MPC Video Renderer"
            )
            return
        try:
            name = {
                "hdr": "HDR passthrough",
                "auto": "Auto",
                "p3": "Convert to SDR",
                "custom": "Custom",
            }[policy()]
        except OSError:
            name = "Select a mode to configure playback"
        player_state.config(text=f"MPC Video Renderer   /   {name}")

    def poll():
        update()
        root.after(2500, poll)

    def open_movie():
        path = filedialog.askopenfilename(
            parent=root,
            title="Choose a movie",
            filetypes=[
                ("Video", "*.mp4 *.mkv *.m2ts *.mov *.ts"),
                ("All files", "*.*"),
            ],
        )
        if path:
            movie(path)

    def run(fn, hide):
        try:
            if hide:
                root.withdraw()
            fn()
        except Exception as e:
            root.deiconify()
            messagebox.showerror("Movie Modes", str(e), parent=root)
        finally:
            if hide:
                root.deiconify()
            update()

    def row(items, accent=False):
        bar = tk.Frame(root, bg=bg)
        bar.pack(fill="x", pady=3)
        for i, (key, name, fn, hide) in enumerate(items):
            bar.columnconfigure(i, weight=1, uniform="cells")
            action = lambda f=fn, h=hide: run(f, h)
            b = Button(
                bar,
                text=key + "    " + name,
                command=action,
                anchor="w",
                padx=11,
                pady=8,
                relief="flat",
                font=("Segoe UI", 10),
                bg="#83dfcc" if accent else "#203b4c",
                fg="#102431" if accent else "white",
                activebackground="#b2eddf",
                cursor="hand2",
            )
            b.grid(row=0, column=i, sticky="ew", padx=(6 if i else 0, 0))
            root.bind("<" + key + ">", lambda event, a=action: a())

    row(
        [
            ("1", "Always HDR", lambda: configure("hdr"), False),
            ("2", "Auto", lambda: configure("auto"), False),
            ("3", "Display P3", lambda: configure("p3"), False),
        ]
    )
    label("Auto switches for HDR video in MPC and returns to SDR on close.")
    row([("O", "Open movie...", open_movie, False)], True)
    root.bind("o", lambda e: run(open_movie, False))

    def rtx():
        if not renderer_selected():
            raise RuntimeError("Select MPC Video Renderer in MPC-HC first.")
        vsr, hdr = video_options()
        win = tk.Toplevel(root)
        win.title("MPC Video Renderer   /   RTX")
        win.transient(root)
        win.configure(bg=bg, padx=20, pady=16)

        def note(text):
            tk.Label(
                win, text=text, fg="white", bg=bg, font=("Segoe UI", 10), justify="left"
            ).pack(anchor="w", pady=4)

        note("Request Super Resolution for sources up to")
        names = ["Off", "SD", "720p", "1080p", "1440p"]
        selected = tk.StringVar(win, value=names[vsr] if vsr in range(5) else "Off")
        tk.OptionMenu(win, selected, *names).pack(fill="x")
        convert = tk.IntVar(win, value=int(bool(hdr)))
        tk.Checkbutton(
            win,
            text="Request RTX Video HDR for SDR sources",
            variable=convert,
            bg=bg,
            fg="white",
            selectcolor=bg,
            activebackground=bg,
            activeforeground="white",
            font=("Segoe UI", 10),
        ).pack(anchor="w", pady=10)
        note(
            "Try 1080p first with Video HDR unchecked.\nEnable the matching feature in NVIDIA settings.\nThese are player requests. Driver activation can vary.\nClose MPC before saving. Reopen your video to test."
        )

        def save():
            try:
                set_video_options(names.index(selected.get()), convert.get())
            except Exception as e:
                messagebox.showerror("RTX", str(e), parent=win)
                return
            win.destroy()

        tk.Button(
            win,
            text="Save player settings",
            command=save,
            relief="flat",
            pady=7,
            bg="#83dfcc",
        ).pack(fill="x", pady=8)
        win.grab_set()

    row(
        [
            ("8", "Display Lab  /  Direct3D", launch_lab, False),
            ("9", "RTX video options", rtx, False),
        ]
    )
    label("TESTS   /   CURRENT MODE", 10, "#83dfcc", 15)
    row(
        [
            ("4", "SDR blacks", lambda: movie(resource("SDR-steps.mp4")), False),
            ("5", "HDR steps", lambda: movie(resource("HDR-steps.mp4")), False),
        ]
    )
    row(
        [
            ("6", "HDR reds", lambda: movie(resource("HDR-red.mp4")), False),
            (
                "7",
                "Browser reds",
                lambda: os.startfile(resource("Red-check.html")),
                False,
            ),
        ]
    )
    label("Close MPC between clips. Press Ctrl+J in MPC for signal details.")
    label("RESOURCES", 10, "#83dfcc", 14)
    row(
        [
            (
                "F1",
                "Guide",
                lambda: os.startfile(resource("Playback-guide.txt")),
                False,
            ),
            ("F2", "Files", lambda: os.startfile(BASE), False),
            ("F3", "GitHub", lambda: os.startfile(REPO), False),
        ]
    )
    label("Press the key shown on each button while this window is active.")
    poll()
    root.mainloop()


if __name__ == "__main__":
    try:
        if len(sys.argv) == 1:
            gui()
        elif sys.argv[1] in ("--p3", "--auto", "--hdr"):
            configure(sys.argv[1][2:])
        else:
            movie(sys.argv[1])
    except Exception as e:
        if sys.stdout is not None:
            raise
        messagebox.showerror("Movie Modes", str(e))
