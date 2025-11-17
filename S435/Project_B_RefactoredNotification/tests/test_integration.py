import asyncio
import time
import subprocess
import os
import json
import httpx

BASE_URL = os.environ.get('BASE_URL', 'http://127.0.0.1:8001')

async def post_notification(client, payload):
    t0 = time.time()
    r = await client.post(f"{BASE_URL}/send", json=payload)
    latency = (time.time()-t0)*1000
    return r.status_code, r.json() if r.status_code==200 else None, latency

async def run_load(n_messages=1000, concurrency=100):
    async with httpx.AsyncClient(timeout=60) as client:
        tasks = []
        results = []
        sem = asyncio.Semaphore(concurrency)

        async def _send(i):
            async with sem:
                payload = {"action":"send_notification","user_id":f"u{i}","channel":"email","payload":{"subject":"Hi {i}","text":"Test"},"notification_id":f"n_{i}"}
                return await post_notification(client, payload)

        for i in range(n_messages):
            tasks.append(asyncio.create_task(_send(i)))
        for t in asyncio.as_completed(tasks):
            results.append(await t)
        return results

async def main():
    # start server
    proc = subprocess.Popen(['uvicorn','app:app','--port','8001'])
    await asyncio.sleep(1)
    res = await run_load(n_messages=500, concurrency=200)
    enqueued = sum(1 for status, data, lat in res if status==200)
    avg_enqueue_latency = sum(lat for status, data, lat in res if status==200)/enqueued
    # save results
    output = {
        'enqueued': enqueued,
        'avg_enqueue_latency_ms': avg_enqueue_latency,
        'detailed': [{'status':s, 'payload': d, 'enqueue_latency_ms':lat} for s,d,lat in res]
    }
    with open('results/results_post.json','w') as f:
        json.dump(output, f, indent=2)
    print('Saved -> results/results_post.json')
    proc.terminate()

if __name__=='__main__':
    asyncio.run(main())
