# Dynatrace Log Ingestion POC

This repository contains a Proof of Concept (POC) for ingesting Python application logs into Dynatrace using the Log Ingest API v2.

## Project Structure

- `app.py`: A Flask application demonstrating direct log ingestion and local file logging.
- `dynatrace_forwarder.py`: A standalone script that tails the local log file and forwards logs to Dynatrace in batches.
- `requirements.txt`: Python dependencies.
- `.env`: Environment variables (API tokens, endpoints).
- `.gitignore`: Standard Python and project-specific ignores.

## Features

- **Direct Ingestion**: `app.py` uses a custom `DynatraceLogHandler` to send logs directly to Dynatrace.
- **Non-blocking Logging**: Uses `QueueHandler` and `QueueListener` in `app.py` to ensure log ingestion doesn't slow down the main application.
- **JSON Formatting**: Logs are written to `app.log` in JSON format, making them easy to parse for external forwarders.
- **Batched Forwarding**: `dynatrace_forwarder.py` can tail `app.log` and send logs in batches, which is more efficient for high-volume scenarios.

## Setup

1. **Clone the repository.**
2. **Create a virtual environment:**
   ```bash
   python3 -m venv poc
   source poc/bin/activate
   ```
3. **Install dependencies:**
   ```bash
   pip install -r requirements.txt
   ```
4. **Configure Environment Variables:**
   Copy `.env` and fill in your Dynatrace details (see [DYNATRACE_SETUP.md](DYNATRACE_SETUP.md)).

## Usage

### Running the Flask App
```bash
python3 app.py
```
Trigger logs by visiting:
- `http://localhost:5000/` (Home)
- `http://localhost:5000/api/users/123` (User lookup)
- `http://localhost:5000/api/error` (Trigger an error)

### Running the Log Forwarder
```bash
python3 dynatrace_forwarder.py
```
This script will tail `app.log` and forward any new JSON log entries to Dynatrace.
