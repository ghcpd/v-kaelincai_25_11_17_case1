import time

# simulates synchronous websocket push

def send_ws(user_id: str, payload: dict):
    if not isinstance(payload, dict):
        raise ValueError('Invalid websocket payload')
    # simulate minimal latency
    time.sleep(0.05)
    return True
