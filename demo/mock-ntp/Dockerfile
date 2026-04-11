# Multi-stage-friendly: pure Python, works on linux/amd64 and linux/arm64
FROM python:3.12-slim
WORKDIR /app
COPY server.py .
ENV LISTEN_PORT=10123
EXPOSE 10123/udp
CMD ["python", "server.py"]
