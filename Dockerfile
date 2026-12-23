FROM alpine:3.20 AS base
ARG REV=none
LABEL rev=$REV
COPY run.sh /run.sh
FROM base AS test
RUN sh -n /run.sh && sh /run.sh 0 && sh /run.sh 3
FROM base
USER nobody
ENTRYPOINT ["sh", "/run.sh"]
CMD ["0"]
