FROM alpine:3.20
COPY e.sh pre.sh post.sh /
RUN chmod +x /e.sh /pre.sh /post.sh
ENTRYPOINT ["/e.sh"]
