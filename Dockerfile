FROM python:3.12-slim

WORKDIR /app

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY . .

# Rend les deux services accessibles depuis l'extérieur du conteneur
ENV HOTE=0.0.0.0 PYTHONUNBUFFERED=1

EXPOSE 8000 7860

CMD ["sh", "start.sh"]
