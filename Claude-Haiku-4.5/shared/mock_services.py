"""
Mock services and utilities for testing.
Provides configurable Email, SMS, WebSocket channels with simulated failures.
"""

import json
import random
import time
from typing import Dict, Any, List, Optional
from enum import Enum


class ChannelFailureMode(Enum):
    SUCCESS = "success"
    TIMEOUT = "timeout"
    RATE_LIMITED = "rate_limited"
    INVALID_PARAMS = "invalid_params"
    TRANSIENT_ERROR = "transient_error"


class ConfigurableChannel:
    """Base channel with configurable failure modes and latency"""
    
    def __init__(self, name: str, base_latency_ms: float = 100, failure_rate: float = 0.0):
        self.name = name
        self.base_latency_ms = base_latency_ms
        self.failure_rate = failure_rate
        self.sent_count = 0
        self.failed_count = 0
        self.logs = []
    
    def _simulate_failure(self) -> Optional[ChannelFailureMode]:
        """Randomly determine if this call should fail"""
        if random.random() < self.failure_rate:
            failure_modes = [
                ChannelFailureMode.TIMEOUT,
                ChannelFailureMode.RATE_LIMITED,
                ChannelFailureMode.TRANSIENT_ERROR
            ]
            return random.choice(failure_modes)
        return None
    
    def _simulate_latency(self):
        """Add realistic latency with jitter"""
        jitter = random.uniform(0.8, 1.2)  # 20% jitter
        time.sleep((self.base_latency_ms * jitter) / 1000.0)
    
    def log_event(self, event_data: Dict[str, Any]):
        """Log channel event"""
        event_data['timestamp'] = time.time()
        self.logs.append(event_data)
    
    def send(self, *args, **kwargs) -> bool:
        """Override in subclass"""
        raise NotImplementedError


class MockEmailChannel(ConfigurableChannel):
    """Mock SMTP email channel with failure modes"""
    
    def __init__(self, base_latency_ms: float = 100, failure_rate: float = 0.0):
        super().__init__("email", base_latency_ms, failure_rate)
        self.delivered_emails = {}
    
    def send(self, email: str, subject: str, text: str) -> bool:
        """Send email with simulated SMTP latency and failures"""
        try:
            failure_mode = self._simulate_failure()
            
            if failure_mode == ChannelFailureMode.TIMEOUT:
                self.failed_count += 1
                self.log_event({'action': 'send', 'email': email, 'status': 'timeout'})
                raise TimeoutError("SMTP connection timeout")
            
            elif failure_mode == ChannelFailureMode.RATE_LIMITED:
                self.failed_count += 1
                self.log_event({'action': 'send', 'email': email, 'status': 'rate_limited'})
                raise RuntimeError("Rate limited by SMTP provider")
            
            elif failure_mode == ChannelFailureMode.TRANSIENT_ERROR:
                self.failed_count += 1
                self.log_event({'action': 'send', 'email': email, 'status': 'transient_error'})
                raise RuntimeError("Transient SMTP error")
            
            self._simulate_latency()
            
            self.sent_count += 1
            self.delivered_emails[email] = {
                'subject': subject,
                'text': text,
                'timestamp': time.time()
            }
            self.log_event({'action': 'send', 'email': email, 'status': 'success'})
            return True
        
        except Exception as e:
            self.log_event({'action': 'send', 'email': email, 'status': 'error', 'error': str(e)})
            raise


class MockSMSChannel(ConfigurableChannel):
    """Mock SMS channel with failure modes"""
    
    def __init__(self, base_latency_ms: float = 150, failure_rate: float = 0.0):
        super().__init__("sms", base_latency_ms, failure_rate)
        self.delivered_sms = {}
    
    def send(self, phone: str, message: str) -> bool:
        """Send SMS with simulated provider latency and failures"""
        try:
            failure_mode = self._simulate_failure()
            
            if failure_mode == ChannelFailureMode.TIMEOUT:
                self.failed_count += 1
                self.log_event({'action': 'send', 'phone': phone, 'status': 'timeout'})
                raise TimeoutError("SMS provider timeout")
            
            elif failure_mode == ChannelFailureMode.RATE_LIMITED:
                self.failed_count += 1
                self.log_event({'action': 'send', 'phone': phone, 'status': 'rate_limited'})
                raise RuntimeError("Rate limited by SMS provider")
            
            elif failure_mode == ChannelFailureMode.TRANSIENT_ERROR:
                self.failed_count += 1
                self.log_event({'action': 'send', 'phone': phone, 'status': 'transient_error'})
                raise RuntimeError("Transient SMS error")
            
            self._simulate_latency()
            
            self.sent_count += 1
            self.delivered_sms[phone] = {
                'message': message,
                'timestamp': time.time()
            }
            self.log_event({'action': 'send', 'phone': phone, 'status': 'success'})
            return True
        
        except Exception as e:
            self.log_event({'action': 'send', 'phone': phone, 'status': 'error', 'error': str(e)})
            raise


class MockWebSocketChannel(ConfigurableChannel):
    """Mock WebSocket channel with failure modes"""
    
    def __init__(self, base_latency_ms: float = 50, failure_rate: float = 0.0):
        super().__init__("websocket", base_latency_ms, failure_rate)
        self.connected_clients = set()
        self.delivered_messages = {}
    
    def send(self, client_id: str, message: str) -> bool:
        """Send WebSocket message with simulated failures"""
        try:
            failure_mode = self._simulate_failure()
            
            if failure_mode == ChannelFailureMode.TIMEOUT:
                self.failed_count += 1
                self.log_event({'action': 'send', 'client_id': client_id, 'status': 'timeout'})
                raise TimeoutError("WebSocket connection timeout")
            
            elif failure_mode == ChannelFailureMode.RATE_LIMITED:
                self.failed_count += 1
                self.log_event({'action': 'send', 'client_id': client_id, 'status': 'rate_limited'})
                raise RuntimeError("WebSocket rate limited")
            
            elif failure_mode == ChannelFailureMode.TRANSIENT_ERROR:
                self.failed_count += 1
                self.log_event({'action': 'send', 'client_id': client_id, 'status': 'transient_error'})
                raise RuntimeError("WebSocket connection error")
            
            self._simulate_latency()
            
            self.sent_count += 1
            if client_id not in self.delivered_messages:
                self.delivered_messages[client_id] = []
            self.delivered_messages[client_id].append({
                'message': message,
                'timestamp': time.time()
            })
            self.log_event({'action': 'send', 'client_id': client_id, 'status': 'success'})
            return True
        
        except Exception as e:
            self.log_event({'action': 'send', 'client_id': client_id, 'status': 'error', 'error': str(e)})
            raise


class MockRedisStream:
    """Mock Redis Stream implementation for queue"""
    
    def __init__(self):
        self.streams = {}
        self.consumer_groups = {}
        self.pending_messages = {}
        self.dead_letter_queue = []
    
    def add(self, stream_name: str, fields: Dict[str, Any]) -> str:
        """Add message to stream"""
        if stream_name not in self.streams:
            self.streams[stream_name] = []
        
        msg_id = f"{int(time.time() * 1000)}-0"
        message = {'id': msg_id, 'data': fields}
        self.streams[stream_name].append(message)
        return msg_id
    
    def read(self, stream_name: str, count: int = 1, block_ms: int = 0) -> List[Dict[str, Any]]:
        """Read messages from stream"""
        if stream_name not in self.streams:
            return []
        
        if block_ms > 0:
            time.sleep(block_ms / 1000.0)
        
        return self.streams[stream_name][-count:] if self.streams[stream_name] else []
    
    def create_consumer_group(self, stream_name: str, group_name: str):
        """Create consumer group"""
        if stream_name not in self.consumer_groups:
            self.consumer_groups[stream_name] = {}
        self.consumer_groups[stream_name][group_name] = True
    
    def add_to_dlq(self, message: Dict[str, Any]):
        """Add message to dead-letter queue"""
        message['dlq_timestamp'] = time.time()
        self.dead_letter_queue.append(message)


def load_test_data(filepath: str) -> List[Dict[str, Any]]:
    """Load test data from JSON file"""
    with open(filepath, 'r') as f:
        return json.load(f)


def save_results(filepath: str, results: Dict[str, Any]):
    """Save test results to JSON file"""
    with open(filepath, 'w') as f:
        json.dump(results, f, indent=2, default=str)


def calculate_metrics(results: List[Dict[str, Any]]) -> Dict[str, Any]:
    """Calculate performance metrics from results"""
    if not results:
        return {}
    
    latencies = [r.get('latency_ms', 0) for r in results if r.get('status') == 'success']
    
    return {
        'total_count': len(results),
        'success_count': sum(1 for r in results if r.get('status') == 'success'),
        'failure_count': sum(1 for r in results if r.get('status') == 'failed'),
        'success_rate': (sum(1 for r in results if r.get('status') == 'success') / len(results) * 100) if results else 0,
        'avg_latency_ms': sum(latencies) / len(latencies) if latencies else 0,
        'min_latency_ms': min(latencies) if latencies else 0,
        'max_latency_ms': max(latencies) if latencies else 0,
        'p99_latency_ms': sorted(latencies)[int(len(latencies) * 0.99)] if latencies else 0,
    }
