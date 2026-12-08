"""Declare the persistent socket a PLAT stream route gives its controller.

A stream route is a controller method that keeps its connection open and pushes typed
payloads while work happens, instead of answering one request. The controller never imports
a web framework: it receives a :class:`SessionSocket`, sends dictionaries and closes the
connection with a reason. The server owns the transport underneath.
"""

from __future__ import annotations

from typing import Any, Protocol, runtime_checkable


@runtime_checkable
class SessionSocket(Protocol):
    """Push typed payloads to one connected client and read what it sends back."""

    async def send(self, payload: dict[str, Any]) -> None:
        """Send one JSON payload to this client."""
        ...

    async def receive(self) -> dict[str, Any] | None:
        """Wait for the next payload from this client, or None when it is not an object."""
        ...

    async def close(self, code: int = 1000, reason: str = "") -> None:
        """Close the connection, telling the client why when there is a reason."""
        ...


class StreamRefused(RuntimeError):
    """Refuse a stream before it carries anything, with the sentence the client shows."""

    code = 1008

    def __init__(self, message: str, *, code: int = 1008) -> None:
        """Carry the refusal sentence and the close code the client receives."""
        self.code = code
        super().__init__(message)


def refusal_payload(message: str) -> dict[str, Any]:
    """Return the payload that tells a client its stream was refused and why."""
    return {"kind": "refused", "message": message}


if __name__ == "__main__":
    print("A stream controller receives a SessionSocket and sends dictionaries:")
    print(refusal_payload("that session is not yours to watch"))
