FROM alpine:3.20 AS base
ARG VER=dev
RUN echo "v=$VER" > /v
FROM base AS test
COPY t.sh /t.sh
RUN sh /t.sh
FROM base
COPY t.sh /
CMD ["cat", "/v"]
