"""Small, Windows-only D3D11 binding. COM slots follow d3d11.h and dxgi1_4.h."""

import ctypes as c
from ctypes import wintypes as w
from pathlib import Path
import uuid

P, U, F = c.c_void_p, c.c_uint32, c.c_float
ref = c.byref


def slot(obj, index, result, *types):
    table = c.cast(obj, c.POINTER(c.POINTER(P))).contents
    return c.WINFUNCTYPE(result, P, *types)(table[index])


def check(hr):
    if hr < 0:
        raise OSError(f"DirectX error 0x{hr&0xffffffff:08X}")


def invoke(obj, index, types, *args):
    check(slot(obj, index, c.c_long, *types)(obj, *args))


def void(obj, index, types, *args):
    slot(obj, index, None, *types)(obj, *args)


def release(obj):
    if obj:
        slot(obj, 2, U)(obj)
        obj.value = None


def guid(value):
    return c.create_string_buffer(uuid.UUID(value).bytes_le)


def query(obj, value):
    result = P()
    invoke(obj, 0, [P, P], guid(value), ref(result))
    return result


class ChainDesc(c.Structure):
    _fields_ = [
        ("width", U),
        ("height", U),
        ("refresh", U * 2),
        ("format", U),
        ("scanline", U),
        ("scaling", U),
        ("samples", U * 2),
        ("usage", U),
        ("count", U),
        ("hwnd", P),
        ("windowed", U),
        ("effect", U),
        ("flags", U),
    ]


class OutputDesc(c.Structure):
    _fields_ = [
        ("name", c.c_wchar * 32),
        ("rect", w.RECT),
        ("attached", w.BOOL),
        ("rotation", U),
        ("monitor", P),
        ("bpc", U),
        ("space", U),
        ("primaries", F * 8),
        ("black", F),
        ("peak", F),
        ("full", F),
    ]


def shader(device, entry, profile, method):
    src = Path(__file__).with_name("lab.hlsl").read_bytes()
    blob, error, out = P(), P(), P()

    def address(b):
        return slot(b, 3, P)(b)

    try:
        hr = c.windll.d3dcompiler_47.D3DCompile(
            src,
            c.c_size_t(len(src)),
            None,
            None,
            None,
            entry,
            profile,
            0,
            0,
            ref(blob),
            ref(error),
        )
        if hr < 0 and error:
            raise RuntimeError(c.string_at(address(error)).decode(errors="replace"))
        check(hr)
        invoke(
            device,
            method,
            [P, c.c_size_t, P, P],
            address(blob),
            slot(blob, 4, c.c_size_t)(blob),
            None,
            ref(out),
        )
        return out
    finally:
        release(error)
        release(blob)


class Surface:
    def __init__(self, hwnd, hdr):
        self.dev, self.ctx, self.chain, self.vs, self.ps, self.cb, self.rtv = [
            P() for _ in range(7)
        ]
        self.hdr = hdr
        self.size = None
        # DXGI_FORMAT_R16G16B16A16_FLOAT / R8G8B8A8_UNORM, flip discard.
        desc = ChainDesc(
            0,
            0,
            (U * 2)(0, 1),
            10 if hdr else 28,
            0,
            0,
            (U * 2)(1, 0),
            32,
            2,
            hwnd,
            1,
            4,
            0,
        )
        original = P()
        try:
            check(
                c.windll.d3d11.D3D11CreateDeviceAndSwapChain(
                    None,
                    1,
                    None,
                    0,
                    None,
                    0,
                    7,
                    ref(desc),
                    ref(original),
                    ref(self.dev),
                    None,
                    ref(self.ctx),
                )
            )
            self.chain = query(original, "94d99bdb-f1f8-4ab0-b236-7da0170edab1")
            self.vs = shader(self.dev, b"vs", b"vs_5_0", 12)
            self.ps = shader(self.dev, b"ps", b"ps_5_0", 15)
            invoke(
                self.dev, 3, [P, P, P], (U * 6)(32, 0, 4, 0, 0, 0), None, ref(self.cb)
            )
            self.set_color()
        except Exception:
            self.close()
            raise
        finally:
            release(original)

    def set_color(self):
        # RGB_FULL_G10_NONE_P709 (scRGB) / RGB_FULL_G22_NONE_P709.
        cs = int(self.hdr)
        flags = U()
        invoke(self.chain, 37, [U, P], cs, ref(flags))
        if not flags.value & 1:
            raise RuntimeError("Requested DXGI color space unavailable.")
        invoke(self.chain, 38, [U], cs)

    def output(self):
        monitor, extended = P(), P()
        try:
            invoke(self.chain, 15, [P], ref(monitor))
            extended = query(monitor, "068346e8-aaec-4b84-add7-137f513f77a1")
            desc = OutputDesc()
            invoke(extended, 27, [P], ref(desc))
            return desc
        finally:
            release(extended)
            release(monitor)

    def resize(self, width, height):
        void(self.ctx, 33, [U, P, P], 0, None, None)
        release(self.rtv)
        invoke(self.chain, 13, [U, U, U, U, U], 0, width, height, 0, 0)
        self.set_color()
        tex = P()
        try:
            invoke(
                self.chain,
                9,
                [U, P, P],
                0,
                guid("6f15aaf2-d208-4e89-9ab4-489535d34f9c"),
                ref(tex),
            )
            invoke(self.dev, 9, [P, P, P], tex, None, ref(self.rtv))
        finally:
            release(tex)
        self.size = (width, height)

    def draw(self, width, height, mode, page, peak, paper, sat, clock, present=True):
        if self.size != (width, height):
            self.resize(width, height)
        ctx = self.ctx
        args = (F * 8)(width, height, mode, page, peak, paper, sat, clock)
        void(ctx, 48, [P, U, P, P, U, U], self.cb, 0, None, args, 0, 0)
        void(ctx, 16, [U, U, P], 0, 1, ref(self.cb))
        void(ctx, 33, [U, P, P], 1, ref(self.rtv), None)
        void(ctx, 44, [U, P], 1, (F * 6)(0, 0, width, height, 0, 1))
        void(ctx, 24, [U], 4)
        void(ctx, 11, [P, P, U], self.vs, None, 0)
        void(ctx, 9, [P, P, U], self.ps, None, 0)
        void(ctx, 13, [U, U], 3, 0)
        if present:
            invoke(self.chain, 8, [U, U], 1, 0)

    def close(self):
        for obj in (
            self.rtv,
            self.cb,
            self.vs,
            self.ps,
            self.ctx,
            self.chain,
            self.dev,
        ):
            release(obj)
