import http.server,os,threading,time
V=['','']
def poll():
    while True:
        m=os.stat('src/v.txt').st_mtime_ns
        if m!=V[1]: V[0]=open('src/v.txt').read().strip(); V[1]=m
        time.sleep(.1)
threading.Thread(target=poll,daemon=True).start()
class H(http.server.BaseHTTPRequestHandler):
    def do_GET(s): s.send_response(200); s.end_headers(); s.wfile.write(V[0].encode())
    def log_message(s,*a): pass
http.server.HTTPServer(('127.0.0.1',18474),H).serve_forever()
