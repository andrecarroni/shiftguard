FROM python:3.12-slim
WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY shiftguard ./shiftguard
COPY examples ./examples
COPY static ./static
RUN useradd --create-home --uid 10001 app
USER app
EXPOSE 8080
CMD ["uvicorn","shiftguard.api:app","--host","0.0.0.0","--port","8080"]
