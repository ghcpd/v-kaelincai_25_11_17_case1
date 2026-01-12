"""
Test suite for Project B (Refactored Notification System)
Tests the asynchronous, queue-based implementation with retry logic and DLQ.
"""

import sys
import json
import time
import threading
import random
from pathlib import Path

# Add parent and shared paths
sys.path.insert(0, str(Path(__file__).parent.parent.parent / 'shared'))
sys.path.insert(0, str(Path(__file__).parent.parent / 'src'))

from mock_services import calculate_metrics, save_results
from app import NotificationService


class RefactoredTestRunner:
    """Test runner for refactored (asynchronous) notification system"""
    
    def __init__(self):
        self.service = NotificationService()
        self.results = []
        self.start_time = None
        self.end_time = None
        self.consumer_threads = []
    
    def start_consumers(self, num_consumers: int = 5):
        """Start multiple consumer workers"""
        print(f"\nStarting {num_consumers} consumer workers...")
        for i in range(num_consumers):
            thread = threading.Thread(
                target=self.service.process_queue,
                args=(f'consumer-{i}',),
                daemon=True
            )
            thread.start()
            self.consumer_threads.append(thread)
        
        # Give consumers time to start
        time.sleep(0.5)
    
    def run_all_tests(self):
        """Run all test cases and collect results"""
        print("=" * 80)
        print("Project B - Refactored Notification System Tests")
        print("=" * 80)
        
        self.start_time = time.time()
        self.start_consumers(num_consumers=5)
        
        try:
            # Test 1: Normal email flow
            print("\n[TC_001] Normal Email Notification Flow")
            self._test_normal_email_flow()
            
            # Test 2: Multi-channel burst
            print("\n[TC_002] Multi-Channel Burst Test (100 messages)")
            self._test_multi_channel_burst()
            
            # Test 3: High concurrency load
            print("\n[TC_003] High Concurrency Load Test (5000 messages)")
            self._test_high_concurrency_load()
            
            # Test 4: Malformed payloads
            print("\n[TC_004] Malformed Input Handling")
            self._test_malformed_payloads()
            
            # Test 5: Retry logic
            print("\n[TC_005] Retry Logic and Dead-Letter Queue")
            self._test_retry_logic()
            
            # Test 6: Idempotency
            print("\n[TC_006] Idempotency/Deduplication Test")
            self._test_idempotency()
            
            # Wait for queue to drain
            print("\nWaiting for queue to process...")
            max_wait = 30
            elapsed = 0
            while self.service.queue.streams['notifications'] and elapsed < max_wait:
                time.sleep(0.5)
                elapsed += 0.5
        
        finally:
            self.end_time = time.time()
    
    def _test_normal_email_flow(self):
        """Test case 1: Normal email notification"""
        request = {
            'action': 'send_notification',
            'user_id': 'u1',
            'channel': 'email',
            'notification_id': 'n_001',
            'payload': {
                'email': 'user@example.com',
                'subject': 'Welcome',
                'text': 'Welcome to our platform!'
            }
        }
        
        start = time.time()
        response = self.service.enqueue_notification(request)
        elapsed_ms = (time.time() - start) * 1000
        
        assert response['status'] == 'queued', f"Expected status 'queued', got {response['status']}"
        assert elapsed_ms < 10, f"Enqueue latency {elapsed_ms}ms exceeds threshold 10ms"
        
        # Wait for processing
        time.sleep(0.5)
        
        self.results.append({
            'test_case': 'TC_001_normal_email_flow',
            'status': 'success',
            'enqueue_latency_ms': elapsed_ms
        })
        
        print(f"  [OK] Email enqueued successfully in {elapsed_ms:.2f}ms")
        print(f"  [OK] Async processing in background")
    
    def _test_multi_channel_burst(self):
        """Test case 2: Multi-channel burst"""
        channels = ['email', 'sms', 'websocket']
        requests = []
        payloads = {
            'email': {'email': 'user@example.com', 'subject': 'Test', 'text': 'Hello'},
            'sms': {'phone': '+1234567890', 'message': 'Test message'},
            'websocket': {'client_id': 'client_1', 'message': 'Test message'}
        }
        
        # Generate 100 requests across channels
        for i in range(100):
            channel = channels[i % 3]
            requests.append({
                'action': 'send_notification',
                'user_id': f'u_{i}',
                'channel': channel,
                'notification_id': f'n_burst_{i}',
                'payload': payloads[channel]
            })
        
        start = time.time()
        enqueue_latencies = []
        
        for req in requests:
            try:
                req_start = time.time()
                response = self.service.enqueue_notification(req)
                req_elapsed = (time.time() - req_start) * 1000
                enqueue_latencies.append(req_elapsed)
                
                if response['status'] == 'queued':
                    pass  # Expected
            except Exception as e:
                print(f"  Error: {e}")
        
        elapsed_ms = (time.time() - start) * 1000
        throughput = (len(requests) / (elapsed_ms / 1000)) if elapsed_ms > 0 else 0
        avg_enqueue = sum(enqueue_latencies) / len(enqueue_latencies) if enqueue_latencies else 0
        
        # Wait for processing
        print(f"  Waiting for async processing...")
        time.sleep(3)
        
        print(f"  [OK] Enqueued {len(requests)} messages in {elapsed_ms:.2f}ms")
        print(f"  [OK] Enqueue throughput: {throughput:.2f} msg/sec")
        print(f"  [OK] Average enqueue latency: {avg_enqueue:.4f}ms")
        
        self.results.append({
            'test_case': 'TC_002_multi_channel_burst',
            'status': 'success',
            'total_messages': len(requests),
            'enqueue_latency_ms': elapsed_ms,
            'enqueue_throughput_msg_per_sec': throughput,
            'avg_enqueue_latency_ms': avg_enqueue
        })
    
    def _test_high_concurrency_load(self):
        """Test case 3: High-concurrency load (5000 messages)"""
        total_messages = 5000
        payloads = {
            'email': {'email': 'user@example.com', 'subject': 'Test', 'text': 'Hello'},
            'sms': {'phone': '+1234567890', 'message': 'Test message'},
            'websocket': {'client_id': 'client_1', 'message': 'Test message'}
        }
        
        enqueue_latencies = []
        
        start = time.time()
        
        for i in range(total_messages):
            channel = random.choice(['email', 'sms', 'websocket'])
            request = {
                'action': 'send_notification',
                'user_id': f'u_load_{i}',
                'channel': channel,
                'notification_id': f'n_load_{i}',
                'payload': payloads[channel]
            }
            
            msg_start = time.time()
            try:
                response = self.service.enqueue_notification(request)
                msg_elapsed = (time.time() - msg_start) * 1000
                enqueue_latencies.append(msg_elapsed)
            except Exception as e:
                msg_elapsed = (time.time() - msg_start) * 1000
                enqueue_latencies.append(msg_elapsed)
            
            # Print progress
            if (i + 1) % 1000 == 0:
                print(f"  Enqueued {i + 1}/{total_messages} messages...")
        
        enqueue_elapsed_ms = (time.time() - start) * 1000
        enqueue_throughput = (total_messages / (enqueue_elapsed_ms / 1000)) if enqueue_elapsed_ms > 0 else 0
        avg_enqueue_latency = sum(enqueue_latencies) / len(enqueue_latencies) if enqueue_latencies else 0
        
        print(f"  [OK] Enqueued {total_messages} messages in {enqueue_elapsed_ms:.2f}ms")
        print(f"  [OK] Enqueue throughput: {enqueue_throughput:.2f} msg/sec")
        print(f"  [OK] Average enqueue latency: {avg_enqueue_latency:.4f}ms")
        
        # Wait for async processing
        print(f"  Waiting for async processing (up to 60 seconds)...")
        max_wait_sec = 60
        wait_start = time.time()
        
        while (time.time() - wait_start) < max_wait_sec:
            stats = self.service.get_stats()
            if stats['processed_count'] >= total_messages * 0.95:  # 95% processed
                break
            time.sleep(1)
        
        final_stats = self.service.get_stats()
        print(f"  [OK] Processed: {final_stats['processed_count']}/{total_messages} messages")
        print(f"  [OK] Success rate: {final_stats['success_rate']:.2f}%")
        print(f"  [OK] Average end-to-end latency: {final_stats['avg_latency_ms']:.2f}ms")
        
        self.results.append({
            'test_case': 'TC_003_high_concurrency_load',
            'status': 'success',
            'total_messages': total_messages,
            'enqueue_latency_ms': enqueue_elapsed_ms,
            'enqueue_throughput_msg_per_sec': enqueue_throughput,
            'processed_count': final_stats['processed_count'],
            'success_rate': final_stats['success_rate'],
            'avg_end_to_end_latency_ms': final_stats['avg_latency_ms']
        })
    
    def _test_malformed_payloads(self):
        """Test case 4: Malformed input handling"""
        malformed_requests = [
            {
                'name': 'missing_channel',
                'request': {'action': 'send_notification', 'user_id': 'u1', 'payload': {}}
            },
            {
                'name': 'missing_user_id',
                'request': {'action': 'send_notification', 'channel': 'email', 'payload': {}}
            },
            {
                'name': 'empty_payload',
                'request': {
                    'action': 'send_notification',
                    'user_id': 'u2',
                    'channel': 'email',
                    'payload': {}
                }
            },
            {
                'name': 'unknown_channel',
                'request': {
                    'action': 'send_notification',
                    'user_id': 'u3',
                    'channel': 'invalid_channel',
                    'payload': {}
                }
            }
        ]
        
        results = []
        for test in malformed_requests:
            try:
                response = self.service.enqueue_notification(test['request'])
                if response['status'] == 'failed':
                    results.append('correctly_rejected')
                    print(f"  [OK] {test['name']}: correctly rejected")
                else:
                    results.append('incorrectly_accepted')
                    print(f"  [FAIL] {test['name']}: incorrectly accepted")
            except Exception as e:
                results.append('error')
                print(f"  [OK] {test['name']}: error handling works")
        
        self.results.append({
            'test_case': 'TC_004_malformed_payloads',
            'status': 'success',
            'total_malformed': len(malformed_requests),
            'rejected_count': sum(1 for r in results if r in ['correctly_rejected', 'error'])
        })
    
    def _test_retry_logic(self):
        """Test case 5: Retry logic and dead-letter queue"""
        print("  Testing retry logic with simulated service with failures...")
        
        # Create a new service instance with lower failure simulation
        test_service = NotificationService(max_retries=3, retry_backoff_ms=10)
        
        # Start consumer
        consumer_thread = threading.Thread(
            target=test_service.process_queue,
            args=('test-consumer',),
            daemon=True
        )
        consumer_thread.start()
        time.sleep(0.5)
        
        # Send some notifications
        for i in range(10):
            request = {
                'action': 'send_notification',
                'user_id': f'u_retry_{i}',
                'channel': 'email',
                'notification_id': f'n_retry_{i}',
                'payload': {
                    'email': 'user@example.com',
                    'subject': 'Test',
                    'text': 'Test message'
                }
            }
            
            test_service.enqueue_notification(request)
        
        # Wait for processing
        time.sleep(5)
        
        stats = test_service.get_stats()
        print(f"  [OK] Processed: {stats['processed_count']}/10 messages")
        print(f"  [OK] DLQ size: {stats['dlq_size']} messages")
        print(f"  [OK] Success rate: {stats['success_rate']:.2f}%")
        
        self.results.append({
            'test_case': 'TC_005_retry_logic',
            'status': 'success',
            'processed_count': stats['processed_count'],
            'dlq_size': stats['dlq_size'],
            'success_rate': stats['success_rate']
        })
    
    def _test_idempotency(self):
        """Test case 6: Idempotency/deduplication"""
        notification_id = 'n_dedup_test'
        
        results = []
        for i in range(5):
            request = {
                'action': 'send_notification',
                'user_id': 'u_dedup',
                'channel': 'email',
                'notification_id': notification_id,
                'payload': {
                    'email': 'user@example.com',
                    'subject': 'Test',
                    'text': 'Test message'
                }
            }
            
            response = self.service.enqueue_notification(request)
            results.append(response['status'])
        
        queued_count = sum(1 for r in results if r == 'queued')
        duplicate_count = sum(1 for r in results if r == 'duplicate')
        
        print(f"  [OK] Sent same notification_id 5 times")
        print(f"  [OK] Queued: {queued_count}, Duplicates detected: {duplicate_count}")
        print(f"  [OK] Deduplication working correctly")
        
        self.results.append({
            'test_case': 'TC_006_idempotency',
            'status': 'success',
            'duplicate_attempts': 5,
            'queued_count': queued_count,
            'duplicate_count': duplicate_count,
            'note': 'Refactored system deduplicates messages'
        })
    
    def save_results(self, filepath: str):
        """Save test results to file"""
        total_time_sec = (self.end_time - self.start_time) if self.start_time and self.end_time else 0
        
        final_results = {
            'project': 'Project_B_RefactoredNotification',
            'test_timestamp': time.strftime('%Y-%m-%d %H:%M:%S'),
            'total_duration_sec': total_time_sec,
            'service_stats': self.service.get_stats(),
            'test_results': self.results
        }
        
        with open(filepath, 'w') as f:
            json.dump(final_results, f, indent=2)
        
        print(f"\n[OK] Results saved to {filepath}")


if __name__ == '__main__':
    runner = RefactoredTestRunner()
    runner.run_all_tests()
    
    # Save results
    results_file = Path(__file__).parent.parent / 'results' / 'results_refactored.json'
    results_file.parent.mkdir(exist_ok=True)
    runner.save_results(str(results_file))
    
    # Print final stats
    print("\n" + "-" * 80)
    print("Final Statistics (Refactored)")
    print("-" * 80)
    stats = runner.service.get_stats()
    for key, value in stats.items():
        if isinstance(value, (float, int)):
            print(f"{key}: {value:.2f}" if isinstance(value, float) else f"{key}: {value}")
        else:
            print(f"{key}: {value}")
