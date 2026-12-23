FROM python:3.12-alpine AS test
WORKDIR /src
COPY . .
RUN python -m unittest -q
FROM python:3.12-alpine
COPY --from=test /src/check.py /check.py
ENTRYPOINT ["python", "-u", "/check.py"]
