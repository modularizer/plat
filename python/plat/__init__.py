"""plat — Python client, CLI, and server helpers for plat."""

from typing import TYPE_CHECKING

from .errors import HTTP_ERROR_TYPES

if TYPE_CHECKING:
    # Declared for type checkers only: the runtime resolves these lazily below, so
    # importing plat never imports the CLI engine, a server or an HTTP client.
    from .auth import JwtAuthConfig as JwtAuthConfig
    from .auth import create_jwt_auth as create_jwt_auth
    from .auth import sign_refresh_token as sign_refresh_token
    from .auth import sign_token as sign_token
    from .authority_server import AuthorityServerOptions as AuthorityServerOptions
    from .authority_server import create_authority_server_controller as create_authority_server_controller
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
    from .client import AsyncClient as AsyncClient
    from .client import SyncClient as SyncClient
    from .css_identity import CSSAuthorityKeyPair as CSSAuthorityKeyPair
    from .css_identity import CSSAuthorityRecord as CSSAuthorityRecord
    from .css_identity import CSSAuthorityServer as CSSAuthorityServer
    from .css_identity import CSSKnownHostRecord as CSSKnownHostRecord
    from .css_identity import create_public_key_fingerprint as create_public_key_fingerprint
    from .css_identity import create_signed_authority_record as create_signed_authority_record
    from .css_identity import load_known_host as load_known_host
    from .css_identity import load_known_hosts_json as load_known_hosts_json
    from .css_identity import resolve_known_host_from_authorities as resolve_known_host_from_authorities
    from .css_identity import save_known_host as save_known_host
    from .css_identity import save_known_hosts_json as save_known_hosts_json
    from .css_identity import trust_on_first_use as trust_on_first_use
    from .css_identity import verify_authority_record as verify_authority_record
    from .css_identity import verify_server_identity as verify_server_identity
    from .decorators import Controller as Controller
    from .decorators import DELETE as DELETE
    from .decorators import GET as GET
    from .decorators import PATCH as PATCH
    from .decorators import POST as POST
    from .decorators import PUT as PUT
    from .decorators import STREAM as STREAM
    from .errors import BadGateway as BadGateway
    from .errors import BadRequest as BadRequest
    from .errors import Conflict as Conflict
    from .errors import ContentTooLarge as ContentTooLarge
    from .errors import ExpectationFailed as ExpectationFailed
    from .errors import FailedDependency as FailedDependency
    from .errors import Forbidden as Forbidden
    from .errors import GatewayTimeout as GatewayTimeout
    from .errors import Gone as Gone
    from .errors import HttpError as HttpError
    from .errors import HttpResponse as HttpResponse
    from .errors import HttpVersionNotSupported as HttpVersionNotSupported
    from .errors import ImATeapot as ImATeapot
    from .errors import InsufficientStorage as InsufficientStorage
    from .errors import InternalServerError as InternalServerError
    from .errors import LengthRequired as LengthRequired
    from .errors import Locked as Locked
    from .errors import LoopDetected as LoopDetected
    from .errors import MethodNotAllowed as MethodNotAllowed
    from .errors import MisdirectedRequest as MisdirectedRequest
    from .errors import NetworkAuthenticationRequired as NetworkAuthenticationRequired
    from .errors import NotAcceptable as NotAcceptable
    from .errors import NotExtended as NotExtended
    from .errors import NotFound as NotFound
    from .errors import NotImplemented as NotImplemented
    from .errors import PaymentRequired as PaymentRequired
    from .errors import PreconditionFailed as PreconditionFailed
    from .errors import PreconditionRequired as PreconditionRequired
    from .errors import ProxyAuthenticationRequired as ProxyAuthenticationRequired
    from .errors import RangeNotSatisfiable as RangeNotSatisfiable
    from .errors import RequestHeaderFieldsTooLarge as RequestHeaderFieldsTooLarge
    from .errors import RequestTimeout as RequestTimeout
    from .errors import ServiceUnavailable as ServiceUnavailable
    from .errors import TooEarly as TooEarly
    from .errors import TooManyRequests as TooManyRequests
    from .errors import Unauthorized as Unauthorized
    from .errors import UnavailableForLegalReasons as UnavailableForLegalReasons
    from .errors import UnprocessableContent as UnprocessableContent
    from .errors import UnsupportedMediaType as UnsupportedMediaType
    from .errors import UpgradeRequired as UpgradeRequired
    from .errors import UriTooLong as UriTooLong
    from .errors import VariantAlsoNegotiates as VariantAlsoNegotiates
    from .errors import created as created
    from .errors import no_content as no_content
    from .errors import ok as ok
    from .openapi_client import OpenAPIAsyncClient as OpenAPIAsyncClient
    from .openapi_client import OpenAPIPromiseClient as OpenAPIPromiseClient
    from .openapi_client import OpenAPISyncClient as OpenAPISyncClient
    from .openapi_client import PLATPromise as PLATPromise
    from .openapi_client import connect_async_client_side_server as connect_async_client_side_server
    from .openapi_client import connect_client_side_server as connect_client_side_server
    from .openapi_client import create_async_client as create_async_client
    from .openapi_client import create_async_openapi_client as create_async_openapi_client
    from .openapi_client import create_openapi_client as create_openapi_client
    from .openapi_client import create_promise_openapi_client as create_promise_openapi_client
    from .openapi_client import load_openapi_spec as load_openapi_spec
    from .plugins import BucketConfig as BucketConfig
    from .plugins import CacheEntry as CacheEntry
    from .plugins import RateLimitEntry as RateLimitEntry
    from .plugins import TokenCallCostFormula as TokenCallCostFormula
    from .plugins import TokenLimitEntry as TokenLimitEntry
    from .plugins import TokenResponseCostFormula as TokenResponseCostFormula
    from .plugins import create_in_memory_cache as create_in_memory_cache
    from .plugins import create_in_memory_rate_limit as create_in_memory_rate_limit
    from .plugins import create_in_memory_token_limit as create_in_memory_token_limit
    from .protocol_plugin import ServerProtocolPlugin as ServerProtocolPlugin
    from .protocol_plugin import ServerTransportRuntime as ServerTransportRuntime
    from .server import PLATServer as PLATServer
    from .server import create_server as create_server
    from .server import discover_controller_classes as discover_controller_classes
    from .server_types import PLATServerOptions as PLATServerOptions
    from .server_types import RouteContext as RouteContext
    from .static import FileResponse as FileResponse
    from .static import HttpDocument as HttpDocument
    from .static import Redirect as Redirect
    from .static import StaticFolder as StaticFolder
    from .static import as_response as as_response
    from .streams import SessionSocket as SessionSocket
    from .streams import StreamRefused as StreamRefused
    from .transport_plugin import OpenAPIClientTransportPlugin as OpenAPIClientTransportPlugin
    from .transport_plugin import TransportRequest as TransportRequest
    from .type_registry import register_input_coercer as register_input_coercer
    from .type_registry import register_output_serializer as register_output_serializer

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
    "FileResponse",
    "HttpDocument",
    "Redirect",
    "StaticFolder",
    "as_response",
    "STREAM",
    "SessionSocket",
    "StreamRefused",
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
    "TransportRequest",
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
    if name in {"Controller", "GET", "POST", "PUT", "PATCH", "DELETE", "STREAM"}:
        from .decorators import STREAM, Controller, DELETE, GET, PATCH, POST, PUT

        exports = {
            "Controller": Controller,
            "GET": GET,
            "POST": POST,
            "PUT": PUT,
            "PATCH": PATCH,
            "DELETE": DELETE,
            "STREAM": STREAM,
        }
        return exports[name]
    if name in {"SessionSocket", "StreamRefused"}:
        from .streams import SessionSocket, StreamRefused

        exports = {"SessionSocket": SessionSocket, "StreamRefused": StreamRefused}
        return exports[name]
    if name in {"RouteContext", "PLATServerOptions"}:
        from .server_types import RouteContext, PLATServerOptions

        exports = {
            "RouteContext": RouteContext,
            "PLATServerOptions": PLATServerOptions,
        }
        return exports[name]
    if name in {"OpenAPIClientTransportPlugin", "TransportRequest"}:
        from .transport_plugin import OpenAPIClientTransportPlugin, TransportRequest

        exports = {
            "OpenAPIClientTransportPlugin": OpenAPIClientTransportPlugin,
            "TransportRequest": TransportRequest,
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
    if name in {"FileResponse", "HttpDocument", "Redirect", "StaticFolder", "as_response"}:
        from .static import FileResponse, HttpDocument, Redirect, StaticFolder, as_response

        exports = {
            "FileResponse": FileResponse,
            "HttpDocument": HttpDocument,
            "Redirect": Redirect,
            "StaticFolder": StaticFolder,
            "as_response": as_response,
        }
        return exports[name]
    raise AttributeError(name)


def __dir__():
    return sorted(set(globals().keys()) | set(__all__))
