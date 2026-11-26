"""plat — Python client, CLI, and server helpers for plat."""

from typing import TYPE_CHECKING

from .errors import HTTP_ERROR_TYPES

if TYPE_CHECKING:
    # Declared for type checkers only: the runtime resolves these lazily below, so
    # importing plat never imports the CLI engine, a server or an HTTP client.
    from .cli import CliCommand as CliCommand
    from .cli import CliContext as CliContext
    from .cli import CliCustomCommand as CliCustomCommand
    from .cli import CliExtension as CliExtension
    from .cli import CliIo as CliIo
    from .cli import CliOptions as CliOptions
    from .cli import CliParameter as CliParameter
    from .cli import CliParsed as CliParsed
    from .cli import CliUnknown as CliUnknown
    from .cli import commands_from_spec as commands_from_spec
    from .cli import commands_from_tools as commands_from_tools
    from .cli import controller_operations as controller_operations
    from .cli import default_help as default_help
    from .cli import default_parse_args as default_parse_args
    from .cli import name_words as name_words
    from .cli import normalize_name as normalize_name
    from .cli import resolve_command as resolve_command
    from .cli import run_cli as run_cli
    from .cli import run_controller_cli as run_controller_cli
    from .cli import run_spec_cli as run_spec_cli

__all__ = [
    "AsyncClient",
    "Controller",
    "JwtAuthConfig",
    "DELETE",
    "DEFAULT_RPC_PATH",
    "GET",
    "HttpError",
    "HttpResponse",
    "OpenAPIAsyncClient",
    "OpenAPIPromiseClient",
    "OpenAPISyncClient",
    "PATCH",
    "POST",
    "PUT",
    "BucketConfig",
    "CacheEntry",
    "RETRYABLE_STATUS",
    "RateLimitEntry",
    "RouteContext",
    "SyncClient",
    "TokenCallCostFormula",
    "TokenLimitEntry",
    "TokenResponseCostFormula",
    "PLATPromise",
    "PLATServer",
    "PLATServerOptions",
    "CliCommand",
    "CliContext",
    "CliCustomCommand",
    "CliExtension",
    "CliIo",
    "CliOptions",
    "CliParameter",
    "CliParsed",
    "CliUnknown",
    "commands_from_spec",
    "commands_from_tools",
    "controller_operations",
    "default_help",
    "default_parse_args",
    "name_words",
    "normalize_name",
    "resolve_command",
    "run_cli",
    "run_controller_cli",
    "run_spec_cli",
    "CSSAuthorityRecord",
    "CSSAuthorityKeyPair",
    "CSSAuthorityServer",
    "CSSKnownHostRecord",
    "AuthorityServerOptions",
    "create_jwt_auth",
    "create_async_client",
    "create_async_openapi_client",
    "create_authority_server_controller",
    "connect_async_client_side_server",
    "connect_client_side_server",
    "create_in_memory_cache",
    "create_in_memory_rate_limit",
    "create_in_memory_token_limit",
    "create_openapi_client",
    "create_public_key_fingerprint",
    "create_signed_authority_record",
    "create_promise_openapi_client",
    "create_server",
    "created",
    "discover_controller_classes",
    "load_known_host",
    "load_known_hosts_json",
    "load_openapi_spec",
    "OpenAPIClientTransportPlugin",
    "TransportPluginRequest",
    "ServerProtocolPlugin",
    "ServerTransportRuntime",
    "no_content",
    "ok",
    "register_input_coercer",
    "register_output_serializer",
    "resolve_known_host_from_authorities",
    "save_known_host",
    "save_known_hosts_json",
    "sign_refresh_token",
    "sign_token",
    "trust_on_first_use",
    "verify_authority_record",
    "verify_server_identity",
    *sorted(HTTP_ERROR_TYPES.keys()),
]


def __getattr__(name):
    if name in {
        "SyncClient",
        "AsyncClient",
        "RETRYABLE_STATUS",
        "DEFAULT_RPC_PATH",
        "OpenAPISyncClient",
        "OpenAPIAsyncClient",
        "OpenAPIPromiseClient",
        "PLATPromise",
        "create_openapi_client",
        "create_async_openapi_client",
        "create_async_client",
        "create_promise_openapi_client",
        "connect_client_side_server",
        "connect_async_client_side_server",
        "load_openapi_spec",
    }:
        from .client import AsyncClient, RETRYABLE_STATUS, SyncClient
        from .rpc import DEFAULT_RPC_PATH
        from .openapi_client import (
            OpenAPIAsyncClient,
            OpenAPIPromiseClient,
            OpenAPISyncClient,
            PLATPromise,
            connect_async_client_side_server,
            connect_client_side_server,
            create_async_openapi_client,
            create_openapi_client,
            create_promise_openapi_client,
            load_openapi_spec,
        )

        exports = {
            "SyncClient": SyncClient,
            "AsyncClient": AsyncClient,
            "RETRYABLE_STATUS": RETRYABLE_STATUS,
            "DEFAULT_RPC_PATH": DEFAULT_RPC_PATH,
            "OpenAPISyncClient": OpenAPISyncClient,
            "OpenAPIAsyncClient": OpenAPIAsyncClient,
            "OpenAPIPromiseClient": OpenAPIPromiseClient,
            "PLATPromise": PLATPromise,
            "create_openapi_client": create_openapi_client,
            "create_async_openapi_client": create_async_openapi_client,
            "create_async_client": create_async_openapi_client,
            "create_promise_openapi_client": create_promise_openapi_client,
            "connect_client_side_server": connect_client_side_server,
            "connect_async_client_side_server": connect_async_client_side_server,
            "load_openapi_spec": load_openapi_spec,
        }
        return exports[name]
    if name in {"Controller", "GET", "POST", "PUT", "PATCH", "DELETE"}:
        from .decorators import Controller, DELETE, GET, PATCH, POST, PUT

        exports = {
            "Controller": Controller,
            "GET": GET,
            "POST": POST,
            "PUT": PUT,
            "PATCH": PATCH,
            "DELETE": DELETE,
        }
        return exports[name]
    if name in {"RouteContext", "PLATServerOptions"}:
        from .server_types import RouteContext, PLATServerOptions

        exports = {
            "RouteContext": RouteContext,
            "PLATServerOptions": PLATServerOptions,
        }
        return exports[name]
    if name in {"OpenAPIClientTransportPlugin", "TransportPluginRequest"}:
        from .transport_plugin import OpenAPIClientTransportPlugin, TransportPluginRequest

        exports = {
            "OpenAPIClientTransportPlugin": OpenAPIClientTransportPlugin,
            "TransportPluginRequest": TransportPluginRequest,
        }
        return exports[name]
    if name in {"ServerProtocolPlugin", "ServerTransportRuntime"}:
        from .protocol_plugin import ServerProtocolPlugin, ServerTransportRuntime

        exports = {
            "ServerProtocolPlugin": ServerProtocolPlugin,
            "ServerTransportRuntime": ServerTransportRuntime,
        }
        return exports[name]
    if name in {"register_input_coercer", "register_output_serializer"}:
        from .type_registry import register_input_coercer, register_output_serializer

        exports = {
            "register_input_coercer": register_input_coercer,
            "register_output_serializer": register_output_serializer,
        }
        return exports[name]
    if name in {"JwtAuthConfig", "create_jwt_auth", "sign_token", "sign_refresh_token"}:
        from .auth import JwtAuthConfig, create_jwt_auth, sign_refresh_token, sign_token

        exports = {
            "JwtAuthConfig": JwtAuthConfig,
            "create_jwt_auth": create_jwt_auth,
            "sign_token": sign_token,
            "sign_refresh_token": sign_refresh_token,
        }
        return exports[name]
    if name in {"HttpError", "HttpResponse", "ok", "created", "no_content", *HTTP_ERROR_TYPES.keys()}:
        from .errors import HttpError, HttpResponse, created, no_content, ok

        exports = {
            "HttpError": HttpError,
            "HttpResponse": HttpResponse,
            "ok": ok,
            "created": created,
            "no_content": no_content,
            **HTTP_ERROR_TYPES,
        }
        return exports[name]
    if name in {
        "BucketConfig",
        "CacheEntry",
        "RateLimitEntry",
        "TokenCallCostFormula",
        "TokenLimitEntry",
        "TokenResponseCostFormula",
        "create_in_memory_cache",
        "create_in_memory_rate_limit",
        "create_in_memory_token_limit",
    }:
        from .plugins import (
            BucketConfig,
            CacheEntry,
            RateLimitEntry,
            TokenCallCostFormula,
            TokenLimitEntry,
            TokenResponseCostFormula,
            create_in_memory_cache,
            create_in_memory_rate_limit,
            create_in_memory_token_limit,
        )

        exports = {
            "BucketConfig": BucketConfig,
            "CacheEntry": CacheEntry,
            "RateLimitEntry": RateLimitEntry,
            "TokenCallCostFormula": TokenCallCostFormula,
            "TokenLimitEntry": TokenLimitEntry,
            "TokenResponseCostFormula": TokenResponseCostFormula,
            "create_in_memory_cache": create_in_memory_cache,
            "create_in_memory_rate_limit": create_in_memory_rate_limit,
            "create_in_memory_token_limit": create_in_memory_token_limit,
        }
        return exports[name]
    if name in {
        "CSSAuthorityRecord",
        "CSSAuthorityKeyPair",
        "CSSAuthorityServer",
        "CSSKnownHostRecord",
        "AuthorityServerOptions",
        "create_authority_server_controller",
        "create_public_key_fingerprint",
        "create_signed_authority_record",
        "load_known_host",
        "load_known_hosts_json",
        "resolve_known_host_from_authorities",
        "save_known_host",
        "save_known_hosts_json",
        "trust_on_first_use",
        "verify_authority_record",
        "verify_server_identity",
    }:
        from .css_identity import (
            CSSAuthorityRecord,
            CSSAuthorityKeyPair,
            CSSAuthorityServer,
            CSSKnownHostRecord,
            create_public_key_fingerprint,
            create_signed_authority_record,
            load_known_host,
            load_known_hosts_json,
            resolve_known_host_from_authorities,
            save_known_host,
            save_known_hosts_json,
            trust_on_first_use,
            verify_authority_record,
            verify_server_identity,
        )
        from .authority_server import AuthorityServerOptions, create_authority_server_controller

        exports = {
            "CSSAuthorityRecord": CSSAuthorityRecord,
            "CSSAuthorityKeyPair": CSSAuthorityKeyPair,
            "CSSAuthorityServer": CSSAuthorityServer,
            "CSSKnownHostRecord": CSSKnownHostRecord,
            "AuthorityServerOptions": AuthorityServerOptions,
            "create_authority_server_controller": create_authority_server_controller,
            "create_public_key_fingerprint": create_public_key_fingerprint,
            "create_signed_authority_record": create_signed_authority_record,
            "load_known_host": load_known_host,
            "load_known_hosts_json": load_known_hosts_json,
            "resolve_known_host_from_authorities": resolve_known_host_from_authorities,
            "save_known_host": save_known_host,
            "save_known_hosts_json": save_known_hosts_json,
            "trust_on_first_use": trust_on_first_use,
            "verify_authority_record": verify_authority_record,
            "verify_server_identity": verify_server_identity,
        }
        return exports[name]
    if name in {
        "CliCommand",
        "CliContext",
        "CliCustomCommand",
        "CliExtension",
        "CliIo",
        "CliOptions",
        "CliParameter",
        "CliParsed",
        "CliUnknown",
        "commands_from_spec",
        "commands_from_tools",
        "controller_operations",
        "default_help",
        "default_parse_args",
        "name_words",
        "normalize_name",
        "resolve_command",
        "run_cli",
        "run_controller_cli",
        "run_spec_cli",
    }:
        from .cli import (
            CliCommand,
            CliContext,
            CliCustomCommand,
            CliExtension,
            CliIo,
            CliOptions,
            CliParameter,
            CliParsed,
            CliUnknown,
            commands_from_spec,
            commands_from_tools,
            controller_operations,
            default_help,
            default_parse_args,
            name_words,
            normalize_name,
            resolve_command,
            run_cli,
            run_controller_cli,
            run_spec_cli,
        )

        exports = {
            "CliCommand": CliCommand,
            "CliContext": CliContext,
            "CliCustomCommand": CliCustomCommand,
            "CliExtension": CliExtension,
            "CliIo": CliIo,
            "CliOptions": CliOptions,
            "CliParameter": CliParameter,
            "CliParsed": CliParsed,
            "CliUnknown": CliUnknown,
            "commands_from_spec": commands_from_spec,
            "commands_from_tools": commands_from_tools,
            "controller_operations": controller_operations,
            "default_help": default_help,
            "default_parse_args": default_parse_args,
            "name_words": name_words,
            "normalize_name": normalize_name,
            "resolve_command": resolve_command,
            "run_cli": run_cli,
            "run_controller_cli": run_controller_cli,
            "run_spec_cli": run_spec_cli,
        }
        return exports[name]
    if name in {"PLATServer", "create_server", "discover_controller_classes"}:
        from .server import PLATServer, create_server, discover_controller_classes

        exports = {
            "PLATServer": PLATServer,
            "create_server": create_server,
            "discover_controller_classes": discover_controller_classes,
        }
        return exports[name]
    raise AttributeError(name)


def __dir__():
    return sorted(set(globals().keys()) | set(__all__))
