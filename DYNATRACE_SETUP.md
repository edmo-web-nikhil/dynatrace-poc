# Dynatrace Configuration Guide

To enable log ingestion, you need to configure your Dynatrace environment and the application.

## 1. Dynatrace Environment Requirements

### Log Ingest API Endpoint
Your endpoint follows this format:
`https://{your-environment-id}.live.dynatrace.com/api/v2/logs/ingest`

### API Token
1. Go to **Manage** > **Access tokens**.
2. Click **Generate new token**.
3. Name your token (e.g., "Log Ingestion POC").
4. Assign the following scope:
   - `logs.ingest` (Ingest logs)
5. Click **Generate**.
6. **Copy the token immediately.**

## 2. Application Configuration

The application reads configuration from the `.env` file.

### Required Variables

| Variable | Description | Example |
| :--- | :--- | :--- |
| `DYNATRACE_LOG_INGEST_URL` | The full Log Ingest API endpoint. | `https://abc12345.live.dynatrace.com/api/v2/logs/ingest` |
| `DYNATRACE_API_TOKEN` | The generated API token. | `dt0c01.XXXX.XXXX` |

### Optional Variables

| Variable | Description | Default |
| :--- | :--- | :--- |
| `LOG_FILE` | Path to the log file for the forwarder. | `app.log` |

## 3. Verifying Ingestion

Once the application is running, you can verify logs in Dynatrace:
1. Go to **Observe and explore** > **Logs** (or **Log viewer**).
2. Filter for your application:
   - `service.name="flask-demo-service"`
   - `log.source="python-flask-app"`
