import asyncio
import requests
import time

BASE_URL = 'http://127.0.0.1:8000'


def post(payload):
    t0 = time.time()
    r = requests.post(f"{BASE_URL}/send", json=payload)
    t1 = time.time()
    return r.status_code, r.json() if r.status_code==200 else None, (t1-t0)*1000


def main(n=200, concurrency=50):
    import concurrent.futures
    res = []
    with concurrent.futures.ThreadPoolExecutor(max_workers=concurrency) as ex:
        futures = []
        for i in range(n):
            payload = {"action":"send_notification","user_id":"u%d"%i, "channel":"email","payload":{"subject":"Hello","text":"Hi"}}
            futures.append(ex.submit(post, payload))
        for f in futures:
            res.append(f.result())
    # collect metrics
    enq = sum(1 for s,d,l in res if s==200)
    avg = sum(l for s,d,l in res if s==200)/enq if enq else None
    out = {
        'enqueued': enq,
        'avg_enqueue_latency_ms': avg,
        'detailed': [{'status':s, 'response': d, 'enqueue_latency_ms':l} for s,d,l in res]
    }
    import json, os
    os.makedirs('results', exist_ok=True)
    with open('results/results_pre.json','w') as f:
        json.dump(out, f, indent=2)
    print('Saved results/results_pre.json')

if __name__=='__main__':
    main(200, 100)
