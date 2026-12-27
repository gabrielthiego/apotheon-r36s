#!/usr/bin/env python3
"""Port menu: start the game, update the port, send the log. By doster00.

usage: portmenu.py <menu.json> <launcher.sh>
exit code: 0 start the game, 3 leave, 4 the port was updated (run the launcher again), anything else = menu failed (start the game).

Needs only python3 and the system's SDL2. An update is a complete package, never a chain of patches. It is downloaded, checked (size and
SHA-256), unpacked aside and only then moved into place; if the power fails halfway, the next launch finishes it. The game files, saves
and settings listed in "keep" are never touched.
"""
import ctypes as C
import gzip
import hashlib
import io
import json
import os
import platform
import shutil
import ssl
import struct
import subprocess
import sys
import threading
import time
import urllib.error
import urllib.request
import zipfile
import zlib

START, LEAVE, RELAUNCH = 0, 3, 4
AGENT = "portmenu/1"
BRAND, BRAND_COLOR = "Gabriel Thiego e Gaia", (128, 0, 32)  # bordo; sistema de atualizacao do Eastward de Bruno Alves (doster00)
CA_FILES = ("/etc/ssl/certs/ca-certificates.crt", "/etc/ssl/cert.pem", "/etc/pki/tls/certs/ca-bundle.crt")

TEXT = {
    "pt": {
        "start": "Iniciar jogo", "update": "Atualizar port", "log": "Enviar log", "lang": "Language: English", "leave": "Sair",
        "back": "Voltar", "hint": "A: escolher    B: voltar", "checking": "Procurando atualização…", "latest": "Port atualizado",
        "new": "Nova versão: %s", "offline": "Sem internet", "nofeed": "Não consegui verificar",
        "asknew": "Versão %s disponível (a sua é %s).", "install": "Baixar e instalar (%s)", "again": "Verificar de novo",
        "saves": "O jogo, os saves e os ajustes não são alterados.",
        "down": "Baixando… %d%%", "apply": "Instalando. Não desligue o console.", "done": "Port atualizado para %s. Reiniciando…",
        "upfail": "A atualização falhou. O port continua na versão atual.", "what": "O que aconteceu? O log vai para o autor do port.",
        "k_open": "Não abre ou fecha sozinho", "k_image": "Imagem errada", "k_slow": "Lento ou travando",
        "k_input": "Som, controle ou save", "k_other": "Outro problema", "sending": "Enviando…",
        "sent": "Log enviado. Código: %s", "sent2": "Passe este código para o autor do port.",
        "saved": "Não foi enviado. O log está em %s", "nolog": "Ainda não há log. Abra o jogo uma vez.",
        "e_net": "Sem internet. Ligue o Wi-Fi e tente de novo.", "e_clock": "O relógio do console está errado. Acerte a data e tente de novo.",
        "e_ssl": "A conexão segura falhou.", "e_http": "O servidor respondeu com erro %s.", "e_sum": "O arquivo veio corrompido.",
        "e_space": "Falta espaço no cartão.", "e_none": "O envio ainda não está ativado neste port.", "e_other": "Erro: %s",
        "auto": "Nenhum controle encontrado. O jogo abre em %d s.",
    },
    "en": {
        "start": "Start game", "update": "Update port", "log": "Send log", "lang": "Idioma: português", "leave": "Exit",
        "back": "Back", "hint": "A: select    B: back", "checking": "Checking for updates…", "latest": "Port is up to date",
        "new": "New version: %s", "offline": "No internet", "nofeed": "Could not check",
        "asknew": "Version %s is available (yours is %s).", "install": "Download and install (%s)", "again": "Check again",
        "saves": "The game, saves and settings are not changed.",
        "down": "Downloading… %d%%", "apply": "Installing. Do not turn the console off.", "done": "Port updated to %s. Restarting…",
        "upfail": "The update failed. The port is still on its current version.", "what": "What happened? The log goes to the port's author.",
        "k_open": "Does not open, or closes by itself", "k_image": "Wrong picture", "k_slow": "Slow or freezing",
        "k_input": "Sound, controls or saves", "k_other": "Something else", "sending": "Sending…",
        "sent": "Log sent. Code: %s", "sent2": "Give this code to the port's author.",
        "saved": "Not sent. The log is in %s", "nolog": "There is no log yet. Open the game once.",
        "e_net": "No internet. Turn Wi-Fi on and try again.", "e_clock": "The console's clock is wrong. Set the date and try again.",
        "e_ssl": "The secure connection failed.", "e_http": "The server answered with error %s.", "e_sum": "The file arrived corrupted.",
        "e_space": "Not enough space on the card.", "e_none": "Sending is not enabled for this port yet.", "e_other": "Error: %s",
        "auto": "No controller found. The game starts in %d s.",
    },
}
KINDS = ("open", "image", "slow", "input", "other")


class Fail(Exception):
    """key: entry of TEXT."""
    def __init__(self, key, arg=None):
        Exception.__init__(self, key if arg is None else "%s: %s" % (key, arg)); self.key, self.arg = key, arg


def say(*a):
    print("[menu]", *a, flush=True)


# --- network -----------------------------------------------------------------------------------------------------------

def request(url, data=None, headers=None, timeout=20):
    if not url.startswith("https://") and not os.environ.get("PORTMENU_TEST"):
        raise Fail("e_other", "https only")
    ctx = ssl.create_default_context()
    for f in CA_FILES:
        if os.path.exists(f):
            try: ctx.load_verify_locations(f)
            except (OSError, ssl.SSLError): pass
            break
    h = {"User-Agent": AGENT}; h.update(headers or {})
    try:
        return urllib.request.urlopen(urllib.request.Request(url, data, h), timeout=timeout, context=ctx)
    except urllib.error.HTTPError as e:
        raise Fail("e_http", e.code)
    except (urllib.error.URLError, OSError) as e:
        r = getattr(e, "reason", e); say("network:", repr(r))
        if isinstance(r, ssl.SSLCertVerificationError) and r.verify_code in (9, 10):   # not yet valid, expired
            raise Fail("e_clock")
        raise Fail("e_ssl" if isinstance(r, ssl.SSLError) else "e_net")


# --- port --------------------------------------------------------------------------------------------------------------

class Port:
    def __init__(self, conf, launcher):
        self.conf = os.path.abspath(conf); self.launcher = os.path.abspath(launcher)
        self.load()
        self.dir = os.path.join(os.path.dirname(self.launcher), self.c["folder"])
        self.tmp = os.path.join(self.dir, ".update")
        self.feed = None

    def load(self):
        self.c = json.load(open(self.conf, encoding="utf-8"))

    def check(self):
        with request(self.c["feed"]) as r:
            f = json.loads(r.read(200000).decode("utf-8"))
        if f.get("port") != self.c["port"]:
            raise Fail("e_other", "feed")
        self.feed = f
        # A verdade e a release mais recente (latest) no GitHub, nao um numero
        # de construcao controlado na mao: se a latest e diferente da instalada
        # e o feed aponta para ela, ha atualizacao. Sem resposta da API, cai
        # para a comparacao de construcao como reserva.
        try:
            parts = f["url"].split("/")
            repo = "/".join(parts[3:5])
            with request("https://api.github.com/repos/%s/releases/latest" % repo,
                         headers={"Accept": "application/vnd.github+json"}) as r:
                latest = json.loads(r.read(200000).decode("utf-8"))
            tag = latest.get("tag_name", "")
            newest = tag.rsplit("-", 1)[-1] if "-" in tag else tag.lstrip("v")
            if newest and newest == f["version"]:
                return f if newest != self.c["version"] else None
        except Exception as e:
            say("latest check:", repr(e))
        return f if int(f["build"]) > int(self.c["build"]) else None

    def target(self, rel):
        """Where a package file goes; None for what an update must not touch. Refuses anything outside the port."""
        p = rel.split("/")
        if rel.startswith("/") or "\\" in rel or ":" in rel or any(x in ("", ".", "..") for x in p):
            raise Fail("e_sum", rel)
        if len(p) == 1 and rel.endswith(".sh"):
            return self.launcher
        if p[0] != self.c["folder"] or len(p) < 2:
            raise Fail("e_sum", rel)
        return None if p[1] in self.c["keep"] or p[1] == ".update" else os.path.join(self.dir, *p[1:])

    def download(self, progress):
        f = self.feed; size = int(f["size"])
        shutil.rmtree(self.tmp, ignore_errors=True); os.makedirs(self.tmp, exist_ok=True)
        if shutil.disk_usage(self.dir).free < size * 6 + (16 << 20):
            raise Fail("e_space")
        pkg = os.path.join(self.tmp, "package.zip"); h = hashlib.sha256(); n = 0
        with request(f["url"], timeout=30) as r, open(pkg, "wb") as o:
            while n <= size:
                try: b = r.read(65536)
                except OSError: raise Fail("e_net")
                if not b: break
                o.write(b); h.update(b); n += len(b); progress(min(99, n * 100 // size))
        if n != size or h.hexdigest() != f["sha256"].lower():
            raise Fail("e_sum")
        new = os.path.join(self.tmp, "new"); files = []
        try:
            with zipfile.ZipFile(pkg) as z:
                if sum(i.file_size for i in z.infolist()) > shutil.disk_usage(self.dir).free - (8 << 20):
                    raise Fail("e_space")
                for i in z.infolist():
                    if i.is_dir(): continue
                    files.append(i.filename)
                    if self.target(i.filename) is None: continue
                    dst = os.path.join(new, *i.filename.split("/")); os.makedirs(os.path.dirname(dst), exist_ok=True)
                    with z.open(i) as s, open(dst, "wb") as o:
                        shutil.copyfileobj(s, o); o.flush(); os.fsync(o.fileno())
        except (zipfile.BadZipFile, zlib.error):
            raise Fail("e_sum")
        conf = self.c["folder"] + "/" + os.path.relpath(self.conf, self.dir).replace(os.sep, "/")
        if conf not in files:
            raise Fail("e_sum", "menu.json")
        os.remove(pkg)
        gone = [x for x in self.installed() if x not in files and not x.endswith(".sh")]
        with open(os.path.join(self.tmp, "ready.tmp"), "w", encoding="utf-8") as o:
            json.dump({"conf": conf, "gone": gone}, o); o.flush(); os.fsync(o.fileno())
        os.replace(os.path.join(self.tmp, "ready.tmp"), os.path.join(self.tmp, "ready.json"))
        os.sync()

    def installed(self):
        try: return [x for x in open(os.path.join(os.path.dirname(self.conf), "files.txt"), encoding="utf-8").read().split("\n") if x]
        except OSError: return []

    def apply(self):
        """Moves a complete download into place. Safe to repeat: what was already moved is no longer in new/. True if it did anything."""
        ready = os.path.join(self.tmp, "ready.json")
        if not os.path.exists(ready):
            return False
        try: r = json.load(open(ready, encoding="utf-8"))
        except ValueError:
            shutil.rmtree(self.tmp, ignore_errors=True); return False
        new = os.path.join(self.tmp, "new"); todo = []
        for d, _, fs in os.walk(new):
            todo += [os.path.relpath(os.path.join(d, f), new).replace(os.sep, "/") for f in fs]
        todo.sort(key=lambda x: x == r["conf"])            # menu.json carries the version number: last
        for rel in todo:
            dst = self.target(rel); src = os.path.join(new, *rel.split("/"))
            if dst is None: continue
            os.makedirs(os.path.dirname(dst), exist_ok=True)
            os.chmod(src, 0o755); os.replace(src, dst)
        for rel in r["gone"]:
            dst = self.target(rel)
            if dst and os.path.isfile(dst): os.remove(dst)
        os.sync(); os.remove(ready); shutil.rmtree(self.tmp, ignore_errors=True)
        say("updated,", len(todo), "files"); self.load()
        return True

    # --- log ---

    def report(self, kind):
        out = ["port: %s %s (build %s)" % (self.c["port"], self.c["version"], self.c["build"]), "problem: " + kind,
               "date: " + time.strftime("%Y-%m-%d %H:%M:%S")]
        def first(path):
            try: return open(path, "rb").read(4000).replace(b"\0", b" ").decode("utf-8", "replace").strip()
            except OSError: return ""
        osr = dict(x.split("=", 1) for x in first("/etc/os-release").split("\n") if "=" in x)
        mem = dict(x.split(":", 1) for x in first("/proc/meminfo").split("\n") if ":" in x)
        out += ["console: " + first("/proc/device-tree/model"), "compatible: " + first("/proc/device-tree/compatible"),
                "system: %s | %s" % (osr.get("PRETTY_NAME", "").strip('"'), " / ".join(os.environ.get(k, "") for k in ("CFW_NAME", "CFW_VERSION", "DEVICE_NAME"))),
                "kernel: %s %s, %s %s" % (platform.release(), platform.machine(), *platform.libc_ver()),
                "memory: total%s, available%s, swap%s" % tuple(mem.get(k, " ?").replace("  ", "") for k in ("MemTotal", "MemAvailable", "SwapTotal")),
                "card: %d MB free" % (shutil.disk_usage(self.dir).free >> 20)]
        n = 0
        for f in self.c["logs"]:
            p = os.path.join(self.dir, f)
            if not os.path.isfile(p): continue
            b = open(p, "rb").read()
            if len(b) > 120000: b = b[:40000] + b"\n[... cut ...]\n" + b[-80000:]
            out.append("\n===== %s (%s, %d bytes)\n%s" % (f, time.strftime("%Y-%m-%d %H:%M", time.localtime(os.path.getmtime(p))), os.path.getsize(p), b.decode("utf-8", "replace"))); n += 1
        if not n: raise Fail("nolog")
        listing = []
        for d, ds, fs in os.walk(self.dir):
            ds[:] = [x for x in ds if x != ".update"]
            if os.path.relpath(d, self.dir).count(os.sep) >= 1: ds[:] = []
            listing += ["%10d %s" % (os.path.getsize(os.path.join(d, f)), os.path.relpath(os.path.join(d, f), self.dir)) for f in sorted(fs)[:40] if os.path.isfile(os.path.join(d, f))]
            if len(fs) > 40: listing.append("           ... %d more in %s" % (len(fs) - 40, os.path.relpath(d, self.dir)))
        out.append("\n===== files\n" + "\n".join(listing[:150]))
        return "\n".join(out)

    def send(self, kind):
        """Returns the code; on failure the report stays in report.txt."""
        text = self.report(kind).encode("utf-8")
        with open(os.path.join(self.dir, "report.txt"), "wb") as o: o.write(text)
        if self.feed is None:
            try: self.check()
            except Fail as e:
                if not self.c.get("log_url"): raise e
        url = (self.feed or {}).get("log_url") or self.c.get("log_url")
        if not url: raise Fail("e_none")
        with request(url, gzip.compress(text), {"Content-Type": "text/plain; charset=utf-8", "Content-Encoding": "gzip", "X-Port": self.c["port"],
                     "X-Version": self.c["version"], "X-Problem": kind}, 40) as r:
            code = str(json.loads(r.read(2000).decode("utf-8"))["code"])[:20]
        os.remove(os.path.join(self.dir, "report.txt"))
        return code


# --- screen (SDL2 through ctypes) ---------------------------------------------------------------------------------------

class Rect(C.Structure):
    _fields_ = [("x", C.c_int), ("y", C.c_int), ("w", C.c_int), ("h", C.c_int)]


def rgb(s):
    return tuple(int(s[i:i + 2], 16) for i in (1, 3, 5))


class Screen:
    BG, PANEL, FG, DIM = (16, 19, 24), (30, 35, 43), (240, 240, 236), (150, 156, 166)

    def __init__(self, accent):
        S = self.S = C.CDLL("libSDL2-2.0.so.0"); P = C.c_void_p
        for f, res, args in (("SDL_CreateWindow", P, [C.c_char_p] + [C.c_int] * 4 + [C.c_uint32]), ("SDL_CreateRenderer", P, [P, C.c_int, C.c_uint32]),
                             ("SDL_CreateTexture", P, [P, C.c_uint32, C.c_int, C.c_int, C.c_int]), ("SDL_GetError", C.c_char_p, []),
                             ("SDL_UpdateTexture", C.c_int, [P, P, C.c_char_p, C.c_int]), ("SDL_SetTextureBlendMode", C.c_int, [P, C.c_int]),
                             ("SDL_SetTextureColorMod", C.c_int, [P] + [C.c_uint8] * 3), ("SDL_SetRenderDrawColor", C.c_int, [P] + [C.c_uint8] * 4),
                             ("SDL_RenderClear", C.c_int, [P]), ("SDL_RenderFillRect", C.c_int, [P, P]), ("SDL_RenderCopy", C.c_int, [P, P, P, P]),
                             ("SDL_RenderCopyEx", C.c_int, [P, P, P, P, C.c_double, P, C.c_int]), ("SDL_RenderPresent", None, [P]),
                             ("SDL_SetRenderTarget", C.c_int, [P, P]), ("SDL_GetRendererOutputSize", C.c_int, [P, P, P]), ("SDL_PollEvent", C.c_int, [P]),
                             ("SDL_IsGameController", C.c_int, [C.c_int]), ("SDL_GameControllerOpen", P, [C.c_int]), ("SDL_DestroyRenderer", None, [P]),
                             ("SDL_DestroyWindow", None, [P])):
            fn = getattr(S, f); fn.restype = res; fn.argtypes = args
        S.SDL_SetHint(b"SDL_GAMECONTROLLER_USE_BUTTON_LABELS", b"0")
        if S.SDL_Init(0x20 | 0x2000): raise RuntimeError("SDL_Init: %s" % S.SDL_GetError())
        S.SDL_ShowCursor(0)
        size = [int(x) for x in os.environ.get("PORTMENU_SIZE", "0x0").split("x")]
        mode = (C.c_int * 8)(); S.SDL_GetCurrentDisplayMode(0, mode)      # format, w, h: create it at the real size, not every system resizes in time
        self.win = S.SDL_CreateWindow(b"Port menu", 0, 0, size[0] or mode[1] or 640, size[1] or mode[2] or 480, 0 if size[0] else 0x1001)
        self.r = self.win and S.SDL_CreateRenderer(self.win, -1, 0)
        if not self.r: raise RuntimeError("SDL window: %s" % S.SDL_GetError())
        w, h = C.c_int(), C.c_int(); S.SDL_GetRendererOutputSize(self.r, C.byref(w), C.byref(h)); self.rw, self.rh = w.value, h.value
        rot = os.environ.get("PORTMENU_ROTATE", ""); self.rot = int(rot) if rot in ("0", "90", "180", "270") else (90 if self.rh > self.rw else 0)
        self.w, self.h = (self.rh, self.rw) if self.rot in (90, 270) else (self.rw, self.rh)
        self.canvas = S.SDL_CreateTexture(self.r, 0x16362004, 2, self.w, self.h) if self.rot else None
        say("screen %dx%d, rotation here %d" % (self.rw, self.rh, self.rot))
        raw = zlib.decompress(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "font.bin"), "rb").read()[4:])
        n = struct.unpack("<I", raw[:4])[0]; head = json.loads(raw[4:4 + n].decode()); a = raw[4 + n:]
        px = bytearray(b"\xff") * (len(a) * 4); px[3::4] = a
        self.font = S.SDL_CreateTexture(self.r, 0x16362004, 0, head["w"], head["h"])     # ARGB8888
        S.SDL_UpdateTexture(self.font, None, bytes(px), head["w"] * 4); S.SDL_SetTextureBlendMode(self.font, 1)
        self.k = min(self.w / 640.0, self.h / 480.0); big = self.k >= 1.25; m = self.k / (1.5 if big else 1.0)
        self.m = 1.0 if 0.92 < m < 1.12 else m
        self.sets = {"b": head["sets"]["b2" if big else "b1"], "t": head["sets"]["t2" if big else "t1"]}
        self.accent = rgb(accent); self.ev = (C.c_uint64 * 16)(); self.pads = 0; self.held = set(); self.axis = 0
        for i in range(S.SDL_NumJoysticks()): self.open(i)

    def open(self, i):
        if self.S.SDL_IsGameController(i) and self.S.SDL_GameControllerOpen(i): self.pads += 1

    def begin(self):
        if self.canvas: self.S.SDL_SetRenderTarget(self.r, self.canvas)
        self.color(self.BG); self.S.SDL_RenderClear(self.r)

    def end(self):
        if self.canvas:
            self.S.SDL_SetRenderTarget(self.r, None); self.S.SDL_RenderClear(self.r)
            d = Rect((self.rw - self.w) // 2, (self.rh - self.h) // 2, self.w, self.h)
            self.S.SDL_RenderCopyEx(self.r, self.canvas, None, C.byref(d), float(self.rot), None, 0)
        self.S.SDL_RenderPresent(self.r)

    def color(self, c):
        self.S.SDL_SetRenderDrawColor(self.r, c[0], c[1], c[2], 255)

    def box(self, x, y, w, h, c):
        self.color(c); self.S.SDL_RenderFillRect(self.r, C.byref(Rect(int(x), int(y), int(w), int(h))))

    def width(self, s, t="b"):
        g = self.sets[t]["g"]; return sum(g.get(c, g["?"])[3] for c in s) * self.m

    def height(self, t="b"):
        return self.sets[t]["h"] * self.m

    def text(self, x, y, s, c, t="b"):
        f = self.sets[t]; self.S.SDL_SetTextureColorMod(self.font, *c)
        for ch in s:
            gx, gy, gw, adv = f["g"].get(ch, f["g"]["?"])
            self.S.SDL_RenderCopy(self.r, self.font, C.byref(Rect(gx, gy, gw, f["h"])), C.byref(Rect(int(x) - 1, int(y), int(gw * self.m + .5), int(f["h"] * self.m + .5))))
            x += adv * self.m

    def wrap(self, s, w):
        out = [""]
        for word in s.split(" "):
            while self.width(word) > w:                      # a long path: break it
                n = len(word)
                while n > 1 and self.width(word[:n]) > w: n -= 1
                out.append(word[:n]); word = word[n:]
            t = (out[-1] + " " + word).strip()
            if self.width(t) <= w: out[-1] = t
            else: out.append(word)
        return [x for x in out if x]

    def keys(self):
        """New presses: up, down, a, b, quit."""
        out = []
        while self.S.SDL_PollEvent(self.ev):
            e = bytes(self.ev); t = struct.unpack_from("<I", e)[0]
            if t == 0x100: out.append("quit")
            elif t == 0x653: self.open(struct.unpack_from("<i", e, 8)[0])
            elif t in (0x651, 0x652):
                b = e[12]
                if t == 0x652: self.held.discard(b); continue
                self.held.add(b)
                if {4, 6} <= self.held: out.append("quit")
                k = {0: "a", 1: "b", 11: "up", 12: "down"}.get(b)
                if k: out.append(k)
            elif t == 0x650 and e[12] == 1:
                v = struct.unpack_from("<h", e, 16)[0]; a = -1 if v < -20000 else 1 if v > 20000 else 0 if abs(v) < 12000 else self.axis
                if a != self.axis and a: out.append("up" if a < 0 else "down")
                self.axis = a
            elif t == 0x300:
                k = {82: "up", 81: "down", 40: "a", 41: "b"}.get(struct.unpack_from("<i", e, 16)[0])
                if k: out.append(k)
        return out

    def close(self):
        self.S.SDL_DestroyRenderer(self.r); self.S.SDL_DestroyWindow(self.win); self.S.SDL_Quit()


# --- menu ----------------------------------------------------------------------------------------------------------------

class Menu:
    def __init__(self, port, screen):
        self.p, self.s = port, screen; self.result = None; self.sel = 0
        self.cfg = os.path.join(port.dir, "menu.cfg")
        try: self.lang = open(self.cfg).read().strip()
        except OSError: self.lang = ""
        if self.lang not in TEXT: self.lang = "pt"
        self.status = ("checking", None); self.new = None; self.busy = None; self.home()
        self.job(self.check)

    def t(self, key, *a):
        s = TEXT[self.lang][key]; return s % a if a else s

    def fail(self, e):
        say("failed:", e); return self.t(e.key, e.arg) if e.arg is not None and "%s" in TEXT[self.lang][e.key] else self.t(e.key)

    def job(self, fn, *a):
        """Runs in the background; the screen keeps drawing."""
        def run():
            try: fn(*a)
            except Exception as e:
                say("error:", repr(e)); self.busy = None
                self.page([(self.t("e_other", e.__class__.__name__), "fg")], [("back", self.home)])
        threading.Thread(target=run, daemon=True).start()

    def page(self, lines, items, sel=0):
        self.view = (lines, items); self.sel = sel

    def home(self, sel=0):
        self.page([], [("start", lambda: self.end(START)), ("update", self.update), ("log", self.log), ("lang", self.swap), ("leave", lambda: self.end(LEAVE))], sel)

    def end(self, code):
        self.result = code

    def swap(self):
        self.lang = "en" if self.lang == "pt" else "pt"
        try: open(self.cfg, "w").write(self.lang)
        except OSError: pass

    def check(self):
        self.status = ("checking", None)
        try:
            self.new = self.p.check(); self.status = ("new", self.new["version"]) if self.new else ("latest", None)
            if self.new and self.view[1] and self.view[1][0][0] == "start":
                self.update()   # atualizacao automatica: achou versao nova, abre a tela de instalar sozinho
        except Fail as e:
            say("update check:", e); self.status = ("offline" if e.key == "e_net" else "nofeed", None); self.why = e
        except (ValueError, KeyError, TypeError) as e:
            say("update check:", repr(e)); self.status = ("nofeed", None); self.why = Fail("e_other", "feed")

    # update

    def update(self):
        def again():
            self.busy = self.t("checking")
            self.check(); self.busy = None; show()
        def show():
            if self.new:
                f = self.new; notes = f.get("notes") or {}; notes = notes.get(self.lang) or notes.get("en") or []
                self.page([(self.t("asknew", f["version"], self.p.c["version"]), "fg")] + [("• " + x, "dim") for x in notes[:4]] + [(self.t("saves"), "dim")],
                          [(self.t("install", "%.1f MB" % (f["size"] / 1e6)), lambda: self.job(self.install)), ("back", self.home)])
            else:
                line = self.fail(self.why) if self.status[0] in ("offline", "nofeed") else "%s (%s)." % (self.t("latest"), self.p.c["version"])
                self.page([(line, "fg")], [("back", lambda: self.home(1)), ("again", lambda: self.job(again))])
        if self.status[0] == "checking": self.job(again)
        else: show()

    def install(self):
        try:
            self.busy = self.t("down", 0)
            self.p.download(lambda n: setattr(self, "busy", self.t("down", n)))
            self.busy = self.t("apply"); self.p.apply()
            self.busy = self.t("done", self.p.c["version"]); time.sleep(2); self.end(RELAUNCH)
        except (Fail, OSError) as e:
            if not isinstance(e, Fail): e = Fail("e_space") if e.errno == 28 else Fail("e_other", e.strerror or e.__class__.__name__)
            pending = os.path.exists(os.path.join(self.p.tmp, "ready.json"))
            if not pending: shutil.rmtree(self.p.tmp, ignore_errors=True)
            self.page([(self.fail(e), "fg")] + ([] if pending else [(self.t("upfail"), "dim")]), [("back", lambda: self.home(1))]); self.busy = None

    # log

    def log(self):
        self.page([(self.t("what"), "fg")], [("k_" + k, lambda k=k: self.job(self.send, k)) for k in KINDS] + [("back", lambda: self.home(2))])

    def send(self, kind):
        self.busy = self.t("sending"); back = [("back", lambda: self.home(2))]
        try:
            code = self.p.send(kind); say("log sent", code)
            self.page([(self.t("sent", code), "accent"), (self.t("sent2"), "fg")], back)
        except Fail as e:
            lines = [(self.fail(e), "fg")]
            if e.key != "nolog": lines.append((self.t("saved", "ports/%s/report.txt" % self.p.c["folder"]), "dim"))
            self.page(lines, back)
        except (OSError, ValueError, KeyError) as e:
            self.page([(self.fail(Fail("e_other", e.__class__.__name__)), "fg"), (self.t("saved", "ports/%s/report.txt" % self.p.c["folder"]), "dim")], back)
        self.busy = None

    # drawing

    def draw(self, wait):
        s = self.s; k = s.k; mx = int(max(28 * k, (s.w - 860 * k) / 2)); w = s.w - 2 * mx; lines, items = self.view
        s.begin(); s.box(0, 0, s.w, 5 * k, s.accent)
        s.text(mx, 24 * k, self.p.c["title"], s.FG, "t"); v = self.p.c["version"]
        s.text(s.w - mx - s.width(v), 24 * k + s.height("t") - s.height() - 3 * k, v, s.DIM)
        st = self.t(self.status[0], *([self.status[1]] if self.status[1] else []))
        y = 24 * k + s.height("t") + 4 * k; s.text(mx, y, st, s.accent if self.status[0] == "new" else s.DIM); y += s.height() + 22 * k
        colors = {"fg": s.FG, "dim": s.DIM, "accent": s.accent}
        if self.busy:
            for ln in s.wrap(self.busy, w): s.text(mx, y, ln, s.FG); y += s.height() * 1.25
        else:
            for text, c in lines:
                for ln in s.wrap(text, w): s.text(mx, y, ln, colors[c]); y += s.height() * 1.2
                y += 3 * k
            if lines: y += 10 * k
            rh = min(50 * k, (s.h - 44 * k - y) / len(items))
            for i, (key, _) in enumerate(items):
                on = i == self.sel; s.box(mx, y, w, rh - 5 * k, s.accent if on else s.PANEL)
                label = self.t(key) if key in TEXT[self.lang] else key
                s.text(mx + 16 * k, y + (rh - 5 * k - s.height()) / 2, label, s.BG if on else s.FG); y += rh
        foot = wait or self.t("hint"); y = s.h - 34 * k; s.text(mx, y, foot, s.DIM); x = s.w - mx - s.width(BRAND) - 1
        if x > mx + s.width(foot) + 12 * k:                       # signature, drawn twice to look bold
            s.text(x, y, BRAND, BRAND_COLOR); s.text(x + max(1, int(k)), y, BRAND, BRAND_COLOR)
        s.end()

    def run(self):
        t0 = time.time(); touched = False
        while self.result is None:
            for k in self.s.keys():
                touched = True
                if k == "quit":
                    if not self.busy: return LEAVE
                    continue
                if self.busy: continue
                items = self.view[1]
                if k == "up": self.sel = (self.sel - 1) % len(items)
                elif k == "down": self.sel = (self.sel + 1) % len(items)
                elif k == "a": items[self.sel][1]()
                elif k == "b" and items[-1][0] != "leave": next(fn for key, fn in items if key == "back")()
            left = None
            if not touched and not self.s.pads and not self.busy:      # no usable controller: never leave the user stuck here
                left = int(20 - (time.time() - t0))
                if left <= 0: return START
            self.draw(self.t("auto", left) if left is not None and left < 15 else None); time.sleep(0.03)
        return self.result


def main():
    port = Port(sys.argv[1], sys.argv[2])
    try:
        if port.apply(): return RELAUNCH                       # the power failed during the last update
        shutil.rmtree(port.tmp, ignore_errors=True)
    except (Fail, OSError) as e:
        say("pending update:", e)
    screen = Screen(port.c.get("accent", "#e0b050"))
    try: return Menu(port, screen).run()
    finally: screen.close()


if __name__ == "__main__":
    code = 1
    try: code = main()
    except Exception:
        import traceback; traceback.print_exc()
    sys.stdout.flush(); sys.stderr.flush(); os._exit(code)     # do not wait for a network thread
