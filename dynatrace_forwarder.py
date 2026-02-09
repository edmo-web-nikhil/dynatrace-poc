"""
This script tails a log file and forwards new lines to Dynatrace Log Ingest API v2
For look into the documentation: https://www.dynatrace.com/support/help/extend-dynatrace/log-monitoring/log-forwarding/log-ingest-api-v2
"""


# import requests
# import json
# import time
# import os
# from typing import List, Dict
# from datetime import datetime
# from dotenv import load_dotenv

# # Load environment variables
# load_dotenv()

# class DynatraceLogForwarder:
#     """
#     Forwards logs to Dynatrace Log Ingest API v2
#     """
    
#     def __init__(self, endpoint: str, api_token: str, batch_size: int = 100):
#         """
#         Initialize the log forwarder
        
#         Args:
#             endpoint: Dynatrace log ingest endpoint (e.g., https://{your-environment-id}.live.dynatrace.com/api/v2/logs/ingest)
#             api_token: Dynatrace API token with logs.ingest permission
#             batch_size: Number of logs to batch before sending
#         """
#         self.endpoint = endpoint
#         self.api_token = api_token
#         self.batch_size = batch_size
#         self.log_buffer = []
        
#     def add_log(self, log_entry: Dict):
#         """Add a log entry to the buffer"""
#         self.log_buffer.append(log_entry)
        
#         if len(self.log_buffer) >= self.batch_size:
#             self.flush()
    
#     def flush(self):
#         """Send buffered logs to Dynatrace"""
#         if not self.log_buffer:
#             return
        
#         try:
#             headers = {
#                 'Authorization': f'Api-Token {self.api_token}',
#                 'Content-Type': 'application/json; charset=utf-8'
#             }
            
#             # Prepare payload - Dynatrace expects an array of log entries
#             payload = self.log_buffer
            
#             response = requests.post(
#                 self.endpoint,
#                 headers=headers,
#                 json=payload,
#                 timeout=10
#             )
            
#             if response.status_code == 200:
#                 print(f"Successfully sent {len(self.log_buffer)} logs to Dynatrace")
#                 self.log_buffer = []
#             else:
#                 print(f"Failed to send logs: {response.status_code} - {response.text}")
                
#         except Exception as e:
#             print(f"Error sending logs to Dynatrace: {str(e)}")
    
#     def send_log_line(self, log_line: str):
#         """
#         Parse a JSON log line and send to Dynatrace
        
#         Args:
#             log_line: JSON formatted log string
#         """
#         try:
#             log_data = json.loads(log_line)
            
#             # Format for Dynatrace Log Ingest API v2
#             dynatrace_log = {
#                 'content': log_data.get('message', ''),
#                 'timestamp': log_data.get('timestamp', datetime.now().utcnow().isoformat() + 'Z'),
#                 'loglevel': log_data.get('loglevel', 'INFO'),
#                 'service.name': log_data.get('service.name', 'unknown'),
#                 'service.version': log_data.get('service.version', ''),
#             }
            
#             # Add optional attributes
#             if 'request.id' in log_data:
#                 dynatrace_log['request.id'] = log_data['request.id']
#             if 'user.id' in log_data:
#                 dynatrace_log['user.id'] = log_data['user.id']
#             if 'endpoint' in log_data:
#                 dynatrace_log['endpoint'] = log_data['endpoint']
#             if 'exception' in log_data:
#                 dynatrace_log['exception'] = log_data['exception']
#             if 'log.source' in log_data:
#                 dynatrace_log['log.source'] = log_data['log.source']
                
#             self.add_log(dynatrace_log)
            
#         except json.JSONDecodeError:
#             print(f"Failed to parse log line: {log_line}")


# def tail_and_forward(log_file: str, forwarder: DynatraceLogForwarder):
#     """
#     Tail a log file and forward new lines to Dynatrace
    
#     Args:
#         log_file: Path to the log file to tail
#         forwarder: DynatraceLogForwarder instance
#     """
#     print(f"Starting to tail {log_file}...")
    
#     try:
#         with open(log_file, 'r') as file:
#             # Go to end of file
#             file.seek(0, 2)
            
#             while True:
#                 line = file.readline()
                
#                 if line:
#                     line = line.strip()
#                     if line:
#                         forwarder.send_log_line(line)
#                 else:
#                     # Flush any buffered logs
#                     forwarder.flush()
#                     time.sleep(0.1)
                    
#     except KeyboardInterrupt:
#         print("\nStopping log forwarder...")
#         forwarder.flush()
#     except Exception as e:
#         print(f"Error tailing log file: {str(e)}")
#         forwarder.flush()


# if __name__ == '__main__':
#     # Configuration
#     DYNATRACE_ENDPOINT = os.getenv('DYNATRACE_LOG_INGEST_URL') or "https://qxt63250.live.dynatrace.com/api/v2/logs/ingest"
#     DYNATRACE_TOKEN = os.environ.get('DYNATRACE_API_TOKEN') 
#     print("DYNATRACE_LOG_INGEST_URL:", DYNATRACE_ENDPOINT)
#     print("DYNATRACE_API_TOKEN:", DYNATRACE_TOKEN)

#     LOG_FILE = os.getenv('LOG_FILE', 'app.log')
    
#     if not DYNATRACE_ENDPOINT or not DYNATRACE_TOKEN:
#         print("ERROR: Please set DYNATRACE_LOG_INGEST_URL and DYNATRACE_API_TOKEN environment variables")
#         print("\nExample:")
#         print("export DYNATRACE_LOG_INGEST_URL='https://{your-env-id}.live.dynatrace.com/api/v2/logs/ingest'")
#         print("export DYNATRACE_API_TOKEN='dt0c01.XXXXXXXX...'")
#         exit(1)
    
#     print(f"Dynatrace Log Forwarder Configuration:")
#     print(f"  Endpoint: {DYNATRACE_ENDPOINT}")
#     print(f"  Log File: {LOG_FILE}")
#     print(f"  Batch Size: 100")
#     print()
    
#     # Create forwarder instance
#     forwarder = DynatraceLogForwarder(
#         endpoint=DYNATRACE_ENDPOINT,
#         api_token=DYNATRACE_TOKEN,
#         batch_size=100
#     )
    
#     # Start tailing and forwarding
#     tail_and_forward(LOG_FILE, forwarder)