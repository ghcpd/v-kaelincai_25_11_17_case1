import pytest
import asyncio
from message_router import MessageRouter
from deduplicator import Deduplicator

@pytest.mark.asyncio
async def test_routing_and_malformed_payload():
    router = MessageRouter()
    # test email valid
    msg = {'channel':'email','payload':{'subject':'hi','text':'yo'}}
    res = await router.route(msg)
    assert res == True

    # test malformed email
    msg2 = {'channel':'email','payload':{'text':'no subject'}}
    with pytest.raises(Exception):
        await router.route(msg2)

@pytest.mark.asyncio
async def test_duplicate_handling():
    d = Deduplicator()
    assert not d.is_duplicate('x')
    assert d.is_duplicate('x')
