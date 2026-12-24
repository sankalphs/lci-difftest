import http.server, sys, time
time.sleep(float(sys.argv[2]))          # the start time of the server
http.server.HTTPServer(("127.0.0.1", int(sys.argv[1])), http.server.SimpleHTTPRequestHandler).serve_forever()
