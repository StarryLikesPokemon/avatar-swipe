"""Avatar-Swipe: swipe through Showdown trainer avatars; kept avatars are saved as folders in Lists/."""
import json
import os
import re
import shutil
import sys
import threading
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, unquote, urlsplit

PORT = int(os.environ.get("AVATAR_SWIPE_PORT", 8775))  # other port only for tests
SRC = "https://play.pokemonshowdown.com/sprites/trainers/"
HERE = Path(sys.executable).parent if getattr(sys, "frozen", False) else Path(__file__).resolve().parent  # user data lives next to the exe
RES = Path(getattr(sys, "_MEIPASS", HERE))  # bundled files (index.html, icon, meta.json)
CACHE = HERE / "cache"
LISTS = HERE / ("Listen" if (HERE / "Listen").is_dir() else "Lists")  # keep the old folder name if it exists
META = RES / "meta.json"
INDEX = HERE / "sprites.json"
ALL = "All avatars"
UA = {"User-Agent": "avatar-swipe/1.0"}
BAD = re.compile(r'[<>:"/\\|?*\x00-\x1f]')
RESERVED = {"CON", "PRN", "AUX", "NUL", *(f"COM{i}" for i in range(1, 10)), *(f"LPT{i}" for i in range(1, 10))}
HOSTS = {f"127.0.0.1:{PORT}", f"localhost:{PORT}"}
SPRITES: list[str] = []
SPRITE_SET: set[str] = set()


def fetch(url):
    with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=20) as r:
        return r.read()


def load_index():
    """Current avatar list from Showdown; offline, the last saved one."""
    try:
        names = sorted(set(re.findall(r'href="([\w-]+)\.png"', fetch(SRC).decode("utf-8", "replace"))))
        if names:
            INDEX.write_text(json.dumps(names), encoding="utf-8")
            return names
    except OSError:
        pass
    for f in (INDEX, RES / "sprites.json"):  # offline: last saved list, else the bundled one
        if f.exists():
            return json.loads(f.read_text(encoding="utf-8"))
    return []


def clean_name(name):
    name = str(name or "").strip()
    if (not name or len(name) > 60 or BAD.search(name) or name.endswith(".")
            or name.split(".")[0].upper() in RESERVED or name == ALL):
        raise ValueError(r'Invalid list name (max. 60 characters, none of < > : " / \ | ? *)')
    return name


def sprite_file(name):
    """Path to the cached sprite; downloads it from Showdown the first time."""
    if not re.fullmatch(r"[\w-]+", name or ""):
        raise KeyError(name)
    p = CACHE / f"{name}.png"
    if not p.exists():
        if name not in SPRITE_SET:
            raise KeyError(name)
        data = fetch(f"{SRC}{name}.png")
        CACHE.mkdir(exist_ok=True)
        tmp = p.with_name(f"{name}.{os.getpid()}.{id(data)}.tmp")
        tmp.write_bytes(data)
        os.replace(tmp, p)
    return p


def all_lists():
    out = [{"name": ALL, "count": len(SPRITES), "folder": False}]
    if LISTS.exists():
        for d in sorted((d for d in LISTS.iterdir() if d.is_dir()), key=lambda d: d.stat().st_birthtime):
            names = sorted(p.stem for p in d.glob("*.png"))
            out.append({"name": d.name, "count": len(names), "names": names, "folder": True})
    return out


def list_sprites(name):
    if name == ALL:
        return SPRITES
    d = LISTS / clean_name(name)
    if not d.is_dir():
        raise KeyError(name)
    return sorted(p.stem for p in d.glob("*.png"))


def save_list(name, sprites):
    name = clean_name(name)
    if not isinstance(sprites, list) or not sprites or not all(isinstance(s, str) for s in sprites):
        raise ValueError("No favorites to save")
    d = LISTS / name
    if d.exists():
        raise FileExistsError(f'A list named "{name}" already exists')
    with ThreadPoolExecutor(8) as ex:  # download everything first, then create the folder: no half-written folder on errors
        files = list(ex.map(sprite_file, dict.fromkeys(sprites)))
    d.mkdir(parents=True)
    for f in files:
        shutil.copy2(f, d / f.name)
    return d


class Handler(BaseHTTPRequestHandler):
    def send(self, code, body, ctype="application/json; charset=utf-8", cache=False):
        if not isinstance(body, bytes):
            body = json.dumps(body, ensure_ascii=False).encode()
        self.send_response(code)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "max-age=86400" if cache else "no-store")
        self.end_headers()
        self.wfile.write(body)

    def handle_api(self, fn):
        if self.headers.get("Host") not in HOSTS:  # protects against DNS rebinding
            return self.send(403, {"error": "Wrong host"})
        try:
            return fn()
        except FileExistsError as e:
            self.send(409, {"error": str(e)})
        except KeyError as e:
            self.send(404, {"error": f"Not found: {e}"})
        except ValueError as e:
            self.send(400, {"error": str(e)})
        except OSError:
            self.send(502, {"error": "Showdown unreachable or file error"})

    def do_GET(self):
        u = urlsplit(self.path)
        q = parse_qs(u.query)

        def route():
            if u.path == "/":
                return self.send(200, (RES / "index.html").read_bytes(), "text/html; charset=utf-8")
            if u.path == "/favicon.ico":
                return self.send(200, (RES / "icon.ico").read_bytes(), "image/x-icon", cache=True)
            if u.path == "/api/meta":  # filter data from build_meta.py, read-only
                return self.send(200, META.read_bytes() if META.exists() else b"{}")
            if u.path == "/api/lists":
                return self.send(200, all_lists())
            if u.path == "/api/list":
                return self.send(200, list_sprites(q.get("name", [""])[0]))
            if u.path.startswith("/img/") and u.path.endswith(".png"):
                return self.send(200, sprite_file(unquote(u.path[5:-4])).read_bytes(), "image/png", cache=True)
            raise KeyError(u.path)
        self.handle_api(route)

    def do_POST(self):
        def route():
            # JSON only: other websites can't send this without a CORS preflight
            if not self.headers.get("Content-Type", "").startswith("application/json"):
                raise ValueError("Content-Type must be application/json")
            n = int(self.headers.get("Content-Length") or 0)
            if n > 2_000_000:
                raise ValueError("Request too large")
            data = json.loads(self.rfile.read(n) or b"{}")
            if not isinstance(data, dict):
                raise ValueError("Invalid request")
            if self.path == "/api/save":
                return self.send(200, {"path": str(save_list(data.get("name"), data.get("sprites")))})
            if self.path == "/api/open":
                d = LISTS / clean_name(data.get("name"))
                if not d.is_dir():
                    raise KeyError(d.name)
                os.startfile(d)
                return self.send(200, {"ok": True})
            if self.path == "/api/quit":  # the launcher stops the server this way when the window closes
                self.send(200, {"ok": True})
                return threading.Thread(target=self.server.shutdown).start()
            raise KeyError(self.path)
        self.handle_api(route)

    def log_message(self, format, *args):
        pass


class Server(ThreadingHTTPServer):
    allow_reuse_address = False  # Windows: a second start should fail instead of sharing the port
    daemon_threads = True


def main():
    global SPRITES, SPRITE_SET
    try:
        srv = Server(("127.0.0.1", PORT), Handler)
    except OSError:
        return  # already running; the launcher only opens the window
    SPRITES = load_index()  # requests wait in the queue meanwhile
    SPRITE_SET = set(SPRITES)
    srv.serve_forever()


if __name__ == "__main__":
    main()
