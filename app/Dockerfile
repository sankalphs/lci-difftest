FROM alpine:3.20 AS base
RUN echo base > /base
FROM base
ARG REV=none
RUN echo "$REV" > /rev
COPY server.sh /
EXPOSE 8080
CMD ["sh","/server.sh"]
