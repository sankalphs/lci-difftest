FROM alpine:3.20 AS build
RUN echo built > /b
FROM busybox:1.36
COPY --from=build /b /b
ENTRYPOINT echo "DIFF::multi.v=$(cat /b) $0 $1"
