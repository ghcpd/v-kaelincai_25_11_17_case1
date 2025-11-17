import json
import asyncio
import httpx

BASE_A = 'http://127.0.0.1:8000'
BASE_B = 'http://127.0.0.1:8001'

async def send_to(base, payload):
    async with httpx.AsyncClient(timeout=30) as client:
        r = await client.post(f"{base}/send", json=payload)
        return r.status_code, r.text

async def run():
    with open('../test_data.json') as f:
        tests = json.load(f)
    for tc in tests:
        inp = tc['input']
        if isinstance(inp, list):
            tasks = [send_to(BASE_A, p) for p in inp]
            resA = await asyncio.gather(*tasks)
            tasks = [send_to(BASE_B, p) for p in inp]
            resB = await asyncio.gather(*tasks)
            print(tc['id'], 'baseline', resA, 'refactored', resB)
        else:
            resA = await send_to(BASE_A, inp)
            resB = await send_to(BASE_B, inp)
            print(tc['id'], 'baseline', resA, 'refactored', resB)

if __name__ == '__main__':
    asyncio.run(run())
