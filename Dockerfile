FROM python:3.12-slim
WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY fmilab ./fmilab
COPY tools ./tools
RUN python3 tools/fetch_fmus.py
EXPOSE 8080
CMD ["python3", "-m", "fmilab.api"]
