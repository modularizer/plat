from __future__ import annotations

import importlib.util
import unittest

from plat import Controller, STREAM, StreamRefused
from pydantic import BaseModel


def ensure_server_runtime() -> None:
    required = ("fastapi", "starlette", "pydantic", "httpx")
    missing = [name for name in required if importlib.util.find_spec(name) is None]
    if missing:
        raise unittest.SkipTest(f"missing server runtime: {', '.join(missing)}")


class WatchInput(BaseModel):
    """The socket's declared request, read from the connection's query parameters."""

    session: str
    cursor: int = 0


@Controller()
class StreamController:
    """Answer one socket subscription and push what an action source reports."""

    @STREAM()
    async def watchActions(self, socket, request: WatchInput) -> None:
        """Push two actions, then a pointer frame, then close."""
        await socket.send({"kind": "hello", "session": request.session, "cursor": request.cursor})
        await socket.send({"kind": "action", "sequence": 1})
        await socket.send({"kind": "action", "sequence": 2})
        await socket.close(code=1000)


@Controller()
class RefusingController:
    """Refuse a subscription before it carries anything."""

    @STREAM()
    async def watchRefused(self, socket) -> None:
        """Refuse every subscription with the sentence the client shows."""
        raise StreamRefused("that session is not yours to watch")


class StreamRouteTest(unittest.TestCase):
    def setUp(self) -> None:
        ensure_server_runtime()
        from starlette.testclient import TestClient

        from plat import create_server

        self.client_class = TestClient
        self.server = create_server(None, StreamController, RefusingController)
        self.client = TestClient(self.server.get_app())

    def test_a_stream_route_pushes_typed_payloads_to_a_subscriber(self) -> None:
        with self.client.websocket_connect("/watchActions?session=demo&cursor=4") as socket:
            first = socket.receive_json()
            second = socket.receive_json()
            third = socket.receive_json()

        self.assertEqual(first, {"kind": "hello", "session": "demo", "cursor": 4})
        self.assertEqual(second, {"kind": "action", "sequence": 1})
        self.assertEqual(third, {"kind": "action", "sequence": 2})

    def test_the_query_parameters_are_validated_into_the_declared_model(self) -> None:
        with self.client.websocket_connect("/watchActions?session=demo") as socket:
            self.assertEqual(socket.receive_json()["cursor"], 0)

    def test_a_refusal_is_sent_before_the_stream_closes(self) -> None:
        with self.client.websocket_connect("/watchRefused") as socket:
            refusal = socket.receive_json()

        self.assertEqual(refusal["kind"], "refused")
        self.assertEqual(refusal["message"], "that session is not yours to watch")

    def test_a_stream_route_is_not_exposed_as_a_tool_or_an_http_route(self) -> None:
        tools = self.server.tools_payload() if hasattr(self.server, "tools_payload") else None
        names = {route["methodName"] for route in self.server.routes}
        streams = {route["methodName"] for route in self.server.stream_routes}

        self.assertNotIn("watchActions", names)
        self.assertIn("watchActions", streams)
        if tools is not None:
            self.assertNotIn("watchActions", {tool["name"] for tool in tools})

    def test_a_duplicate_stream_name_is_refused(self) -> None:
        from plat import create_server

        with self.assertRaises(ValueError):
            create_server(None, StreamController, StreamController)


if __name__ == "__main__":
    unittest.main()
