FROM python:3.11-slim
RUN pip install --no-cache-dir requests
COPY claim.py /app/claim.py
CMD ["python3", "-u", "/app/claim.py", "--daemon"]
