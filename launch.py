"""Launch BlinkVeil on loopback, opening a browser only after startup."""
from threading import Thread
from time import sleep
from urllib.request import urlopen
import webbrowser
import os

port = int(os.getenv("BLINKVEIL_PORT", "8766"))
url = f"http://127.0.0.1:{port}/"


def running():
    try:
        with urlopen(url, timeout=1) as r:
            return b"<title>BlinkVeil" in r.read(512)
    except OSError:
        return False


def open_browser():
    for _ in range(40):
        if running():
            webbrowser.open(url)
            return
        sleep(.25)


if __name__ == "__main__":
    if running():
        webbrowser.open(url)
    else:
        import uvicorn
        from app import app
        print("BlinkVeil is local at", url)
        print("Keep this window open. Press Ctrl+C to stop the app.")
        Thread(target=open_browser, daemon=True).start()
        uvicorn.run(app, host="127.0.0.1", port=port, access_log=False)
