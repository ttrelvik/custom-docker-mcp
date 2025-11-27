# ~/services/custom-docker-mcp/Dockerfile
FROM python:3.11-slim

# Install dependencies
RUN pip install --no-cache-dir mcp docker

# Copy our script
WORKDIR /app
COPY server.py .

# Run the script
ENTRYPOINT ["python", "server.py"]