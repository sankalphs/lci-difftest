FROM redis:7-alpine
ENTRYPOINT ["sh","-c","echo \"DIFF::$INPUT_K.byname=$(redis-cli -h redis ping)\""]
