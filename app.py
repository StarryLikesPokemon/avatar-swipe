"""Avatar-Swipe as a desktop window: starts the local server and shows the UI."""
import threading
import time
import urllib.request

import webview

import server


def main():
    try:
        srv = server.Server(("127.0.0.1", server.PORT), server.Handler)
    except OSError:
        srv = None  # already running (second window): just connect
    if srv:
        server.SPRITES = server.load_index()
        server.SPRITE_SET = set(server.SPRITES)
        threading.Thread(target=srv.serve_forever, daemon=True).start()
    url = f"http://127.0.0.1:{server.PORT}/"
    for _ in range(40):
        try:
            urllib.request.urlopen(url + "api/lists", timeout=1).close()
            break
        except OSError:
            time.sleep(0.25)
    webview.create_window("Avatar-Swipe", url, width=480, height=880, min_size=(380, 600))
    # own storage folder so swipes and filters survive restarts
    webview.start(private_mode=False, storage_path=str(server.HERE / "app-data"), icon=str(server.RES / "icon.ico"))
    if srv:
        srv.shutdown()


if __name__ == "__main__":
    main()
