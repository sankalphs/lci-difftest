FROM alpine:3.20
RUN adduser -D -u 1001 u
USER u
ENTRYPOINT ["sh","-c","echo DIFF::user.id=$(id -u):$(id -g); echo DIFF::user.home=$HOME; touch /github/workspace/byuser && echo DIFF::user.ws=ok || echo DIFF::user.ws=no; echo k=v >> $GITHUB_OUTPUT && echo DIFF::user.out=ok || echo DIFF::user.out=no; touch $HOME/h && echo DIFF::user.homew=ok || echo DIFF::user.homew=no"]
