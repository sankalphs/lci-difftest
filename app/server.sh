while true; do printf "HTTP/1.0 200 OK\r\n\r\nrev=%s\n" "$(cat /rev)" | nc -l -p 8080 >/dev/null; done
