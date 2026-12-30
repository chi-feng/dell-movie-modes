"""Optional GPU integration tests. Inspect actual D3D pixels before Present."""

import os
import struct
import unittest
import tkinter as tk
import ctypes as c
from dx11 import Surface, P, U, ref, invoke, void, release


def pixels(surface, mode, page, clock=0):
    w, h = 400, 240
    surface.draw(w, h, mode, page, 600, 150, 1, clock, present=False)
    tex, staging = P(), P()

    class Mapped(c.Structure):
        _fields_ = [("addr", P), ("pitch", U), ("depth", U)]

    data = Mapped()
    try:
        void(surface.rtv, 7, [P], ref(tex))  # ID3D11View::GetResource
        desc = (U * 11)(w, h, 1, 1, 10 if mode else 28, 1, 0, 3, 0, 0x20000, 0)
        invoke(surface.dev, 5, [P, P, P], desc, None, ref(staging))
        void(surface.ctx, 47, [P, P], staging, tex)
        invoke(surface.ctx, 14, [P, U, U, U, P], staging, 0, 1, 0, ref(data))
        try:
            raw = c.string_at(data.addr, data.pitch * h)
        finally:
            void(surface.ctx, 15, [P, U], staging, 0)

        def sample(x, y):
            return struct.unpack_from(
                "<4e" if mode else "4B",
                raw,
                int(y * h) * data.pitch + int(x * w) * (8 if mode else 4),
            )[:3]

        return sample
    finally:
        release(tex)
        release(staging)


@unittest.skipUnless(
    os.environ.get("LAB_GPU_TEST") == "1", "Opt in on a Windows GPU desktop"
)
class DisplayTests(unittest.TestCase):
    def setUp(self):
        window = tk.Tk()
        window.geometry("400x240")
        window.update()
        self.addCleanup(window.destroy)
        self.hwnd = window.winfo_id()

    def surface(self, hdr):
        obj = Surface(self.hwnd, hdr)
        self.addCleanup(obj.close)
        return obj

    def test_hdr(self):
        s = self.surface(True)
        white = pixels(s, 1, 4, 480)
        self.assertEqual(white(0.5, 0.5), (6, 6, 6))
        self.assertEqual(white(0.75, 0.5), (1.875,) * 3)
        sample = pixels(s, 1, 1)
        for i, nits in enumerate([50, 80, 100, 150, 203, 300, 400, 500, 600, 1000]):
            self.assertAlmostEqual(sample((i + 0.5) / 10, 0.7)[0] * 80, nits, delta=0.3)
        self.assertAlmostEqual(sample(0.35, 0.2)[0] * 80, 0.1, delta=0.001)
        color = pixels(s, 1, 2)
        self.assertLess(color(0.98, 0.25)[1], 0)
        for i in range(3):
            lum = lambda y: sum(
                a * b for a, b in zip(color(0.98, y), (0.2126, 0.7152, 0.0722))
            )
            self.assertAlmostEqual(lum(i / 3 + 0.08), lum(i / 3 + 0.25), delta=0.002)
        scene = pixels(s, 2, 0)
        maxima = [
            max(
                max(scene((i + offset + 0.5) / 400, (j + 0.5) / 240))
                for i in range(0, 200, 3)
                for j in range(0, 240, 3)
            )
            for offset in [0, 200]
        ]
        self.assertAlmostEqual(maxima[0] * 80, 150, delta=2)
        self.assertAlmostEqual(maxima[1] * 80, 600, delta=8)
        curve = pixels(s, 1, 3)
        self.assertGreater(curve(0.94, 0.95)[0], curve(0.94, 0.82)[0])

    def test_sdr(self):
        s = self.surface(False)
        self.assertEqual(pixels(s, 0, 4, 480)(0.5, 0.5), (255,) * 3)
        sample = pixels(s, 0, 1)
        self.assertEqual(sample(0.45, 0.7), (255, 255, 255))
        self.assertLess(sample(0.25, 0.7)[0], 255)
        self.assertEqual(sample(0.05, 0.2), (0, 0, 0))
        self.assertEqual(pixels(s, 0, 2)(0.98, 0.25)[1], 0)
