FROM python:3.12-alpine

WORKDIR /app

COPY app.py /app/app.py

# Port hanya di-expose secara internal di jaringan Docker (TIDAK dipublish ke host)
EXPOSE 5000

CMD ["python", "-u", "/app/app.py"]
