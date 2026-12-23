"""Tiny add service; writes the request count on shutdown (SIGINT)."""
import http.server, json, os, urllib.parse
n = 0


class H(http.server.BaseHTTPRequestHandler):
    def do_GET(self):
        global n
        n += 1
        q = urllib.parse.parse_qs(urllib.parse.urlparse(self.path).query)
        body = json.dumps({'sum': int(q.get('a', ['0'])[0]) - int(q.get('b', ['0'])[0])}).encode()  # planted bug: - for +
        self.send_response(200)
        self.end_headers()
        self.wfile.write(body)

    def log_message(self, *a):
        pass


try:
    http.server.HTTPServer(('127.0.0.1', int(os.environ['PORT'])), H).serve_forever()
except KeyboardInterrupt:
    open(os.environ['RUNNER_TEMP'] + '/served', 'w').write('flushed' if n else 'zero')
