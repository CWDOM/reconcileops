FROM python:3.12-slim
WORKDIR /app
COPY . .
RUN python -m unittest discover -s tests -v
RUN useradd --create-home --uid 10001 app && mkdir /app/output && chown app:app /app/output
USER app
ENTRYPOINT ["python", "-m", "reconcileops"]
