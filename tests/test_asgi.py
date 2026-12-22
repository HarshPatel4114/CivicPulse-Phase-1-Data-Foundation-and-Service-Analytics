"""Check the Streamlit ASGI entry point used by hosting platforms."""

import asyncio

from app import app


def test_asgi_entry_point():
    async def exercise():
        async with app.lifespan()(app):
            messages = []
            received_request = False

            async def receive_http():
                nonlocal received_request
                if not received_request:
                    received_request = True
                    return {"type": "http.request", "body": b"", "more_body": False}
                await asyncio.Event().wait()

            async def send(message):
                messages.append(message)

            scope = {
                "type": "http", "asgi": {"version": "3.0"}, "http_version": "1.1",
                "method": "GET", "scheme": "http", "path": "/", "raw_path": b"/",
                "query_string": b"", "headers": [(b"host", b"localhost")],
                "client": ("127.0.0.1", 1234), "server": ("localhost", 80), "root_path": "",
            }
            await asyncio.wait_for(app(scope, receive_http, send), 10)
            assert messages[0]["status"] == 200
            assert any(message.get("body") for message in messages)

            messages.clear()
            received_connect = False

            async def receive_websocket():
                nonlocal received_connect
                if not received_connect:
                    received_connect = True
                    return {"type": "websocket.connect"}
                return {"type": "websocket.disconnect", "code": 1000}

            scope = {
                "type": "websocket", "asgi": {"version": "3.0"}, "scheme": "ws",
                "path": "/_stcore/stream", "raw_path": b"/_stcore/stream", "query_string": b"",
                "headers": [(b"host", b"localhost"), (b"origin", b"http://localhost")],
                "client": ("127.0.0.1", 1234), "server": ("localhost", 80),
                "root_path": "", "subprotocols": ["streamlit"],
            }
            await asyncio.wait_for(app(scope, receive_websocket, send), 10)
            assert messages[0]["type"] == "websocket.accept"

    asyncio.run(exercise())
