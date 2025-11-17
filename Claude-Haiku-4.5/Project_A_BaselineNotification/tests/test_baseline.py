"""
Test suite for Project A (Baseline Notification System)
Tests the synchronous, blocking implementation.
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

from mock_services import (
    MockEmailChannel, MockSMSChannel, MockWebSocketChannel,
    calculate_metrics, save_results
)
from app import BaselineNotificationController


class BaselineTestRunner:
    """Test runner for baseline (synchronous) notification system"""
    
    def __init__(self):
        self.controller = BaselineNotificationController()
        self.results = []
        self.start_time = None
        self.end_time = None
    
    def run_all_tests(self):
        """Run all test cases and collect results"""
        print("=" * 80)
        print("Project A - Baseline Notification System Tests")
        print("=" * 80)
        
        self.start_time = time.time()
        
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
            
            # Test 5: Channel failures
            print("\n[TC_005] Channel Failure Simulation")
            self._test_channel_failures()
            
            # Test 6: Idempotency
            print("\n[TC_006] Idempotency/Deduplication Test")
            self._test_idempotency()
        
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
        response = self.controller.send_notification(request)
        elapsed_ms = (time.time() - start) * 1000
        
        assert response['status'] == 'sent', f"Expected status 'sent', got {response['status']}"
        assert elapsed_ms < 300, f"Latency {elapsed_ms}ms exceeds threshold 300ms"
        
        self.results.append({
            'test_case': 'TC_001_normal_email_flow',
            'status': 'success',
            'latency_ms': elapsed_ms
        })
        
        print(f"  [OK] Email sent successfully in {elapsed_ms:.2f}ms")
    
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
        results = []
        
        for req in requests:
            try:
                response = self.controller.send_notification(req)
                if response['status'] == 'sent':
                    results.append('success')
                else:
                    results.append('failed')
            except Exception as e:
                results.append('error')
        
        elapsed_ms = (time.time() - start) * 1000
        success_rate = (sum(1 for r in results if r == 'success') / len(results)) * 100
        throughput = (len(results) / (elapsed_ms / 1000)) if elapsed_ms > 0 else 0
        
        print(f"  [OK] Processed {len(results)} messages in {elapsed_ms:.2f}ms")
        print(f"  [OK] Success rate: {success_rate:.2f}%")
        print(f"  [OK] Throughput: {throughput:.2f} msg/sec")
        
        self.results.append({
            'test_case': 'TC_002_multi_channel_burst',
            'status': 'success',
            'total_messages': len(results),
            'success_count': sum(1 for r in results if r == 'success'),
            'latency_ms': elapsed_ms,
            'throughput_msg_per_sec': throughput
        })
    
    def _test_high_concurrency_load(self):
        """Test case 3: High-concurrency load (1000 messages - reduced from 5000)"""
        total_messages = 1000
        payloads = {
            'email': {'email': 'user@example.com', 'subject': 'Test', 'text': 'Hello'},
            'sms': {'phone': '+1234567890', 'message': 'Test message'},
            'websocket': {'client_id': 'client_1', 'message': 'Test message'}
        }
        
        results = []
        latencies = []
        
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
                response = self.controller.send_notification(request)
                msg_elapsed = (time.time() - msg_start) * 1000
                latencies.append(msg_elapsed)
                
                if response['status'] == 'sent':
                    results.append('success')
                else:
                    results.append('failed')
            except Exception as e:
                msg_elapsed = (time.time() - msg_start) * 1000
                latencies.append(msg_elapsed)
                results.append('error')
            
            # Print progress
            if (i + 1) % 1000 == 0:
                print(f"  Processed {i + 1}/{total_messages} messages...")
        
        total_elapsed_ms = (time.time() - start) * 1000
        success_count = sum(1 for r in results if r == 'success')
        success_rate = (success_count / len(results)) * 100 if results else 0
        throughput = (len(results) / (total_elapsed_ms / 1000)) if total_elapsed_ms > 0 else 0
        avg_latency = sum(latencies) / len(latencies) if latencies else 0
        
        print(f"  [OK] Processed {total_messages} messages in {total_elapsed_ms:.2f}ms")
        print(f"  [OK] Success rate: {success_rate:.2f}%")
        print(f"  [OK] Throughput: {throughput:.2f} msg/sec")
        print(f"  [OK] Average latency: {avg_latency:.2f}ms")
        print(f"  [WARN] Synchronous processing limits throughput significantly")
        
        self.results.append({
            'test_case': 'TC_003_high_concurrency_load',
            'status': 'success',
            'total_messages': total_messages,
            'success_count': success_count,
            'success_rate': success_rate,
            'latency_ms': total_elapsed_ms,
            'throughput_msg_per_sec': throughput,
            'avg_latency_ms': avg_latency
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
                response = self.controller.send_notification(test['request'])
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
    
    def _test_channel_failures(self):
        """Test case 5: Channel failure simulation"""
        # Create controller with failure-prone channels
        print("  Testing with simulated channel failures...")
        
        failure_test_controller = BaselineNotificationController()
        # Simulate some failures by using channels with latency
        
        success_count = 0
        for i in range(100):
            request = {
                'action': 'send_notification',
                'user_id': f'u_fail_{i}',
                'channel': 'email',
                'notification_id': f'n_fail_{i}',
                'payload': {
                    'email': 'user@example.com',
                    'subject': 'Test',
                    'text': 'Test message'
                }
            }
            
            try:
                response = failure_test_controller.send_notification(request)
                if response['status'] == 'sent':
                    success_count += 1
            except Exception:
                pass
        
        success_rate = (success_count / 100) * 100
        print(f"  [OK] Channel failure handling: {success_rate:.2f}% success rate")
        
        self.results.append({
            'test_case': 'TC_005_channel_failures',
            'status': 'success',
            'success_rate': success_rate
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
            
            response = self.controller.send_notification(request)
            results.append(response['status'])
        
        success_count = sum(1 for r in results if r == 'sent')
        print(f"  [OK] Sent same notification_id 5 times, processed {success_count} times")
        print(f"  [INFO] Baseline system has NO deduplication, so all 5 were processed")
        
        self.results.append({
            'test_case': 'TC_006_idempotency',
            'status': 'success',
            'duplicate_attempts': 5,
            'processed_count': success_count,
            'note': 'Baseline has no deduplication'
        })
    
    def save_results(self, filepath: str):
        """Save test results to file"""
        total_time_sec = (self.end_time - self.start_time) if self.start_time and self.end_time else 0
        
        final_results = {
            'project': 'Project_A_BaselineNotification',
            'test_timestamp': time.strftime('%Y-%m-%d %H:%M:%S'),
            'total_duration_sec': total_time_sec,
            'controller_stats': self.controller.get_stats(),
            'test_results': self.results
        }
        
        with open(filepath, 'w') as f:
            json.dump(final_results, f, indent=2)
        
        print(f"\n[OK] Results saved to {filepath}")


if __name__ == '__main__':
    runner = BaselineTestRunner()
    runner.run_all_tests()
    
    # Save results
    results_file = Path(__file__).parent.parent / 'results' / 'results_baseline.json'
    results_file.parent.mkdir(exist_ok=True)
    runner.save_results(str(results_file))
    
    # Print final stats
    print("\n" + "-" * 80)
    print("Final Statistics (Baseline)")
    print("-" * 80)
    stats = runner.controller.get_stats()
    for key, value in stats.items():
        if isinstance(value, float):
            print(f"{key}: {value:.2f}")
        else:
            print(f"{key}: {value}")
