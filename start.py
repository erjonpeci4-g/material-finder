"""Opens Material Finder.  python start.py

Nothing to install and nothing to download: the page shows results that were calculated beforehand.
To redo a physics check yourself, see "Run the calculations" in README.md.
"""
import sys, threading, urllib.request, webbrowser

if sys.version_info < (3, 9):
    sys.exit('This needs Python 3.9 or newer: https://www.python.org/downloads')
import serve

URL = f'http://127.0.0.1:{serve.PORT}'


def running():
    try:
        return b'Material Finder' in urllib.request.urlopen(URL, timeout=2).read()
    except OSError:
        return False


if __name__ == '__main__':
    if running():
        print(f'Already running: {URL}')
        webbrowser.open(URL)
        sys.exit()
    try:
        s = serve.server()
    except OSError as e:
        sys.exit(f'Port {serve.PORT} is in use by another program ({e}).')
    print(f'Ready: {URL}  (press Ctrl+C here to stop)')
    if '--quiet' not in sys.argv:
        threading.Timer(0.3, webbrowser.open, [URL]).start()
    try:
        s.serve_forever()
    except KeyboardInterrupt:
        pass
