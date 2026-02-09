import os
import logging
import json
import requests
from flask import Flask, request, jsonify
from logging.handlers import RotatingFileHandler, QueueHandler
import queue
import uuid
from datetime import datetime
from dotenv import load_dotenv

# Load environment variables from .env file
load_dotenv()

app = Flask(__name__)

# Dynatrace Configuration
DYNATRACE_LOG_INGEST_URL = os.environ.get('DYNATRACE_LOG_INGEST_URL')
DYNATRACE_API_TOKEN = os.environ.get('DYNATRACE_API_TOKEN')

if not DYNATRACE_LOG_INGEST_URL or not DYNATRACE_API_TOKEN:
    # Fallback/Check for the other naming convention just in case while transitioning
    DYNATRACE_LOG_INGEST_URL = DYNATRACE_LOG_INGEST_URL or "https://qxt63250.live.dynatrace.com/api/v2/logs/ingest"
    DYNATRACE_API_TOKEN = DYNATRACE_API_TOKEN or os.environ.get('DYNATRACE_LOG_INGESTION_API_KEY')

if not DYNATRACE_API_TOKEN:
    raise ValueError("DYNATRACE_API_TOKEN environment variable is not set")

class DynatraceLogHandler(logging.Handler):
    """Custom handler to send logs to Dynatrace"""
    
    def __init__(self, dynatrace_url, api_token):
        super().__init__()
        self.dynatrace_url = dynatrace_url
        self.api_token = api_token
        self.headers = {
            'Authorization': f'Api-Token {api_token}',
            'Content-Type': 'application/json; charset=utf-8'
        }
    
    def emit(self, record):
        try:
            log_entry = self.format_for_dynatrace(record)
            self.send_to_dynatrace(log_entry)
        except Exception as e:
            # Avoid infinite loop by not logging this error
            print(f"Error sending log to Dynatrace: {e}")
    
    def format_for_dynatrace(self, record):
        """Format log record for Dynatrace Log Ingest API"""
        log_data = {
            'content': record.getMessage(),
            'loglevel': record.levelname,
            'timestamp': int(record.created * 1000),  # Convert to milliseconds
            'log.source': 'python-flask-app',
            'service.name': 'flask-demo-service',
            'host.name': 'demo-host',
            'dt.entity.process_group_instance': 'PROCESS_GROUP_INSTANCE-YOUR_ID',  # Optional
            # Add custom attributes
            'logger.name': record.name,
            'thread.name': record.threadName,
            'file.name': record.filename,
            'line.number': record.lineno,
        }
        
        # Add exception info if present
        if record.exc_info:
            log_data['exception.type'] = record.exc_info[0].__name__
            log_data['exception.message'] = str(record.exc_info[1])
            log_data['stack.trace'] = self.formatter.formatException(record.exc_info)
        
        # Add extra fields if any
        if hasattr(record, 'user_id'):
            log_data['user.id'] = record.user_id
        if hasattr(record, 'request_id'):
            log_data['request.id'] = record.request_id
        
        return log_data
    
    def send_to_dynatrace(self, log_entry):
        """Send log to Dynatrace via HTTP POST"""
        try:
            response = requests.post(
                self.dynatrace_url,
                headers=self.headers,
                json=[log_entry],  # API expects array of logs
                timeout=5
            )
            if response.status_code not in [200, 204]:
                print(f"Dynatrace API error: {response.status_code} - {response.text}")
        except requests.exceptions.RequestException as e:
            print(f"Failed to send log to Dynatrace: {e}")


class JsonFormatter(logging.Formatter):
    """Custom JSON formatter for logs"""
    def format(self, record):
        log_data = {
            'timestamp': self.formatTime(record, self.datefmt),
            'loglevel': record.levelname,
            'message': record.getMessage(),
            'service.name': 'flask-demo-service',
            'logger.name': record.name,
            'file.name': record.filename,
            'line.number': record.lineno,
        }
        
        # Add request_id if present
        if hasattr(record, 'request_id'):
            log_data['request.id'] = record.request_id
        if hasattr(record, 'user_id'):
            log_data['user.id'] = record.user_id
            
        # Add exception info
        if record.exc_info:
            log_data['exception'] = self.formatException(record.exc_info)
            
        return json.dumps(log_data)

def setup_logging():
    """Configure logging with multiple handlers"""
    
    # Create logger
    logger = logging.getLogger('flask_app')
    logger.setLevel(logging.DEBUG)
    
    # Console handler
    console_handler = logging.StreamHandler()
    console_handler.setLevel(logging.INFO)
    console_format = logging.Formatter(
        '%(asctime)s - %(name)s - %(levelname)s - %(message)s'
    )
    console_handler.setFormatter(console_format)
    
    # File handler (rotating) - JSON formatted for dynatrace_forwarder
    file_handler = RotatingFileHandler(
        'app.log', 
        maxBytes=10485760,  # 10MB
        backupCount=5
    )
    file_handler.setLevel(logging.DEBUG)
    file_handler.setFormatter(JsonFormatter())
    
    # Dynatrace handler
    dynatrace_handler = DynatraceLogHandler(
        DYNATRACE_LOG_INGEST_URL,
        DYNATRACE_API_TOKEN
    )
    dynatrace_handler.setLevel(logging.INFO)
    dynatrace_format = logging.Formatter('%(message)s')
    dynatrace_handler.setFormatter(dynatrace_format)
    
    # Add handlers to logger
    logger.addHandler(console_handler)
    logger.addHandler(file_handler)
    
    # Non-blocking Dynatrace handler using QueueHandler
    log_queue = queue.Queue(-1)  # Unlimited size
    queue_handler = QueueHandler(log_queue)
    queue_handler.setLevel(logging.INFO)
    logger.addHandler(queue_handler)
    
    # Start the listener in a background thread
    from logging.handlers import QueueListener
    listener = QueueListener(log_queue, dynatrace_handler)
    listener.start()
    
    return logger

# Initialize logging
logger = setup_logging()

# Middleware to add request ID to all logs
@app.before_request
def before_request():
    request.request_id = str(uuid.uuid4())
    logger.info(
        f"Incoming request: {request.method} {request.path}",
        extra={'request_id': request.request_id}
    )

@app.after_request
def after_request(response):
    logger.info(
        f"Request completed: {request.method} {request.path} - Status: {response.status_code}",
        extra={'request_id': request.request_id}
    )
    return response

# Routes
@app.route('/')
def home():
    logger.info("Home endpoint accessed", extra={'request_id': request.request_id})
    return jsonify({
        'message': 'Welcome to Flask Dynatrace Demo',
        'request_id': request.request_id
    })

@app.route('/api/users/<user_id>')
def get_user(user_id):
    logger.info(
        f"Fetching user data for user_id: {user_id}",
        extra={'request_id': request.request_id, 'user_id': user_id}
    )
    
    # Simulate user lookup
    user_data = {
        'user_id': user_id,
        'name': f'User {user_id}',
        'status': 'active'
    }
    
    logger.debug(
        f"User data retrieved: {user_data}",
        extra={'request_id': request.request_id, 'user_id': user_id}
    )
    
    return jsonify(user_data)

@app.route('/api/process', methods=['POST'])
def process_data():
    try:
        data = request.get_json()
        logger.info(
            f"Processing data: {data}",
            extra={'request_id': request.request_id}
        )
        
        # Simulate processing
        if not data or 'value' not in data:
            logger.warning(
                "Invalid data received - missing 'value' field",
                extra={'request_id': request.request_id}
            )
            return jsonify({'error': 'Missing value field'}), 400
        
        result = data['value'] * 2
        
        logger.info(
            f"Data processed successfully. Result: {result}",
            extra={'request_id': request.request_id}
        )
        
        return jsonify({'result': result})
        
    except Exception as e:
        logger.error(
            f"Error processing data: {str(e)}",
            extra={'request_id': request.request_id},
            exc_info=True
        )
        return jsonify({'error': 'Internal server error'}), 500

@app.route('/api/error')
def trigger_error():
    """Endpoint to trigger an error for testing"""
    logger.warning(
        "Error endpoint triggered",
        extra={'request_id': request.request_id}
    )
    try:
        # Intentional error
        result = 1 / 0
    except Exception as e:
        logger.error(
            "Intentional error occurred",
            extra={'request_id': request.request_id},
            exc_info=True
        )
        return jsonify({'error': 'An error occurred'}), 500

if __name__ == '__main__':
    logger.info("Starting Flask application")
    app.run(host='0.0.0.0', port=5000, debug=True)