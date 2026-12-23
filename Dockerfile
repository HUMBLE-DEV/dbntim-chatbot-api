FROM python:3.11-slim

WORKDIR /app

# Install dependencies
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Copy project files (keeps folder structure for files/ and webdbn/)
COPY . .

EXPOSE 8000

# Adjust "backend.main:app" if your main.py is in a different folder/name
CMD ["uvicorn", "files.main:app", "--host", "0.0.0.0", "--port", "8000"]