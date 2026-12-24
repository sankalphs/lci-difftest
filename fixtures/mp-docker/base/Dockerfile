FROM alpine:3.20
ENV FROM_IMG=img FROM_YML=overridden
COPY . /ctx
COPY entry.sh post.sh /
RUN chmod +x /entry.sh /post.sh
ENTRYPOINT ["/entry.sh"]
CMD ["default", "cmd"]
