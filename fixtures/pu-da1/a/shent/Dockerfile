FROM alpine:3.20 AS b
WORKDIR /b
COPY . .
RUN ls -A | tr '\n' ' ' > /list && echo built > /art
FROM alpine:3.20
COPY --from=b /art /list /
ENV N=1
CMD ["c1"]
ENTRYPOINT echo "DIFF::shent=$(cat /art) $(cat /list) $0 $# $1"
