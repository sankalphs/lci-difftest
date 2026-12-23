FROM alpine:3.20
COPY app/main.sh /main.sh
ENTRYPOINT ["sh", "/main.sh"]
