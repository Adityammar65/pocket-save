FROM python:3.12-slim

RUN apt-get update && apt-get install -y --no-install-recommends ffmpeg && rm -rf /var/lib/apt/lists/*

WORKDIR /app
COPY requirements.txt ./requirements.txt
RUN pip install --no-cache-dir -r requirements.txt
COPY app ./app

ENV POCKET_SAVE_DATA_DIR=/data
ENV POCKET_SAVE_DOWNLOAD_DIR=/downloads
EXPOSE 14005

CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "14005"]
