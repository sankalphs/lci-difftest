FROM alpine:3.20
ARG VERSION
RUN echo "$VERSION" > /version
COPY selftest.sh /
CMD ["sleep", "600"]
