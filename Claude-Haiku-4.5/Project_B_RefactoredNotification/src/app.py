"""
Project B - Refactored High-Throughput Notification System
Asynchronous, decoupled, scalable architecture.
Uses Redis Stream for queuing, channel adapters, retry logic, and dead-letter queue.
Supports horizontal scaling with multiple consumers.
"""

import json
import time
import uuid
import threading
from typing import Dict, Any, Optional, List, Callable
from datetime import datetime, timedelta
from abc import ABC, abstractmethod
from collections import defaultdict

# Mock Redis Stream
class MockRedisStream:
    """Mock Redis Stream for queue management"""
    def __init__(self):
        self.streams = defaultdict(list)
        self.consumer_groups = defaultdict(dict)
        self.pending = defaultdict(list)
        self.ack_tracker = defaultdict(set)
        self.lock = threading.Lock()
    
    def add(self, stream_name: str, fields: Dict[str, Any]) -> str:
        """Add message to stream"""
        with self.lock:
            msg_id = f"{int(time.time() * 1000)}-{uuid.uuid4().hex[:8]}"
            message = {
                'id': msg_id,
                'data': fields,
                'timestamp': time.time(),
                'retries': 0,
                'last_error': None
            }
            self.streams[stream_name].append(message)
            return msg_id
    
    def read_group(self, stream_name: str, group_name: str, consumer_name: str,
                   count: int = 1, block_ms: int = 1000) -> List[Dict[str, Any]]:
        """Read messages from consumer group"""
        with self.lock:
            if stream_name not in self.streams:
                return []
            
            # Get unread messages
            messages = self.streams[stream_name][-count:] if self.streams[stream_name] else []
            
            # Track pending
            for msg in messages:
                if msg['id'] not in self.ack_tracker[f"{stream_name}:{group_name}"]:
                    self.pending[f"{stream_name}:{group_name}"].append(msg)
                    self.ack_tracker[f"{stream_name}:{group_name}"].add(msg['id'])
            
            return messages
    
    def ack(self, stream_name: str, group_name: str, msg_id: str):
        """Acknowledge message"""
        with self.lock:
            key = f"{stream_name}:{group_name}"
            self.pending[key] = [m for m in self.pending[key] if m['id'] != msg_id]
    
    def claim(self, stream_name: str, group_name: str, consumer_name: str,
              min_idle_time_ms: int) -> List[Dict[str, Any]]:
        """Claim pending messages that haven't been acked"""
        with self.lock:
            key = f"{stream_name}:{group_name}"
            now = time.time()
            claimed = []
            for msg in self.pending[key]:
                if (now - msg['timestamp']) > (min_idle_time_ms / 1000.0):
                    claimed.append(msg)
            return claimed


class MessageDeduplicator:
    """Track and deduplicate messages by notification_id"""
    def __init__(self, window_size_seconds: int = 3600):
        self.processed_ids = {}
        self.window_size = window_size_seconds
        self.lock = threading.Lock()
    
    def is_duplicate(self, notification_id: str) -> bool:
        """Check if notification_id was already processed"""
        with self.lock:
            if notification_id in self.processed_ids:
                processed_time = self.processed_ids[notification_id]
                if (time.time() - processed_time) < self.window_size:
                    return True
            return False
    
    def mark_processed(self, notification_id: str):
        """Mark notification_id as processed"""
        with self.lock:
            self.processed_ids[notification_id] = time.time()
    
    def cleanup_expired(self):
        """Remove expired entries"""
        with self.lock:
            now = time.time()
            expired = [k for k, v in self.processed_ids.items()
                      if (now - v) > self.window_size]
            for k in expired:
                del self.processed_ids[k]


class ChannelAdapter(ABC):
    """Abstract base class for channel adapters"""
    
    @abstractmethod
    def send(self, message: Dict[str, Any]) -> bool:
        """Send message through channel"""
        pass
    
    @abstractmethod
    def get_stats(self) -> Dict[str, Any]:
        """Get channel statistics"""
        pass


class AsyncEmailAdapter(ChannelAdapter):
    """Asynchronous email channel adapter"""
    def __init__(self, base_latency_ms: float = 100, failure_rate: float = 0.0):
        self.base_latency_ms = base_latency_ms
        self.failure_rate = failure_rate
        self.sent_count = 0
        self.failed_count = 0
        self.lock = threading.Lock()
    
    def send(self, message: Dict[str, Any]) -> bool:
        """Send email asynchronously"""
        import random
        try:
            if random.random() < self.failure_rate:
                with self.lock:
                    self.failed_count += 1
                raise RuntimeError("Simulated email failure")
            
            # Simulate async latency
            time.sleep((self.base_latency_ms / 1000.0) * random.uniform(0.8, 1.2))
            
            with self.lock:
                self.sent_count += 1
            return True
        except Exception as e:
            with self.lock:
                self.failed_count += 1
            raise
    
    def get_stats(self) -> Dict[str, Any]:
        with self.lock:
            return {
                'channel': 'email',
                'sent': self.sent_count,
                'failed': self.failed_count
            }


class AsyncSMSAdapter(ChannelAdapter):
    """Asynchronous SMS channel adapter"""
    def __init__(self, base_latency_ms: float = 150, failure_rate: float = 0.0):
        self.base_latency_ms = base_latency_ms
        self.failure_rate = failure_rate
        self.sent_count = 0
        self.failed_count = 0
        self.lock = threading.Lock()
    
    def send(self, message: Dict[str, Any]) -> bool:
        """Send SMS asynchronously"""
        import random
        try:
            if random.random() < self.failure_rate:
                with self.lock:
                    self.failed_count += 1
                raise RuntimeError("Simulated SMS failure")
            
            time.sleep((self.base_latency_ms / 1000.0) * random.uniform(0.8, 1.2))
            
            with self.lock:
                self.sent_count += 1
            return True
        except Exception as e:
            with self.lock:
                self.failed_count += 1
            raise
    
    def get_stats(self) -> Dict[str, Any]:
        with self.lock:
            return {
                'channel': 'sms',
                'sent': self.sent_count,
                'failed': self.failed_count
            }


class AsyncWebSocketAdapter(ChannelAdapter):
    """Asynchronous WebSocket channel adapter"""
    def __init__(self, base_latency_ms: float = 50, failure_rate: float = 0.0):
        self.base_latency_ms = base_latency_ms
        self.failure_rate = failure_rate
        self.sent_count = 0
        self.failed_count = 0
        self.lock = threading.Lock()
    
    def send(self, message: Dict[str, Any]) -> bool:
        """Send WebSocket message asynchronously"""
        import random
        try:
            if random.random() < self.failure_rate:
                with self.lock:
                    self.failed_count += 1
                raise RuntimeError("Simulated WebSocket failure")
            
            time.sleep((self.base_latency_ms / 1000.0) * random.uniform(0.8, 1.2))
            
            with self.lock:
                self.sent_count += 1
            return True
        except Exception as e:
            with self.lock:
                self.failed_count += 1
            raise
    
    def get_stats(self) -> Dict[str, Any]:
        with self.lock:
            return {
                'channel': 'websocket',
                'sent': self.sent_count,
                'failed': self.failed_count
            }


class MessageRouter:
    """Routes messages to appropriate channel adapters"""
    def __init__(self):
        self.adapters = {}
        self.routing_rules = {}
        self.lock = threading.Lock()
    
    def register_adapter(self, channel: str, adapter: ChannelAdapter):
        """Register a channel adapter"""
        with self.lock:
            self.adapters[channel] = adapter
    
    def route_message(self, message: Dict[str, Any]) -> bool:
        """Route message to appropriate channel"""
        channel = message.get('channel')
        
        with self.lock:
            if channel not in self.adapters:
                raise ValueError(f"Unknown channel: {channel}")
            
            adapter = self.adapters[channel]
        
        return adapter.send(message)
    
    def get_stats(self) -> Dict[str, Any]:
        with self.lock:
            stats = {}
            for channel, adapter in self.adapters.items():
                stats[channel] = adapter.get_stats()
            return stats


class NotificationService:
    """
    Refactored notification service with async queue, retry logic, and DLQ.
    Provides high-throughput, low-latency notification processing.
    """
    
    def __init__(self, max_retries: int = 3, retry_backoff_ms: int = 100):
        self.queue = MockRedisStream()
        self.router = MessageRouter()
        self.deduplicator = MessageDeduplicator()
        self.max_retries = max_retries
        self.retry_backoff_ms = retry_backoff_ms
        
        # Metrics
        self.queued_count = 0
        self.processed_count = 0
        self.failed_count = 0
        self.dead_letter_queue = []
        self.success_latencies = []
        self.lock = threading.Lock()
        
        # Register default channel adapters
        self.router.register_adapter('email', AsyncEmailAdapter(base_latency_ms=100))
        self.router.register_adapter('sms', AsyncSMSAdapter(base_latency_ms=150))
        self.router.register_adapter('websocket', AsyncWebSocketAdapter(base_latency_ms=50))
    
    def enqueue_notification(self, request_data: Dict[str, Any]) -> Dict[str, Any]:
        """
        Enqueue notification to async queue (fast return).
        Returns immediately with queued status.
        """
        enqueue_start = time.time()
        
        try:
            # Validate input
            channel = request_data.get('channel')
            user_id = request_data.get('user_id')
            notification_id = request_data.get('notification_id')
            payload = request_data.get('payload', {})
            
            if not channel:
                raise ValueError("Missing 'channel' field")
            if not user_id:
                raise ValueError("Missing 'user_id' field")
            
            # Generate notification_id if not provided
            if not notification_id:
                notification_id = f"n_{uuid.uuid4().hex[:12]}"
            
            # Check for duplicates
            if self.deduplicator.is_duplicate(notification_id):
                return {
                    'status': 'duplicate',
                    'notification_id': notification_id,
                    'message': 'Duplicate notification_id detected'
                }
            
            # Add to queue
            message = {
                'notification_id': notification_id,
                'user_id': user_id,
                'channel': channel,
                'payload': payload,
                'enqueue_time': time.time(),
                'retries': 0
            }
            
            msg_id = self.queue.add('notifications', message)
            
            with self.lock:
                self.queued_count += 1
                self.deduplicator.mark_processed(notification_id)
            
            enqueue_latency_ms = (time.time() - enqueue_start) * 1000
            
            return {
                'status': 'queued',
                'notification_id': notification_id,
                'queue_message_id': msg_id,
                'enqueue_latency_ms': enqueue_latency_ms
            }
        
        except Exception as e:
            return {
                'status': 'failed',
                'error': str(e)
            }
    
    def process_queue(self, consumer_name: str = 'consumer-1', batch_size: int = 10):
        """
        Consumer worker that processes messages from queue.
        Can be run in multiple threads for horizontal scaling.
        """
        self.queue.consumer_groups['notifications']['workers'] = True
        
        while True:
            try:
                # Read from queue
                messages = self.queue.read_group('notifications', 'workers', consumer_name,
                                                 count=batch_size, block_ms=100)
                
                if not messages:
                    continue
                
                for message in messages:
                    self._process_message(message)
                    self.queue.ack('notifications', 'workers', message['id'])
            
            except Exception as e:
                print(f"Consumer {consumer_name} error: {e}")
                time.sleep(0.1)
    
    def _process_message(self, message: Dict[str, Any]):
        """Process a single message with retry logic"""
        start_time = time.time()
        message_data = message.get('data', message)
        
        for attempt in range(self.max_retries + 1):
            try:
                # Route to channel adapter
                self.router.route_message(message_data)
                
                # Success
                elapsed_ms = (time.time() - start_time) * 1000
                with self.lock:
                    self.processed_count += 1
                    self.success_latencies.append(elapsed_ms)
                
                return
            
            except Exception as e:
                if attempt < self.max_retries:
                    # Retry with backoff
                    time.sleep((self.retry_backoff_ms * (2 ** attempt)) / 1000.0)
                else:
                    # All retries exhausted, move to DLQ
                    with self.lock:
                        self.failed_count += 1
                        self.dead_letter_queue.append({
                            'message': message_data,
                            'error': str(e),
                            'attempts': self.max_retries + 1,
                            'timestamp': time.time()
                        })
    
    def get_stats(self) -> Dict[str, Any]:
        """Get service statistics"""
        with self.lock:
            avg_latency = (sum(self.success_latencies) / len(self.success_latencies)
                          if self.success_latencies else 0)
            
            total_msgs = self.queued_count
            success_count = self.processed_count
            
            return {
                'queued_count': self.queued_count,
                'processed_count': self.processed_count,
                'failed_count': self.failed_count,
                'dlq_size': len(self.dead_letter_queue),
                'success_rate': (success_count / total_msgs * 100) if total_msgs > 0 else 0,
                'avg_latency_ms': avg_latency,
                'min_latency_ms': min(self.success_latencies) if self.success_latencies else 0,
                'max_latency_ms': max(self.success_latencies) if self.success_latencies else 0,
                'channel_stats': self.router.get_stats()
            }


# Flask app setup
try:
    from flask import Flask, request, jsonify
    
    app = Flask(__name__)
    notification_service = NotificationService()
    
    @app.route('/notify', methods=['POST'])
    def notify():
        """POST /notify - asynchronously queue a notification"""
        try:
            request_data = request.get_json()
            result = notification_service.enqueue_notification(request_data)
            return jsonify(result), 200 if result['status'] in ['queued', 'duplicate'] else 400
        except Exception as e:
            return jsonify({'error': str(e)}), 400
    
    @app.route('/stats', methods=['GET'])
    def stats():
        """GET /stats - return statistics"""
        return jsonify(notification_service.get_stats()), 200
    
    if __name__ == '__main__':
        # Start consumer in background
        import threading
        consumer_thread = threading.Thread(
            target=notification_service.process_queue,
            args=('default-consumer',),
            daemon=True
        )
        consumer_thread.start()
        
        app.run(host='127.0.0.1', port=5001, debug=False, threaded=True)

except ImportError:
    print("Flask not installed. Create a simple test runner instead.")
