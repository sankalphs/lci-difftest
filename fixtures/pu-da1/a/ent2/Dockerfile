FROM alpine:3.20
RUN printf '#!/bin/sh\necho "DIFF::$INPUT_WORD.one=$#:$*"\n' > /one.sh && printf '#!/bin/sh\necho "DIFF::$INPUT_WORD.two=$#:$*"\n' > /two.sh && chmod +x /*.sh
ENTRYPOINT ["/one.sh"]
CMD ["cmd"]
