FROM alpine:3.20 AS b
COPY build/greet.txt /greet.txt
FROM busybox:1.36
COPY --from=b /greet.txt /greet.txt
CMD ["cat", "/greet.txt"]
