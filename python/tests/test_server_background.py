"""Verify PLAT can serve on a background thread and stop it cleanly."""

from __future__ import annotations

import socket
import unittest

import httpx

from plat import Controller, POST, create_server


@Controller("probe")
class Probe:
    """Answer one typed request so the serving thread can be observed."""

    @POST()
    def ping(self) -> str:
        """Return the same answer every call."""
        return "pong"


def _free_port() -> int:
    """Ask the operating system for one unused loopback port."""
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as candidate:
        candidate.bind(("127.0.0.1", 0))
        return int(candidate.getsockname()[1])


class BackgroundServerTest(unittest.TestCase):
    """Serve one controller from a thread and shut it down again."""

    def test_a_controller_answers_from_the_background_and_stops(self) -> None:
        """A route answers over HTTP while the serving thread owns the socket."""
        port = _free_port()
        server = create_server(
            {
                "openapi": True,
                "swagger": False,
                "redoc": False,
                "rpc": False,
                "calls": None,
                "port": port,
                "host": "127.0.0.1",
            },
            Probe,
        )
        self.assertFalse(server.serving)
        server.serve_in_background()
        try:
            self.assertTrue(server.serving)
            answer = httpx.post(f"http://127.0.0.1:{port}/ping", timeout=2.0)
            self.assertEqual(answer.status_code, 200)
            self.assertEqual(answer.json(), "pong")
        finally:
            server.stop()
        self.assertFalse(server.serving)

    def test_starting_twice_is_refused_and_stop_is_idempotent(self) -> None:
        """One server owns one thread, and a second stop is harmless."""
        port = _free_port()
        server = create_server(
            {"openapi": False, "swagger": False, "redoc": False, "rpc": False, "calls": None,
             "port": port, "host": "127.0.0.1"},
            Probe,
        )
        server.serve_in_background()
        try:
            with self.assertRaises(RuntimeError):
                server.serve_in_background()
        finally:
            server.stop()
        server.stop()


if __name__ == "__main__":
    unittest.main()
