FROM alpine:3.20
RUN cat /proc/sys/kernel/random/uuid > /id
ENTRYPOINT ["sh", "-c", "echo id=$(cat /id) >> $GITHUB_OUTPUT"]
