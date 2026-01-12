"""
Project A - Baseline Notification System
Synchronous, tightly coupled, blocking architecture.
Direct writes to DB and inline Email/SMS/WebSocket sending.
No queue, no retry, no deduplication, no scalability.
"""

import json
import time
from typing import Dict, Any
from datetime import datetime

# Mock database
class MockDatabase:
    def __init__(self):
        self.notifications = {}
        self.notification_count = 0
    
    def save_notification(self, notification_data: Dict[str, Any]) -> str:
        """Synchronously save notification to DB"""
        self.notification_count += 1
        notification_id = f"n_{self.notification_count}"
        notification_data['id'] = notification_id
        notification_data['timestamp'] = datetime.utcnow().isoformat()
        notification_data['status'] = 'sent'
        self.notifications[notification_id] = notification_data
        return notification_id


class BaselineEmailChannel:
    """Synchronous email sending - blocks on SMTP"""
    def __init__(self, latency_ms: float = 100):
        self.latency_ms = latency_ms
        self.sent_count = 0
    
    def send(self, email: str, subject: str, text: str) -> bool:
        """Blocking email send"""
        time.sleep(self.latency_ms / 1000.0)  # Simulate SMTP latency
        self.sent_count += 1
        return True


class BaselineSMSChannel:
    """Synchronous SMS sending - blocks on provider"""
    def __init__(self, latency_ms: float = 150):
        self.latency_ms = latency_ms
        self.sent_count = 0
    
    def send(self, phone: str, message: str) -> bool:
        """Blocking SMS send"""
        time.sleep(self.latency_ms / 1000.0)  # Simulate SMS provider latency
        self.sent_count += 1
        return True


class BaselineWebSocketChannel:
    """Synchronous WebSocket sending"""
    def __init__(self, latency_ms: float = 50):
        self.latency_ms = latency_ms
        self.sent_count = 0
    
    def send(self, client_id: str, message: str) -> bool:
        """Blocking WebSocket send"""
        time.sleep(self.latency_ms / 1000.0)  # Simulate network latency
        self.sent_count += 1
        return True


class BaselineNotificationController:
    """
    Baseline synchronous notification handler.
    Directly coupled, blocking, no queue, no retry.
    """
    def __init__(self):
        self.db = MockDatabase()
        self.email_channel = BaselineEmailChannel(latency_ms=100)
        self.sms_channel = BaselineSMSChannel(latency_ms=150)
        self.websocket_channel = BaselineWebSocketChannel(latency_ms=50)
        self.processed_notifications = []
        self.failed_notifications = []
    
    def send_notification(self, request_data: Dict[str, Any]) -> Dict[str, Any]:
        """
        Synchronously send notification through selected channel.
        Everything is blocking, single-threaded.
        """
        start_time = time.time()
        
        try:
            # Extract request data
            action = request_data.get('action')
            user_id = request_data.get('user_id')
            channel = request_data.get('channel')
            payload = request_data.get('payload', {})
            notification_id = request_data.get('notification_id')
            
            # Validate input
            if not channel:
                raise ValueError("Missing 'channel' field")
            if not user_id:
                raise ValueError("Missing 'user_id' field")
            
            # Prepare notification record
            notification_record = {
                'user_id': user_id,
                'channel': channel,
                'payload': payload,
                'notification_id': notification_id,
                'status': 'processing'
            }
            
            # Route to appropriate channel (BLOCKING)
            if channel == 'email':
                email = payload.get('email')
                subject = payload.get('subject', '')
                text = payload.get('text', '')
                if not email:
                    raise ValueError("Email channel requires 'email' in payload")
                self.email_channel.send(email, subject, text)
            
            elif channel == 'sms':
                phone = payload.get('phone')
                message = payload.get('message', '')
                if not phone:
                    raise ValueError("SMS channel requires 'phone' in payload")
                self.sms_channel.send(phone, message)
            
            elif channel == 'websocket':
                client_id = payload.get('client_id')
                message = payload.get('message', '')
                if not client_id:
                    raise ValueError("WebSocket channel requires 'client_id' in payload")
                self.websocket_channel.send(client_id, message)
            
            else:
                raise ValueError(f"Unknown channel: {channel}")
            
            # Save to database (BLOCKING)
            db_notification_id = self.db.save_notification(notification_record)
            
            elapsed_ms = (time.time() - start_time) * 1000
            
            response = {
                'status': 'sent',
                'notification_id': db_notification_id,
                'latency_ms': elapsed_ms
            }
            
            self.processed_notifications.append({
                'notification_id': db_notification_id,
                'latency_ms': elapsed_ms,
                'status': 'success'
            })
            
            return response
        
        except Exception as e:
            elapsed_ms = (time.time() - start_time) * 1000
            error_response = {
                'status': 'failed',
                'error': str(e),
                'latency_ms': elapsed_ms
            }
            
            self.failed_notifications.append({
                'request': request_data,
                'error': str(e),
                'latency_ms': elapsed_ms
            })
            
            return error_response
    
    def get_stats(self) -> Dict[str, Any]:
        """Return current statistics"""
        total_processed = len(self.processed_notifications)
        total_failed = len(self.failed_notifications)
        
        if self.processed_notifications:
            avg_latency = sum(n['latency_ms'] for n in self.processed_notifications) / total_processed
        else:
            avg_latency = 0
        
        return {
            'total_processed': total_processed,
            'total_failed': total_failed,
            'success_rate': (total_processed / (total_processed + total_failed) * 100) if (total_processed + total_failed) > 0 else 0,
            'avg_latency_ms': avg_latency,
            'email_sent': self.email_channel.sent_count,
            'sms_sent': self.sms_channel.sent_count,
            'websocket_sent': self.websocket_channel.sent_count
        }


# Flask app setup
try:
    from flask import Flask, request, jsonify
    
    app = Flask(__name__)
    controller = BaselineNotificationController()
    
    @app.route('/notify', methods=['POST'])
    def notify():
        """POST /notify - synchronously send a notification"""
        try:
            request_data = request.get_json()
            result = controller.send_notification(request_data)
            return jsonify(result), 200
        except Exception as e:
            return jsonify({'error': str(e)}), 400
    
    @app.route('/stats', methods=['GET'])
    def stats():
        """GET /stats - return statistics"""
        return jsonify(controller.get_stats()), 200
    
    if __name__ == '__main__':
        app.run(host='127.0.0.1', port=5000, debug=False, threaded=False)

except ImportError:
    print("Flask not installed. Create a simple test runner instead.")
