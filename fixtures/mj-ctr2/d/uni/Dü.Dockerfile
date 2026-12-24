FROM alpine:3.20
COPY e.sh /e.sh
COPY ["e.sh","/my dir/e.sh"]
COPY ["e.sh","/e2\\$x.sh"]
RUN chmod +x /e*.sh "/my dir/e.sh"
ENTRYPOINT ["/e.sh"]
