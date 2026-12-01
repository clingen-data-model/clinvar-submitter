# clinvarscv on Cloud Run (clingen-dev). Serves main.py's findByLocalKey with
# Google's Functions Framework, as the gen2 Cloud Function runtime did.
# Built and deployed by .github/workflows/deploy.yaml.
FROM python:3.12-slim

WORKDIR /app

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt functions-framework==3.9.2

COPY main.py .

# Listens on $PORT, which Cloud Run sets.
CMD ["functions-framework", "--target=findByLocalKey"]
