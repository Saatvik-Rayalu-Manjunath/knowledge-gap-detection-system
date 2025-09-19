# Production Deployment Guide

## Prerequisites

1. **Docker & Docker Compose** installed on your production server
2. **RunPod API Access** with valid API key and endpoint ID
3. **Zendesk API Access** with email and API token

## Environment Configuration

Create a `.env` file in the root directory with the following configuration:

```env
# RunPod LLM Configuration (Required)
RUNPOD_API_KEY=your_runpod_api_key_here
RUNPOD_ENDPOINT_ID=your_runpod_endpoint_id_here
RUNPOD_SYNC=0
RUNPOD_TIMEOUT_S=120

# Zendesk Configuration (Required)
ZENDESK_DOMAIN=your_company.zendesk.com
ZENDESK_EMAIL=your_zendesk_email@company.com
ZENDESK_API_TOKEN=your_zendesk_api_token_here

# Application Configuration
HOST=0.0.0.0
PORT=8000
LOG_LEVEL=WARNING
LOG_CONSOLE=true
LOG_FILE=true

# Database Configuration
QDRANT_URL=http://qdrant:6333
```

## Production Deployment

1. **Clone the repository:**
   ```bash
   git clone <your-repo-url>
   cd livingkb-runpod-stack
   ```

2. **Create and configure environment file:**
   ```bash
   cp PRODUCTION_SETUP.md .env
   # Edit .env with your actual credentials
   ```

3. **Start the production services:**
   ```bash
   docker-compose up -d
   ```

4. **Verify deployment:**
   ```bash
   docker-compose ps
   curl http://localhost:8000/healthz
   
   # Run production test
   python production_test.py
   ```

## Service URLs

- **Frontend:** http://localhost:8088
- **API:** http://localhost:8000
- **Qdrant Database:** http://localhost:6333

## Production Features

- **2 API Workers** for improved performance
- **Health Checks** for all services
- **Automatic Restart** on failures
- **Persistent Volume Storage** for Qdrant data
- **Optimized Logging** (WARNING level by default)
- **No Development Tools** (no --reload, test files removed)

## Monitoring

Check service health:
```bash
docker-compose logs api
docker-compose logs frontend
docker-compose logs qdrant
```

## Workflow Usage

1. **Zendesk Sync** - Syncs KB articles and tickets from Zendesk
2. **Gap Detection** - Finds knowledge gaps in your support tickets
3. **LLM Generation** - Generates new KB articles for identified gaps

## Security Notes

- All services run with restart policies
- Logs are structured and stored in `/logs` directory
- Environment variables are used for all sensitive configuration
- Frontend serves static files through Nginx

## Scaling

To scale API workers:
```bash
# Edit docker-compose.yml and increase --workers count
docker-compose up -d --scale api=1
```

## Backup

Backup Qdrant data:
```bash
docker-compose exec qdrant tar -czf /qdrant/storage/backup.tar.gz /qdrant/storage
```
