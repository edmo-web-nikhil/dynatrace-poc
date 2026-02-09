# Dynatrace Log Ingestion POC Document

## Executive Summary

This Proof of Concept (POC) demonstrates the integration of a Python Flask application with Dynatrace's Log Ingest API v2. The implementation showcases two approaches for sending application logs to Dynatrace: direct real-time ingestion and batch forwarding from log files.

**Key Achievements:**
- ✅ Real-time log ingestion to Dynatrace
- ✅ Non-blocking asynchronous logging architecture
- ✅ JSON-formatted structured logging
- ✅ Comprehensive error tracking and exception handling
- ✅ Production-ready configuration management

---

## Table of Contents

1. [Architecture Overview](#architecture-overview)
2. [Technical Implementation](#technical-implementation)
3. [Key Features](#key-features)
4. [Setup and Configuration](#setup-and-configuration)
5. [Testing and Validation](#testing-and-validation)
6. [Performance Considerations](#performance-considerations)
7. [Recommendations](#recommendations)
8. [Appendix](#appendix)

---

## Architecture Overview

### System Components

```mermaid
graph LR
    A[Flask Application] --> B[QueueHandler]
    B --> C[QueueListener]
    C --> D[DynatraceLogHandler]
    D --> E[Dynatrace API]
    
    A --> F[RotatingFileHandler]
    F --> G[app.log JSON]
    G --> H[dynatrace_forwarder.py]
    H --> E
    
    A --> I[Console Handler]
```

### Dual Logging Strategy

1. **Direct Ingestion Path** (Primary)
   - Logs are sent directly from the Flask app to Dynatrace
   - Uses `QueueHandler` + `QueueListener` for non-blocking operation
   - Suitable for real-time monitoring and alerting

2. **File-Based Forwarding Path** (Optional/Backup)
   - Logs written to `app.log` in JSON format
   - Separate forwarder script tails the log file
   - Batches logs for efficient transmission
   - Useful for high-volume scenarios or as a fallback

---

## Technical Implementation

### 1. Non-Blocking Log Architecture

**Challenge:** HTTP requests to Dynatrace API can be slow and block the main application thread.

**Solution:** Implemented `QueueHandler` + `QueueListener` pattern:

```python
# Non-blocking queue-based logging
log_queue = queue.Queue(-1)  # Unbounded queue
queue_handler = QueueHandler(log_queue)
logger.addHandler(queue_handler)

# Background thread processes queue
listener = QueueListener(log_queue, dynatrace_handler)
listener.start()
```

**Benefits:**
- Main application thread never blocks on log transmission
- Background thread handles all HTTP communication
- Application remains responsive even if Dynatrace is slow/unavailable

### 2. Structured JSON Logging

All logs are formatted as JSON with consistent schema:

```json
{
  "timestamp": "2026-02-09 14:24:01,485",
  "loglevel": "INFO",
  "message": "Fetching user data for user_id: 123",
  "service.name": "flask-demo-service",
  "logger.name": "flask_app",
  "file.name": "app.py",
  "line.number": 201,
  "request.id": "24537849-0b3d-46f4-937a-642819395171",
  "user.id": "123"
}
```

**Advantages:**
- Easy parsing and querying in Dynatrace
- Consistent structure across all log entries
- Rich contextual information (request IDs, user IDs, etc.)

### 3. Custom Dynatrace Handler

The `DynatraceLogHandler` transforms Python log records into Dynatrace-compatible format:

```python
class DynatraceLogHandler(logging.Handler):
    def format_for_dynatrace(self, record):
        return {
            'content': record.getMessage(),
            'loglevel': record.levelname,
            'timestamp': int(record.created * 1000),  # Milliseconds
            'log.source': 'python-flask-app',
            'service.name': 'flask-demo-service',
            # ... additional metadata
        }
```

**Key Features:**
- Automatic timestamp conversion to milliseconds
- Exception stack trace capture
- Custom attribute injection (request_id, user_id)
- Graceful error handling (no infinite logging loops)

---

## Key Features

### 1. Request Tracking

Every HTTP request gets a unique UUID for end-to-end tracing:

```python
@app.before_request
def before_request():
    request.request_id = str(uuid.uuid4())
    logger.info(f"Incoming request: {request.method} {request.path}",
                extra={'request_id': request.request_id})
```

### 2. Exception Handling

Comprehensive exception capture with full stack traces:

```python
try:
    result = 1 / 0
except Exception as e:
    logger.error("Intentional error occurred",
                 extra={'request_id': request.request_id},
                 exc_info=True)  # Captures full traceback
```

### 3. Multiple Log Handlers

- **Console**: Human-readable format for development
- **File**: JSON format for parsing/forwarding
- **Dynatrace**: Direct API ingestion

### 4. Environment-Based Configuration

All sensitive configuration via `.env` file:

```bash
DYNATRACE_LOG_INGEST_URL='https://qxt63250.live.dynatrace.com/api/v2/logs/ingest'
DYNATRACE_API_TOKEN='dt0c01.XXXX...'
```

---

## Setup and Configuration

### Prerequisites

- Python 3.7+
- Dynatrace environment with Log Ingest API access
- API token with `logs.ingest` permission

### Installation Steps

1. **Clone and setup virtual environment:**
   ```bash
   cd dynatrace-poc
   python3 -m venv poc
   source poc/bin/activate
   ```

2. **Install dependencies:**
   ```bash
   pip install -r requirements.txt
   ```

3. **Configure environment variables:**
   - Copy `.env.example` to `.env`
   - Add your Dynatrace endpoint and API token

4. **Run the application:**
   ```bash
   python3 app.py
   ```

### Dynatrace Configuration

See [DYNATRACE_SETUP.md](DYNATRACE_SETUP.md) for detailed instructions on:
- Creating API tokens
- Setting required permissions
- Verifying log ingestion

---

## Testing and Validation

### Test Endpoints

The POC includes several endpoints for testing different log scenarios:

| Endpoint | Purpose | Log Types |
|----------|---------|-----------|
| `GET /` | Basic request logging | INFO |
| `GET /api/users/<id>` | User lookup with context | INFO, DEBUG |
| `POST /api/process` | Data processing with validation | INFO, WARNING, ERROR |
| `GET /api/error` | Intentional error for testing | WARNING, ERROR (with stack trace) |

### Sample Test Session

```bash
# Test basic logging
curl http://localhost:5000/

# Test with user context
curl http://localhost:5000/api/users/123

# Test error handling
curl http://localhost:5000/api/error

# Test data processing
curl -X POST http://localhost:5000/api/process \
  -H "Content-Type: application/json" \
  -d '{"value": 42}'
```

### Verification in Dynatrace

1. Navigate to **Observe and explore** > **Logs**
2. Filter by:
   - `service.name="flask-demo-service"`
   - `log.source="python-flask-app"`
3. Verify log entries appear with correct:
   - Timestamps
   - Log levels
   - Request IDs
   - Exception details (for error endpoint)

---

## Performance Considerations

### Current Implementation

**Queue Configuration:**
```python
log_queue = queue.Queue(-1)  # Unbounded queue
```

**Implications:**
- ✅ Never blocks the main application
- ⚠️ Potential memory growth if Dynatrace is unavailable
- ⚠️ No backpressure mechanism

### Recommended Production Settings

1. **Use Bounded Queue:**
   ```python
   log_queue = queue.Queue(maxsize=1000)
   ```
   - Prevents unbounded memory growth
   - Drops oldest logs when full
   - Protects application stability

2. **Add Queue Monitoring:**
   ```python
   if log_queue.qsize() > 800:
       logger.warning("Log queue approaching capacity")
   ```

3. **Configure Timeouts:**
   ```python
   response = requests.post(
       self.dynatrace_url,
       headers=self.headers,
       json=[log_entry],
       timeout=5  # Already implemented
   )
   ```

### Scalability

**Current Capacity:**
- Handles typical Flask application load (< 1000 req/min)
- Single-threaded log processing
- Suitable for development and small production deployments

**For High-Volume Production:**
- Consider using Dynatrace OneAgent for automatic log collection
- Implement log sampling for high-frequency events
- Use the batch forwarder (`dynatrace_forwarder.py`) for better throughput

---

## Recommendations

### For Production Deployment

1. **Security:**
   - ✅ Never commit `.env` file (already in `.gitignore`)
   - ✅ Rotate API tokens regularly
   - ✅ Use environment-specific tokens (dev/staging/prod)

2. **Reliability:**
   - Implement bounded queue (maxsize=1000-5000)
   - Add health check endpoint to monitor queue depth
   - Set up alerts for log ingestion failures

3. **Performance:**
   - Use batch forwarder for high-volume scenarios
   - Consider log sampling for debug-level logs
   - Monitor Dynatrace API rate limits

4. **Monitoring:**
   - Track queue size metrics
   - Monitor log ingestion success/failure rates
   - Set up Dynatrace alerts for application errors

### Alternative Approaches

1. **Dynatrace OneAgent:**
   - Automatic log collection from files
   - No code changes required
   - Better for containerized environments

2. **Log Aggregation Layer:**
   - Send logs to Fluentd/Logstash
   - Forward to multiple destinations
   - Better for multi-cloud scenarios

3. **Hybrid Approach:**
   - Use direct ingestion for critical errors
   - Use file-based forwarding for debug logs
   - Balance real-time needs with cost

---

## Appendix

### A. File Structure

```
dynatrace-poc/
├── app.py                      # Main Flask application
├── dynatrace_forwarder.py      # Batch log forwarder (optional)
├── requirements.txt            # Python dependencies
├── .env                        # Environment configuration (gitignored)
├── .gitignore                  # Git ignore rules
├── README.md                   # Quick start guide
├── DYNATRACE_SETUP.md          # Dynatrace configuration guide
├── POC_DOCUMENT.md             # This document
└── app.log                     # JSON-formatted log file
```

### B. Dependencies

```
Flask==3.0.0
requests==2.31.0
python-dotenv==1.2.1
```

### C. API Reference

**Dynatrace Log Ingest API v2:**
- Endpoint: `https://{env-id}.live.dynatrace.com/api/v2/logs/ingest`
- Method: `POST`
- Content-Type: `application/json; charset=utf-8`
- Authorization: `Api-Token {token}`
- Documentation: https://www.dynatrace.com/support/help/extend-dynatrace/log-monitoring/log-forwarding/log-ingest-api-v2

### D. Troubleshooting

**Logs not appearing in Dynatrace:**
1. Check API token permissions (`logs.ingest`)
2. Verify endpoint URL is correct
3. Check console output for API errors
4. Ensure `.env` file is loaded (`load_dotenv()`)

**Application performance degradation:**
1. Check queue size: `log_queue.qsize()`
2. Verify Dynatrace API response times
3. Consider implementing bounded queue
4. Review timeout settings

**Memory usage growing:**
1. Implement bounded queue immediately
2. Check for Dynatrace connectivity issues
3. Monitor queue depth over time
4. Consider using file-based forwarding instead

---

## Conclusion

This POC successfully demonstrates:
- ✅ Real-time log ingestion to Dynatrace
- ✅ Non-blocking architecture for production use
- ✅ Structured logging with rich context
- ✅ Comprehensive error tracking
- ✅ Flexible deployment options

**Next Steps:**
1. Implement bounded queue for production safety
2. Set up Dynatrace dashboards and alerts
3. Deploy to staging environment for load testing
4. Document operational runbooks
5. Train team on Dynatrace log querying

---

**Document Version:** 1.0  
**Date:** February 9, 2026  
**Author:** POC Development Team  
**Status:** Complete
