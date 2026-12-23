FROM busybox:1.35-musl
ENTRYPOINT ["sh", "-c", "echo DIFF::from=$(test -e /etc/alpine-release && echo stale || echo busybox)"]
