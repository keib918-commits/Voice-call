# -*- coding: utf-8 -*-
"""Voice call window: an animation ("strands of light") above the live transcript of the call.

Dark and slightly transparent, black/charcoal + orange, stays on top while the call is on. The picture is a
motion, not an object:
  listening  the strands loosen and spread: everything is taken in, nothing is ordered yet
  thinking   the strands are drawn together, orbit by orbit, into a few bundles
  speaking   they fall into one grain and the whole figure resonates with the voice
  standby    the bundles keep turning slowly, dimmed

How it is drawn: 1,700 points travel on circular orbits in 3D. Each has a scattered orbit of its own and an
ordered one shared with its bundle; an "order" value driven by the call state blends the two. Frames are
accumulated with a decay, so every point leaves a short trail and the orbits read as strands (numpy).

engine.py writes data\\call_state.json (state + the loudness envelope of the sentence being spoken).
Needs numpy: run with the voice-call virtual environment (show_transcript.ps1 does).
The same picture is drawn by phone_call.html.
Usage: pythonw transcript_viewer.pyw <path to transcript.md>
"""
import json
import math
import os
import sys
import time
import tkinter as tk
from tkinter import font as tkfont

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.insert(0, HERE)
import vc_platform  # noqa: E402
import vc_settings  # noqa: E402

PATH = sys.argv[1] if len(sys.argv) > 1 else ""
STATE_FILE = str(vc_settings.DATA_DIR / "call_state.json")
POLL_MS = 300
SETTINGS = vc_settings.load()
AI_NAME = str(SETTINGS["assistant_name"])
USER_NAME = str(SETTINGS["user_title"])

BG = (13, 13, 15)          # near black
PANEL = (21, 21, 23)       # charcoal
LINE = (40, 40, 44)
TEXT = (233, 228, 220)
SUB = (141, 135, 127)
ORANGE = (255, 122, 26)
DEEP = (194, 80, 10)
AMBER = (255, 184, 107)
HOT = (255, 243, 230)

# captions in the configured language (settings.json "language")
_WAKE = SETTINGS["wake_words"][0]
CAPTION = {s: vc_settings.text(SETTINGS, "cap_" + s, wake=_WAKE, q=vc_settings._quote_particle(_WAKE))
           for s in ("speaking", "listening", "hearing", "thinking", "standby", "idle")}


def hexc(c):
    return "#%02x%02x%02x" % (int(c[0]), int(c[1]), int(c[2]))


# colours as numbers for the picture
NBG = np.array(BG, np.float32) / 255
NORANGE = np.array(ORANGE, np.float32) / 255
NAMBER = np.array(AMBER, np.float32) / 255
NDEEP = np.array(DEEP, np.float32) / 255
# how ordered the strands are in each call state (0 = every strand on its own orbit, 1 = one grain)
ORDER = {"speaking": 0.97, "thinking": 0.70, "listening": 0.22, "hearing": 0.06, "standby": 0.55, "idle": 0.45}


def unit_rows(v):
    return v / np.maximum(np.linalg.norm(v, axis=1, keepdims=True), 1e-6)


class Strands:
    def __init__(self, n=1700, bundles=3):
        rng = np.random.default_rng(3)
        self.n = n
        self.a0 = unit_rows(rng.normal(size=(n, 3)).astype(np.float32))       # each point's own, scattered orbit axis
        self.k = rng.integers(0, bundles, n)                                  # the bundle it joins when ordered
        self.spread = (rng.normal(size=(n, 3)) * 0.035).astype(np.float32)   # a bundle is a band, not a hairline
        self.r0 = (0.60 + 0.42 * rng.random(n) ** 0.7).astype(np.float32)
        self.rk = np.array([0.98, 0.80, 0.62], np.float32)[self.k] + (rng.normal(size=n) * 0.018).astype(np.float32)
        self.phi = (rng.random(n) * 6.2832).astype(np.float32)
        self.w = ((0.55 + 0.5 * rng.random(n)) * np.where(rng.random(n) < 0.5, 1, -1)).astype(np.float32)
        self.wk = np.array([0.9, -1.15, 1.45], np.float32)[self.k]           # a bundle turns as one
        self.tw = (rng.random(n) * 6.2832).astype(np.float32)
        self.order = 0.4
        self.level = 0.0
        self.t = 0.0
        self.yaw = 0.0
        self.acc = None
        self.size = None

    def bundle_axes(self):
        t = self.t                                                           # three axes that precess slowly
        ax = np.array([[math.sin(0.21 * t) * 0.35, 1.0, math.cos(0.17 * t) * 0.35],
                       [1.0, math.sin(0.19 * t + 1.0) * 0.45, math.cos(0.23 * t) * 0.45],
                       [math.cos(0.15 * t + 2.0) * 0.5, math.sin(0.18 * t) * 0.5, 1.0]], np.float32)
        return unit_rows(ax)

    def _backdrop(self, w, h):
        """Background behind the animation: orange at 5% fading down from the top and a 10% soft glow behind the
        figure. Same numbers as the phone page's shader."""
        if getattr(self, "_bgkey", None) != (w, h):
            top = np.linspace(1.0, 0.0, h, dtype=np.float32)[:, None]            # 1 at the top edge
            qx = np.linspace(-1.0, 1.0, w, dtype=np.float32)[None, :] * (w / h)
            qy = np.linspace(-1.0, 1.0, h, dtype=np.float32)[:, None]
            tint = 0.05 * np.clip((top - 0.5) / 0.5, 0, 1) + 0.10 * np.exp(-(qx * qx + qy * qy) / 0.77)
            tint = tint[..., None].astype(np.float32)
            self._bgimg = NBG * (1.0 - tint) + np.array([1.0, 0.478, 0.102], np.float32) * tint
            self._bgkey = (w, h)
        return self._bgimg

    def render(self, w, h, state, drive, dt):
        w, h = max(64, w - w % 4), max(64, h - h % 4)
        if self.size != (w, h):
            self.size = (w, h)
            self.acc = np.zeros((h, w, 3), np.float32)
        self.level += (drive - self.level) * (0.5 if drive > self.level else 0.12)
        lv = self.level
        self.t += dt
        t = self.t
        self.order += (ORDER.get(state, 0.45) - self.order) * min(1.0, dt * (2.4 if state == "speaking" else 1.1))
        q = self.order
        qs = q * q * (3 - 2 * q)                                             # ease

        axis = unit_rows(self.a0 * (1 - qs) + (self.bundle_axes()[self.k] + self.spread) * qs)
        ref = np.where(np.abs(axis[:, 1:2]) < 0.9, np.array([[0, 1, 0]], np.float32), np.array([[1, 0, 0]], np.float32))
        u = unit_rows(np.cross(axis, ref))
        v = np.cross(axis, u)
        speed = {"standby": 0.45, "idle": 0.4, "listening": 0.8, "hearing": 0.9, "thinking": 1.35}.get(state, 1.0 + 0.8 * lv)
        self.phi += (self.w * (1 - qs) + self.wk * qs) * speed * dt
        r = self.r0 * (1 - qs) + self.rk * qs
        # the voice: a wave runs round every orbit, so an ordered figure resonates as a whole
        r = r * (1.0 + (0.020 + 0.085 * lv) * np.sin(5.0 * self.phi - 7.0 * t + self.k * 2.1) * qs
                 + 0.035 * (1 - qs) * np.sin(1.1 * t + self.tw))
        if state == "hearing":
            r = r * (0.96 + 0.05 * np.sin(2.4 * t + self.tw))                 # taking in: a slow inward breathing
        p = (np.cos(self.phi)[:, None] * u + np.sin(self.phi)[:, None] * v) * r[:, None]

        self.yaw += (0.07 + 0.10 * lv) * dt
        cy_, sy_, pitch = math.cos(self.yaw), math.sin(self.yaw), 0.34 + 0.06 * math.sin(0.23 * t)
        cp, sp = math.cos(pitch), math.sin(pitch)
        x1, z1 = p[:, 0] * cy_ + p[:, 2] * sy_, -p[:, 0] * sy_ + p[:, 2] * cy_
        y2, z2 = p[:, 1] * cp - z1 * sp, p[:, 1] * sp + z1 * cp
        R = min(w, h) * 0.39
        s = 3.3 / (3.3 + z2)
        sx, sy = w / 2 + x1 * s * R, h / 2 - y2 * s * R
        depth = np.clip((1.15 - z2) / 2.3, 0, 1)

        crest = np.clip(np.sin(5.0 * self.phi - 7.0 * t + self.k * 2.1), 0, 1) ** 3 * qs
        inten = (0.07 + 0.93 * depth ** 1.8) * (0.105 - 0.015 * qs + 0.11 * lv + 0.22 * crest * (0.3 + lv))
        heat = np.clip(0.15 + 0.9 * crest * (0.4 + lv) + 0.3 * lv, 0, 1)[:, None]
        col = NORANGE * (1 - heat) + NAMBER * heat
        col = NDEEP * (1 - depth[:, None]) * 0.9 + col * (0.1 + 0.9 * depth[:, None])
        val = col * inten[:, None]

        ix, iy = np.rint(sx).astype(np.int32), np.rint(sy).astype(np.int32)
        ok = (ix > 2) & (ix < w - 3) & (iy > 2) & (iy < h - 3)
        ix, iy, val = ix[ok], iy[ok], val[ok]
        idx = np.concatenate([iy * w + ix, iy * w + ix + 1, iy * w + ix - 1, (iy + 1) * w + ix, (iy - 1) * w + ix])
        wts = np.concatenate([val, val * 0.38, val * 0.38, val * 0.38, val * 0.38])
        new = np.empty((h * w, 3), np.float32)
        for c in range(3):
            new[:, c] = np.bincount(idx, weights=wts[:, c], minlength=h * w)[: h * w]
        # trails: yesterday's light fades, today's is added - the orbits become strands
        self.acc *= math.exp(-dt / (0.30 if state in ("standby", "idle") else 0.22))
        self.acc += new.reshape(h, w, 3)
        buf = self.acc.copy()
        small = buf.reshape(h // 4, 4, w // 4, 4, 3).mean(axis=(1, 3))
        for _ in range(2):
            small = (small + np.roll(small, 1, 0) + np.roll(small, -1, 0) + np.roll(small, 1, 1) + np.roll(small, -1, 1)) / 5.0
        buf += np.repeat(np.repeat(small, 4, axis=0), 4, axis=1) * 1.6
        out = 1.0 - np.exp(-buf * 2.6)
        bg = self._backdrop(w, h)
        img = bg + out * (1.0 - bg)
        return w, h, b"P6 %d %d 255\n" % (w, h) + (np.clip(img, 0, 1) * 255).astype(np.uint8).tobytes()


def dark_title_bar(root):
    vc_platform.dark_title_bar(root)   # Windows 10/11 only; nothing elsewhere


def main():
    root = tk.Tk()
    call_dir = os.path.dirname(os.path.abspath(PATH))      # ...\calls\<project>\<date_time>\transcript.md
    project = os.path.basename(os.path.dirname(call_dir)) or "통화"
    root.title("%s — %s" % (AI_NAME, project))
    root.geometry("460x780+40+40")
    root.minsize(340, 520)
    root.configure(bg=hexc(BG))
    root.attributes("-topmost", True)                      # stays above the editor while the call is on
    root.attributes("-alpha", 0.92)
    dark_title_bar(root)
    fam = next((f for f in vc_platform.ui_fonts() if f in tkfont.families()), "TkDefaultFont")

    canvas = tk.Canvas(root, bg=hexc(BG), highlightthickness=0, height=330)
    canvas.pack(side="top", fill="x")
    picture = canvas.create_image(0, 0, anchor="nw")
    caption = tk.Label(root, text=CAPTION["idle"], bg=hexc(BG), fg=hexc(SUB), font=(fam, 10))
    caption.pack(side="top", fill="x", pady=(0, 4))
    alert = tk.Label(root, text="", bg=hexc(BG), fg=hexc(HOT), font=(fam, 10, "bold"), wraplength=420)
    alert.pack(side="top", fill="x", pady=(0, 6))        # speaker warning from the engine (e.g. Bluetooth dropped)
    tk.Frame(root, bg=hexc(LINE), height=1).pack(side="top", fill="x")
    text = tk.Text(root, wrap="word", font=(fam, 12), bg=hexc(PANEL), fg=hexc(TEXT), padx=16, pady=12, spacing3=8,
                   relief="flat", borderwidth=0, highlightthickness=0, insertwidth=0, cursor="arrow",
                   selectbackground=hexc(DEEP), selectforeground=hexc(HOT))
    text.pack(side="top", fill="both", expand=True)
    text.tag_configure("who_ai", foreground=hexc(SUB), font=(fam, 10))
    text.tag_configure("ai", foreground=hexc(TEXT))
    text.tag_configure("who_user", foreground=hexc(ORANGE), font=(fam, 10, "bold"))
    text.tag_configure("user", foreground=hexc(AMBER))
    text.tag_configure("note", foreground=hexc(SUB), font=(fam, 10))

    orb = Strands()
    st = {"sig": None, "state": "idle", "data": {}, "mt": 0.0, "cap": "", "tick": 0, "last": time.time(), "img": None}

    def read_state():
        try:
            mt = os.stat(STATE_FILE).st_mtime_ns
            if mt != st["mt"]:
                st["mt"] = mt
                with open(STATE_FILE, encoding="utf-8") as fh:
                    st["data"] = json.load(fh)
        except (OSError, ValueError):
            return
        d = st["data"]
        st["state"] = d.get("state", "idle") if time.time() - float(d.get("ts", 0)) < 1500 else "idle"

    def animate():
        st["tick"] += 1
        if st["tick"] % 2 == 0:
            read_state()
        state, d, now = st["state"], st["data"], time.time()
        dt = min(0.12, now - st["last"])
        st["last"] = now
        if state == "speaking":
            env = d.get("env") or []
            k = int((now - float(d.get("t0", now))) / float(d.get("step", 0.05)))
            drive = float(env[k]) if 0 <= k < len(env) else 0.10
        elif state == "hearing":
            drive = 0.46 + 0.14 * math.sin(now * 2.3) + 0.08 * math.sin(now * 5.1)
        elif state == "thinking":
            drive = 0.20 + 0.08 * math.sin(now * 2.0)
        elif state == "listening":
            drive = 0.12
        elif state == "standby":
            drive = 0.04
        else:
            drive = 0.02
        try:
            w, h, ppm = orb.render(canvas.winfo_width(), canvas.winfo_height(), state, max(0.0, min(1.0, drive)), dt)
            img = tk.PhotoImage(data=ppm, format="PPM")
            canvas.coords(picture, (canvas.winfo_width() - w) // 2, (canvas.winfo_height() - h) // 2)
            canvas.itemconfigure(picture, image=img)
            st["img"] = img                                # keep a reference or Tk drops the picture
        except tk.TclError:
            return
        except Exception:  # noqa: BLE001 - one bad frame must not freeze the window
            pass
        cap = CAPTION.get(state, "")
        if cap != st["cap"]:
            st["cap"] = cap
            caption.configure(text=cap, fg=hexc(ORANGE if state in ("speaking", "hearing") else SUB))
        warn = str(d.get("alert") or "") if state != "idle" else ""
        if warn != st.get("warn"):
            st["warn"] = warn
            alert.configure(text=("⚠ " + warn) if warn else "", bg=hexc(DEEP if warn else BG))
        # about thirty frames a second whenever the call is live (also while only listening: at eleven a second
        # the motion looked choppy); standby and idle run at half of that
        root.after(30 if state in ("speaking", "hearing", "thinking", "listening") else 60, animate)

    def refresh():
        try:
            s = os.stat(PATH)
            sig = (s.st_mtime_ns, s.st_size)
            if sig != st["sig"]:
                st["sig"] = sig
                with open(PATH, encoding="utf-8", errors="replace") as fh:
                    body = fh.read()
                text.configure(state="normal")
                text.delete("1.0", "end")
                user_p, ai_p = USER_NAME + ":", AI_NAME + ":"
                for line in body.splitlines():
                    if line.startswith(user_p):
                        text.insert("end", USER_NAME + "\n", "who_user")
                        text.insert("end", line[len(user_p):].strip() + "\n", "user")
                    elif line.startswith(ai_p):
                        text.insert("end", AI_NAME + "\n", "who_ai")
                        text.insert("end", line[len(ai_p):].strip() + "\n", "ai")
                    elif line.strip():
                        text.insert("end", line + "\n", "note")
                text.configure(state="disabled")
                text.see("end")
        except OSError:
            pass
        root.after(POLL_MS, refresh)

    refresh()
    animate()
    root.mainloop()


if __name__ == "__main__":
    main()
