FROM python:3.12-alpine

LABEL org.opencontainers.image.title="gzctf-cookie" \
      org.opencontainers.image.description="C00K13 BAKERY - cookie web challenge for GZCTF (sign-in level)" \
      org.opencontainers.image.source="https://github.com/dez-eng/gzctf-cookie"

WORKDIR /app
COPY app.py /app/app.py

ENV PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1 \
    PORT=8000

RUN adduser -D -H -s /sbin/nologin ctf
USER ctf

EXPOSE 8000
CMD ["python3", "-u", "/app/app.py"]
