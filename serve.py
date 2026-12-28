"""Serves the page. Standard library only: everything it shows was calculated beforehand (see README)."""
import http.server, sys
from pathlib import Path

HERE = Path(__file__).resolve().parent / 'app'
PORT = 8045
TYPES = {'.html': 'text/html; charset=utf-8', '.json': 'application/json', '.js': 'text/javascript; charset=utf-8', '.svg': 'image/svg+xml', '.ttf': 'font/ttf'}
FILES = {'/': 'page.html', '/data.json': 'data.json', '/page.js': 'page.js', '/icon.svg': 'icon.svg', '/anybody.ttf': 'fonts/anybody.ttf'}


class Page(http.server.BaseHTTPRequestHandler):
    def do_GET(self):
        name = FILES.get(self.path.split('?')[0])
        if not name:
            return self.send_error(404)
        body = (HERE / name).read_bytes()
        self.send_response(200)
        self.send_header('Content-Type', TYPES[Path(name).suffix])
        self.send_header('Content-Length', str(len(body)))
        self.send_header('Cache-Control', 'no-store')
        self.end_headers()
        self.wfile.write(body)

    def log_message(self, *a):
        pass


def server(port=PORT):
    return http.server.ThreadingHTTPServer(('127.0.0.1', port), Page)


if __name__ == '__main__':
    server(int(sys.argv[1]) if len(sys.argv) > 1 else PORT).serve_forever()
