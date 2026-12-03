"""Offline self-test: python test_server.py"""
import tempfile
from pathlib import Path

import server

tmp = Path(tempfile.mkdtemp())
server.CACHE, server.LISTS = tmp / "cache", tmp / "Listen"
server.CACHE.mkdir()
(server.CACHE / "red.png").write_bytes(b"\x89PNG fake")
server.SPRITES, server.SPRITE_SET = ["red"], {"red"}

d = server.save_list("My favorites 😀", ["red", "red"])
assert (d / "red.png").exists()
assert server.list_sprites("My favorites 😀") == ["red"]
assert [l["name"] for l in server.all_lists()] == [server.ALL, "My favorites 😀"]


def fails(exc, fn, *args):
    try:
        fn(*args)
    except exc:
        return
    raise AssertionError(f"{fn.__name__}{args} should have raised {exc.__name__}")


for bad in ["../x", "a/b", "CON", "con.txt", "", "  ", "x.", "..", server.ALL, "x" * 61]:
    fails(ValueError, server.clean_name, bad)
fails(FileExistsError, server.save_list, "My favorites 😀", ["red"])
fails(ValueError, server.save_list, "Leer", [])
fails(KeyError, server.save_list, "Fremd", ["blue"])
assert not (server.LISTS / "Fremd").exists(), "kein halber Ordner bei Fehler"
fails(KeyError, server.sprite_file, "../server")
fails(KeyError, server.list_sprites, "Does not exist")
print("ok")
