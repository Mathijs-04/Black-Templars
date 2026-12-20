"""Serves the project folder on http://localhost:8780.

Python's own http.server takes file types from the Windows registry, which can serve .js as text/plain and
break JavaScript modules. This sets the types explicitly. Only listens on this computer.
Run from the project root: python -I tools/serve.py   (or add a port: python -I tools/serve.py 8781)
"""
import http.server, os, socketserver, sys

ROOT = os.path.realpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
PORT = int(sys.argv[1]) if len(sys.argv) > 1 else 8780
TYPES = {'.html': 'text/html; charset=utf-8', '.js': 'text/javascript; charset=utf-8', '.css': 'text/css; charset=utf-8',
         '.json': 'application/json', '.ogg': 'audio/ogg', '.md': 'text/plain; charset=utf-8', '.svg': 'image/svg+xml',
         '.png': 'image/png', '.jpg': 'image/jpeg', '.ico': 'image/x-icon', '.webp': 'image/webp'}


class Handler(http.server.SimpleHTTPRequestHandler):
    def __init__(self, *a, **k): super().__init__(*a, directory=ROOT, **k)
    def send_head(self):
        if any(part.startswith('.') for part in self.path.split('?')[0].split('/')):   # no .git or .claude
            self.send_error(404); return None
        return super().send_head()
    def guess_type(self, path): return TYPES.get(os.path.splitext(path)[1].lower(), 'application/octet-stream')
    def end_headers(self):
        self.send_header('Cache-Control', 'no-cache')
        super().end_headers()
    def log_message(self, fmt, *args): pass


class Server(socketserver.ThreadingMixIn, http.server.HTTPServer):
    daemon_threads = True
    # Connections waiting to be accepted. Python's default is 5, and the browser opens many at once when a scene
    # starts: past 5 they were refused (ERR_CONNECTION_REFUSED) and those sounds were missing.
    request_queue_size = 128
    # On Windows this flag lets a second server share the port with one that's still running, and the old one keeps
    # answering. Off there, so a second start fails with 'address in use' instead.
    allow_reuse_address = os.name != 'nt'


if __name__ == '__main__':
    with Server(('127.0.0.1', PORT), Handler) as s:
        print(f'Serving {ROOT} on http://localhost:{PORT}/', flush=True)
        s.serve_forever()
