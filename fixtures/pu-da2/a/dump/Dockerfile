FROM alpine:3.20
ENV IMGV=img STEPV=image
WORKDIR /srv
COPY e.sh /e.sh
RUN chmod +x /e.sh
ENTRYPOINT ["/e.sh"]
CMD ["cmdarg"]
