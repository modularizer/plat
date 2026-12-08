from __future__ import annotations

from collections.abc import Callable, Mapping
from typing import Any, Protocol, TypeVar, cast, overload

from .metadata import ensure_controller_meta
from .server_types import ControllerMeta, HttpMethod, RouteMeta

F = TypeVar("F", bound=Callable[..., Any])
C = TypeVar("C", bound=type[Any])
ROUTE_METADATA_KEY = "__plat_route_meta__"


def Controller(
    controller_name: str | None = None,
    opts: Mapping[str, Any] | None = None,
) -> Callable[[C], C]:
    options = dict(opts or {})

    def decorator(cls: C) -> C:
        meta = ensure_controller_meta(cls)
        _apply_controller_options(meta, cls, controller_name, options)
        return cls

    return decorator


def _apply_controller_options(
    meta: ControllerMeta,
    cls: type,
    controller_name: str | None,
    options: dict[str, Any],
) -> None:
    meta.base_path = controller_name or cls.__name__
    meta.tag = cast(str | None, options.get("tag")) or controller_name or cls.__name__
    meta.auth = cast(str | None, options.get("auth"))
    meta.rate_limit = options.get("rateLimit", options.get("rate_limit"))
    meta.token_limit = options.get("tokenLimit", options.get("token_limit"))
    meta.cache = options.get("cache")


class RouteDecorator(Protocol):
    """Name the two ways a route decorator is used: alone, or with a path and options."""

    @overload
    def __call__(self, fn: F, /) -> F:
        """Decorate a controller operation that keeps its own name as the route path."""
        ...

    @overload
    def __call__(
        self, path: str = "/", opts: Mapping[str, Any] | None = None, /
    ) -> Callable[[F], F]:
        """Decorate a controller operation with the address and options it declares."""
        ...


def _route_decorator(method: HttpMethod) -> RouteDecorator:
    def factory(
        arg: str | Mapping[str, Any] | F | None = None,
        opts: Mapping[str, Any] | None = None,
    ):
        if callable(arg):
            return _decorate_route(cast(F, arg), method, None, {})

        decorator_path: str | None = None
        options: dict[str, Any] = dict(opts or {})
        if isinstance(arg, str):
            decorator_path = arg
        elif isinstance(arg, Mapping):
            options = dict(arg)
        elif arg is not None:
            raise TypeError(f"Unsupported decorator argument for {method}: {arg!r}")

        def decorator(fn: F) -> F:
            return _decorate_route(fn, method, decorator_path, options)

        return decorator

    return cast(RouteDecorator, factory)


def _decorate_route(
    fn: F,
    method: HttpMethod,
    decorator_path: str | None,
    options: dict[str, Any],
) -> F:
    meta = RouteMeta(
        name=fn.__name__,
        method=method,
        path=f"/{fn.__name__}",
        decorator_path=decorator_path,
        auth=cast(str | None, options.get("auth")),
        summary=cast(str | None, options.get("summary")),
        description=cast(str | None, options.get("description")),
        opts=options or None,
    )
    fn.__dict__[ROUTE_METADATA_KEY] = meta
    return fn


GET = _route_decorator("GET")
POST = _route_decorator("POST")
PUT = _route_decorator("PUT")
PATCH = _route_decorator("PATCH")
DELETE = _route_decorator("DELETE")
STREAM = _route_decorator("WEBSOCKET")
"""Declare a persistent socket route that pushes typed payloads while work happens."""
