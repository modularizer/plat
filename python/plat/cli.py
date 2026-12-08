"""plat CLI runtime — one engine for spec methods, controller methods and CLI-only commands."""

from __future__ import annotations

import json
import os
import re
import sys
import urllib.parse
from collections.abc import Callable, Mapping, Sequence
from dataclasses import dataclass, field
from typing import Any

from .logging import get_logger
from .openapi_client import create_openapi_client

logger = get_logger("plat.cli")

# ── command names ────────────────────────────────────────────

_SPLIT_CAMEL = re.compile(r"([a-z0-9])([A-Z])")
_SPLIT_ACRONYM = re.compile(r"([A-Z]+)([A-Z][a-z])")
_SPLIT_WORDS = re.compile(r"[\s_.\-]+")


def name_words(name: str) -> tuple[str, ...]:
    """Split a command spelling into lowercase words on case, dash, dot and space boundaries."""
    spaced = _SPLIT_CAMEL.sub(r"\1 \2", name)
    spaced = _SPLIT_ACRONYM.sub(r"\1 \2", spaced)
    return tuple(word.casefold() for word in _SPLIT_WORDS.split(spaced) if word)


def normalize_name(name: str) -> str:
    """Return the comparison key shared by every spelling of one command."""
    return "".join(name_words(name))


@dataclass(frozen=True)
class ResolvedCommand:
    """Say which declared name the leading words used, and how many words it took."""

    name: str | None = None
    consumed: int = 0
    reason: str = "unknown"
    candidates: tuple[str, ...] = ()

    @property
    def matched(self) -> bool:
        """Report whether the leading words named exactly one command."""
        return self.name is not None


def _is_name_token(token: str) -> bool:
    """Report whether a token may be part of a command name rather than a flag or value."""
    return not token.startswith(("-", "{", "[")) and "=" not in token


def resolve_command(names: Sequence[str], argv: Sequence[str]) -> ResolvedCommand:
    """Resolve the leading words to one declared name, preferring the longest spelling.

    ``run clone feed``, ``runCloneFeed`` and ``run_clone_feed`` all name the same command.
    Two names that normalize identically are ambiguous, never guessed.
    """
    by_key: dict[str, list[str]] = {}
    for name in names:
        by_key.setdefault(normalize_name(name), []).append(name)
    run = 0
    while run < len(argv) and _is_name_token(argv[run]):
        run += 1
    for length in range(run, 0, -1):
        if length == 1 and argv[0] in names:
            return ResolvedCommand(name=argv[0], consumed=1)
        matches = by_key.get(normalize_name(" ".join(argv[:length])))
        if matches is None:
            continue
        if len(matches) == 1:
            return ResolvedCommand(name=matches[0], consumed=length)
        return ResolvedCommand(reason="ambiguous", candidates=tuple(matches))
    return ResolvedCommand()


# ── commands and options ────────────────────────────────────


@dataclass(frozen=True)
class CliParameter:
    """Describe one flag a command accepts.

    ``takes_value`` is false for a switch: ``--verbose`` is the whole input and never
    consumes the word after it. A value flag accepts ``--key=value`` or ``--key value``.
    """

    name: str
    required: bool = False
    help: str = ""
    takes_value: bool = True


@dataclass(frozen=True)
class CliCommand:
    """Describe one callable operation exposed as a command."""

    name: str
    summary: str = ""
    params: tuple[CliParameter, ...] = ()


@dataclass(frozen=True)
class CliParsed:
    """Carry parsed flags, the selected format and the bare words in order."""

    input: Mapping[str, object] = field(default_factory=dict)
    format: str = ""
    words: tuple[str, ...] = ()


CliCall = Callable[[CliCommand, Mapping[str, object], "CliContext"], object]
"""Invoke one command's operation with validated input."""

CliHandler = Callable[["CliContext"], object]
"""Run one CLI layer; returning a value prints it in the chosen format."""

CliParser = Callable[[Sequence[str], CliCommand | None], CliParsed]
"""Read flags and bare words for one command."""

Formatter = Callable[[object], str]
"""Render one result for the console."""


@dataclass(frozen=True)
class CliContext:
    """Give one command everything it may read, say and run."""

    argv: tuple[str, ...]
    name: str
    command: CliCommand | None
    input: Mapping[str, object]
    format: str
    log: Callable[[str], None]
    error: Callable[[str], None]
    invoke: Callable[[Mapping[str, object] | None], object] = lambda _input=None: None

    def operation_input(self) -> dict[str, object]:
        """Return only the flags the declared operation accepts, dropping CLI-only ones."""
        if self.command is None:
            return dict(self.input)
        declared = {_camel_flag(param.name) for param in self.command.params}
        return {key: value for key, value in self.input.items() if key in declared}


@dataclass(frozen=True)
class CliUnknown:
    """Report words that named no command, with the names that were close."""

    argv: tuple[str, ...]
    reason: str
    candidates: tuple[str, ...]

    @property
    def words(self) -> str:
        """Return the untaken words joined for a fallback command, without flags."""
        return " ".join(token for token in self.argv if not token.startswith("-"))


@dataclass(frozen=True)
class CliCustomCommand:
    """Describe a CLI-only command: its own flags, positional words and handler."""

    handler: CliHandler
    summary: str = ""
    params: tuple[CliParameter, ...] = ()
    positional: tuple[str, ...] = ()


@dataclass(frozen=True)
class CliExtension:
    """Add CLI-only flags and presentation to a declared operation without replacing it.

    The handler runs instead of the plain call, so it may validate its own input and use
    ``context.invoke(...)`` to run the operation itself. Returning a value prints it.
    """

    handler: CliHandler
    params: tuple[CliParameter, ...] = ()
    positional: tuple[str, ...] = ()


@dataclass
class CliIo:
    """Replace console output for embedding and tests."""

    log: Callable[[str], None] = print
    error: Callable[[str], None] = lambda text: print(text, file=sys.stderr)


@dataclass
class CliOptions:
    """Everything a CLI may change without replacing the engine."""

    call: CliCall | None = None
    commands: Mapping[str, CliCustomCommand] = field(default_factory=dict)
    extensions: Mapping[str, CliExtension] = field(default_factory=dict)
    aliases: Mapping[str, str] = field(default_factory=dict)
    positional: Mapping[str, tuple[str, ...]] = field(default_factory=dict)
    on_unknown: Callable[[CliUnknown, CliContext], bool] | None = None
    parse_args: CliParser | None = None
    render_help: Callable[[tuple[CliCommand, ...], "CliOptions"], str] | None = None
    formatters: Mapping[str, Formatter] = field(default_factory=dict)
    title: str = "plat"
    default_format: str = "json"
    io: CliIo = field(default_factory=CliIo)


# ── argument parsing ────────────────────────────────────────

_RAW_FLAG = re.compile(r"^--([\w-]+)=(.*)$")
_BARE_FLAG = re.compile(r"^--([\w-]+)$")
_NUMBER = re.compile(r"^-?\d+(\.\d+)?$")


def _coerce_flag_value(raw: str) -> object:
    """Read a flag value as a boolean, number or JSON literal where it plainly is one."""
    if raw == "true":
        return True
    if raw == "false":
        return False
    if _NUMBER.match(raw):
        return float(raw) if "." in raw else int(raw)
    if raw.startswith(("{", "[")):
        try:
            return json.loads(raw)
        except json.JSONDecodeError:
            return raw
    return raw


def _camel_flag(name: str) -> str:
    """Read a dashed flag as the snake/camel parameter name the handler expects."""
    return name.replace("-", "_")


def _dashed_flag(name: str) -> str:
    """Present a snake_case contract field as the dashed flag a console offers."""
    return name.replace("_", "-")


def default_parse_args(
    argv: Sequence[str], command: CliCommand | None = None
) -> CliParsed:
    """Read `--key=value`, `--key value`, declared switches and bare words.

    Only a declared value flag takes the next word as its value; a declared switch, an
    undeclared flag and a flag at the end of the line are all switches. An undeclared flag
    therefore never swallows a word someone meant as a positional argument. `--format`
    selects the output.
    """
    params = command.params if command is not None else ()
    value_flags = {
        _camel_flag(parameter.name) for parameter in params if parameter.takes_value
    }
    values: dict[str, object] = {}
    words: list[str] = []
    output_format = ""
    position = 0
    while position < len(argv):
        token = argv[position]
        position += 1
        raw_flag = _RAW_FLAG.match(token)
        if raw_flag is not None:
            key, raw = raw_flag.group(1), raw_flag.group(2)
            if key == "format":
                output_format = raw
                continue
            values[_camel_flag(key)] = _coerce_flag_value(raw)
            continue
        bare_flag = _BARE_FLAG.match(token)
        if bare_flag is not None:
            key = bare_flag.group(1)
            if key == "format":
                output_format = ""
                continue
            following = argv[position] if position < len(argv) else None
            if (
                _camel_flag(key) in value_flags
                and following
                and _is_name_token(following)
            ):
                values[_camel_flag(key)] = _coerce_flag_value(following)
                position += 1
                continue
            values[_camel_flag(key)] = True
            continue
        words.append(token)
    return CliParsed(input=values, format=output_format, words=tuple(words))


def _apply_positional(
    values: dict[str, object], params: Sequence[str], words: Sequence[str]
) -> tuple[str, ...]:
    """Fill declared parameters from bare words and return the words nothing claimed."""
    remaining = list(words)
    for position, param in enumerate(params):
        if param in values or not remaining:
            continue
        if position == len(params) - 1:
            values[param] = " ".join(remaining)
            remaining.clear()
            continue
        values[param] = remaining.pop(0)
    return tuple(remaining)


# ── formatters ──────────────────────────────────────────────

DASH = "\u2014"
ELLIPSIS = "\u2026"
HORIZONTAL = "\u2500"
VERTICAL = "\u2502"
TOP_LEFT = "\u250c"
TOP_MID = "\u252c"
TOP_RIGHT = "\u2510"
MIDDLE_LEFT = "\u251c"
MIDDLE_MID = "\u253c"
MIDDLE_RIGHT = "\u2524"
BOTTOM_LEFT = "\u2514"
BOTTOM_MID = "\u2534"
BOTTOM_RIGHT = "\u2518"
"""The box-drawing characters a table shares with its header and borders."""


def _plain(value: object) -> object:
    """Reduce a typed result to JSON-compatible values without a serialization library."""
    dump = getattr(value, "model_dump", None)
    if callable(dump):
        return dump(mode="json")
    if isinstance(value, Mapping):
        return {str(key): _plain(item) for key, item in value.items()}
    if isinstance(value, (list, tuple)):
        return [_plain(item) for item in value]
    return value


def format_json(data: object) -> str:
    """Render a result as indented JSON, including typed models."""
    return json.dumps(_plain(data), indent=2, default=str)


def format_yaml(data: object, indent: int = 0) -> str:
    """Render a result as YAML-shaped text without a YAML dependency."""
    pad = "  " * indent
    if data is None:
        return "null"
    if isinstance(data, bool):
        return "true" if data else "false"
    if isinstance(data, (int, float)):
        return str(data)
    if isinstance(data, str):
        return data
    if isinstance(data, list):
        if not data:
            return "[]"
        lines = []
        for item in data:
            if isinstance(item, dict):
                entries = list(item.items())
                first_k, first_v = entries[0]
                s = f"{pad}- {first_k}: {format_yaml(first_v, indent + 2)}"
                for k, v in entries[1:]:
                    s += f"\n{pad}  {k}: {format_yaml(v, indent + 2)}"
                lines.append(s)
            else:
                lines.append(f"{pad}- {format_yaml(item, indent + 1)}")
        return "\n".join(lines)
    if isinstance(data, dict):
        if not data:
            return "{}"
        lines = []
        for k, v in data.items():
            if isinstance(v, (dict, list)):
                lines.append(f"{pad}{k}:\n{format_yaml(v, indent + 1)}")
            else:
                lines.append(f"{pad}{k}: {format_yaml(v, indent)}")
        return "\n".join(lines)
    return str(data)


def format_human(data: object, indent: int = 0) -> str:
    """Render a result as short labelled lines."""
    pad = "  " * indent
    if data is None:
        return f"{pad}{DASH}"
    if not isinstance(data, (dict, list)):
        return f"{pad}{data}"
    if isinstance(data, list):
        if not data:
            return f"{pad}(empty)"
        return "\n".join(
            f"{pad}{i}. {format_human(item, 0).lstrip()}"
            for i, item in enumerate(data, 1)
        )
    lines = []
    for k, v in data.items():
        if isinstance(v, (dict, list)):
            lines.append(f"{pad}{k}:\n{format_human(v, indent + 1)}")
        else:
            lines.append(f"{pad}{k}: {v if v is not None else DASH}")
    return "\n".join(lines)


def format_table(data: object) -> str:
    """Render rows of equally named values as a bordered table."""
    if isinstance(data, list):
        rows = data
    elif isinstance(data, dict):
        arr = next((v for v in data.values() if isinstance(v, list)), None)
        rows = arr if arr is not None else [data]
    else:
        return str(data)

    if not rows:
        return "(empty)"
    if not isinstance(rows[0], dict):
        return "\n".join(str(row) for row in rows)

    flat_rows = [
        {
            key: json.dumps(value, default=str)
            if isinstance(value, (dict, list))
            else str(value if value is not None else "")
            for key, value in row.items()
        }
        for row in rows
    ]
    cols = list(dict.fromkeys(key for row in flat_rows for key in row))
    widths = {
        col: max([len(col), *(len(row.get(col, "")) for row in flat_rows)])
        for col in cols
    }

    def trunc(text: str, width: int) -> str:
        return text[: width - 1] + ELLIPSIS if len(text) > width else text

    def border(left: str, middle: str, right: str) -> str:
        return left + middle.join(HORIZONTAL * (widths[c] + 2) for c in cols) + right

    def cells(values: Mapping[str, str]) -> str:
        return (
            VERTICAL
            + VERTICAL.join(
                " " + trunc(values.get(col, ""), widths[col]).ljust(widths[col]) + " "
                for col in cols
            )
            + VERTICAL
        )

    lines = [
        border(TOP_LEFT, TOP_MID, TOP_RIGHT),
        cells({col: col for col in cols}),
        border(MIDDLE_LEFT, MIDDLE_MID, MIDDLE_RIGHT),
        *(cells(row) for row in flat_rows),
        border(BOTTOM_LEFT, BOTTOM_MID, BOTTOM_RIGHT),
    ]
    return "\n".join(lines)


def format_csv(data: object) -> str:
    """Render rows of equally named values as CSV."""
    import csv
    import io

    if isinstance(data, list):
        rows = data
    elif isinstance(data, dict):
        arr = next((v for v in data.values() if isinstance(v, list)), None)
        rows = arr if arr is not None else [data]
    else:
        return str(data)

    if not rows:
        return ""
    if not isinstance(rows[0], dict):
        return "\n".join(str(row) for row in rows)

    cols = list(dict.fromkeys(key for row in rows for key in row))
    buffer = io.StringIO()
    writer = csv.writer(buffer)
    writer.writerow(cols)
    for row in rows:
        writer.writerow(
            json.dumps(row.get(col), default=str)
            if isinstance(row.get(col), (dict, list))
            else str(row.get(col, ""))
            if row.get(col) is not None
            else ""
            for col in cols
        )
    return buffer.getvalue().rstrip()


MAXIMUM_LISTED_VERBS = 6
"""Lists more than this many verbs by their count instead of by name."""

DEFAULT_FORMATTERS: Mapping[str, Formatter] = {
    "json": format_json,
    "yaml": format_yaml,
    "human": format_human,
    "table": format_table,
    "csv": format_csv,
}
"""Every console format the engine prints without a custom formatter."""


def output(data: object, fmt: str) -> None:
    """Print one result through the named format, defaulting to JSON."""
    logger.info("%s", DEFAULT_FORMATTERS.get(fmt, format_json)(data))


# ── the engine ─────────────────────────────────────────────


def _render_params(
    params: Sequence[CliParameter], positional: Sequence[str] = ()
) -> str:
    """Render one command's flags, marking the optional ones and the filled-by-word ones."""
    return " ".join(
        f"--{param.name}" if param.required else f"[--{param.name}]"
        for param in params
        if param.name not in positional
    )


def _render_positional(params: Sequence[str]) -> str:
    """Render the bare words a command fills, marking the one that takes the rest."""
    return " ".join(
        f"<{param}...>" if index == len(params) - 1 else f"<{param}>"
        for index, param in enumerate(params)
    )


def default_help(commands: Sequence[CliCommand], options: CliOptions) -> str:
    """List what the CLI can run, its flags and the one output convention."""
    lines = [
        f"{options.title} CLI",
        "",
        "Usage: <command> [--key=value ...] [--flag] [--format=json|yaml|table|csv|human]",
        "",
        "Commands:",
    ]
    for name, custom in options.commands.items():
        suffix = f"  {DASH} {custom.summary}" if custom.summary else ""
        words = _render_positional(custom.positional)
        flags = _render_params(custom.params, custom.positional)
        lines.append(f"  {name:<24} {words} {flags}{suffix}".rstrip())
    for command in commands:
        if command.name in options.commands:
            continue
        extension = options.extensions.get(command.name)
        params = (*command.params, *(extension.params if extension is not None else ()))
        positional = (
            extension.positional
            if extension is not None and extension.positional
            else options.positional.get(command.name, ())
        )
        suffix = f"  {DASH} {command.summary}" if command.summary else ""
        words = _render_positional(positional)
        flags = _render_params(params, positional)
        lines.append(f"  {command.name:<24} {words} {flags}{suffix}".rstrip())
    return "\n".join(lines)


def _lowered(message: str) -> str:
    """Start a pydantic sentence in lower case without damaging an acronym."""
    if len(message) > 1 and message[0].isupper() and message[1].islower():
        return message[0].lower() + message[1:]
    return message


def refusal_line(error: BaseException) -> str:
    """Sum up a contract refusal as one sentence naming each flag a caller can fix."""
    from pydantic import ValidationError

    if not isinstance(error, ValidationError):
        return str(error).strip() or error.__class__.__name__
    reasons: list[str] = []
    for item in error.errors():
        loc = item.get("loc") or ()
        field = next((str(part) for part in reversed(loc) if isinstance(part, str)), "")
        flag = f"--{field.replace('_', '-')}" if field else "the input"
        kind = str(item.get("type", ""))
        if kind == "extra_forbidden":
            reasons.append(f"{flag} is not an option here")
        elif kind == "missing":
            reasons.append(f"{flag} is required")
        else:
            reasons.append(f"{flag}: {_lowered(str(item.get('msg', 'is not usable')))}")
    return "; ".join(reasons)


def command_word(title: str) -> str:
    """Return the console word a title names, without the program or the ``CLI`` suffix."""
    words = [word for word in title.split() if word not in {"CLI", "cli"}]
    if words and words[0] in {"pyg", "plat"}:
        words = words[1:]
    return " ".join(words) or "this command"


def _join_words(words: Sequence[str]) -> str:
    """Join the words of one small list the way a sentence reads."""
    if len(words) == 1:
        return words[0]
    return f"{', '.join(words[:-1])} or {words[-1]}"


def _unknown_message(
    first: str,
    reason: str,
    candidates: tuple[str, ...],
    *,
    command: str = "this command",
    verbs: tuple[str, ...] = (),
) -> str:
    """Name the words that failed, the command they were given to and the verbs it has."""
    if reason == "ambiguous":
        return f"Ambiguous command: {first}. Could be: {', '.join(candidates)}."
    if 1 <= len(verbs) <= MAXIMUM_LISTED_VERBS:
        return f"{command}: {first} is not an action; use {_join_words(verbs)}"
    if len(verbs) > MAXIMUM_LISTED_VERBS:
        return f"{command}: {first} is not an action; --help lists the {len(verbs)} it has"
    return f"{command}: {first} is not an action; --help lists what it does"


def run_cli(
    commands: Sequence[CliCommand],
    options: CliOptions,
    argv: Sequence[str] | None = None,
) -> int:
    """Run one command through the engine and return the exit code.

    CLI-only commands are matched before operations, so a CLI that only adds commands
    never needs a transport. Words that name no command may be handled by
    ``options.on_unknown``; otherwise the engine names them and the commands it has.
    """
    arguments = tuple(sys.argv[1:] if argv is None else argv)
    log, error = options.io.log, options.io.error
    parser = options.parse_args or default_parse_args
    render_help = options.render_help or default_help
    if not arguments or arguments[0] in {"help", "--help", "-h"}:
        log(render_help(tuple(commands), options))
        return 0
    if any(token in {"--help", "-h"} for token in arguments):
        log(render_help(tuple(commands), options))
        return 0

    declared = (
        *options.commands,
        *options.aliases,
        *(command.name for command in commands),
    )
    operation_names = {command.name for command in commands}
    resolved = resolve_command(declared, arguments)
    if resolved.matched:
        canonical = options.aliases.get(str(resolved.name), str(resolved.name))
        if canonical not in options.commands and canonical not in operation_names:
            resolved = ResolvedCommand(reason="unknown", candidates=())
    if not resolved.matched:
        fallback = CliContext(
            argv=arguments,
            name="",
            command=None,
            input={},
            format=options.default_format,
            log=log,
            error=error,
        )
        report = CliUnknown(
            argv=arguments, reason=resolved.reason, candidates=resolved.candidates
        )
        if options.on_unknown is not None and options.on_unknown(report, fallback):
            return 0
        error(
            _unknown_message(
                arguments[0],
                resolved.reason,
                resolved.candidates,
                command=command_word(options.title),
                verbs=tuple(sorted(dict.fromkeys(declared))),
            )
        )
        return 1

    name = options.aliases.get(str(resolved.name), str(resolved.name))
    custom = options.commands.get(name)
    command = (
        None
        if custom is not None
        else next((item for item in commands if item.name == name), None)
    )
    extension = None if command is None else options.extensions.get(name)
    rest = arguments[resolved.consumed :]
    if custom is not None:
        spec = CliCommand(name=name, summary=custom.summary, params=custom.params)
    elif command is not None:
        spec = CliCommand(
            name=name,
            summary=command.summary,
            params=(
                *command.params,
                *(extension.params if extension is not None else ()),
            ),
        )
    else:
        spec = None
    parsed = parser(rest, spec)
    values = dict(parsed.input)
    if custom is not None:
        positional = custom.positional
    elif extension is not None and extension.positional:
        positional = extension.positional
    else:
        positional = options.positional.get(name, ())
    leftover = _apply_positional(values, positional, parsed.words)
    if leftover:
        error(
            f"{name}: {leftover[0]} is not an option or a value here; "
            "--help lists the ones it has"
        )
        return 1
    allowed = {
        name.replace("-", "_")
        for name in (*[parameter.name for parameter in spec.params], *positional)
    }
    undeclared = sorted(set(values) - allowed) if spec else []
    if undeclared:
        flags = ", ".join(f"--{name.replace('_', '-')}" for name in undeclared)
        error(f"{name}: {flags} is not an option here; --help lists the ones it has")
        return 1

    def call_operation(override: Mapping[str, object] | None = None) -> object:
        """Run the declared operation with the caller's input and the engine transport."""
        if command is None:
            raise ValueError(f"{name} has no declared operation to run")
        if options.call is None:
            raise ValueError(f"{name} needs a transport: pass CliOptions.call")
        return options.call(
            command, dict(values if override is None else override), context
        )

    context = CliContext(
        argv=rest,
        name=name,
        command=command,
        input=values,
        format=parsed.format or options.default_format,
        log=log,
        error=error,
        invoke=call_operation,
    )
    try:
        if custom is not None:
            result = custom.handler(context)
        elif extension is not None:
            result = extension.handler(context)
        elif command is not None:
            result = call_operation()
        else:
            result = None
    except Exception as exc:  # noqa: BLE001 - the CLI boundary reports any failure as one line
        error(f"{name}: {refusal_line(exc)}")
        return 1
    if result is None:
        return 0
    formatter = options.formatters.get(context.format) or DEFAULT_FORMATTERS.get(
        context.format
    )
    if formatter is None:
        available = ", ".join((*DEFAULT_FORMATTERS, *options.formatters))
        error(f"{name}: unknown format {context.format}; available: {available}")
        return 1
    log(formatter(result))
    return 0


# ── commands from an OpenAPI document ──────────────────────


def _takes_value(field: object) -> bool:
    """Report whether a schema property needs a written value rather than a bare flag."""
    return not (isinstance(field, Mapping) and field.get("type") == "boolean")


def commands_from_spec(spec: Mapping[str, Any]) -> tuple[CliCommand, ...]:
    """Describe every operation in an OpenAPI document as one command."""
    commands: list[CliCommand] = []
    for _url_path, methods in (spec.get("paths") or {}).items():
        if not isinstance(methods, Mapping):
            continue
        for _http_method, operation in methods.items():
            if not isinstance(operation, Mapping) or not operation.get("operationId"):
                continue
            params: list[CliParameter] = []
            for param in operation.get("parameters") or ():
                if isinstance(param, Mapping) and isinstance(param.get("name"), str):
                    params.append(
                        CliParameter(param["name"], bool(param.get("required")))
                    )
            body = ((operation.get("requestBody") or {}).get("content") or {}).get(
                "application/json"
            ) or {}
            schema = body.get("schema") or {}
            required = set(schema.get("required") or ())
            for field_name, property_schema in (schema.get("properties") or {}).items():
                params.append(
                    CliParameter(
                        _dashed_flag(str(field_name)),
                        field_name in required,
                        takes_value=_takes_value(property_schema),
                    )
                )
            commands.append(
                CliCommand(
                    name=str(operation["operationId"]),
                    summary=str(operation.get("summary") or ""),
                    params=tuple(params),
                )
            )
    return tuple(commands)


def commands_from_tools(
    tools: Mapping[str, Mapping[str, Any]],
) -> tuple[CliCommand, ...]:
    """Describe every operation a PLAT server registered as one command."""
    commands: list[CliCommand] = []
    for tool_name, tool in tools.items():
        schema = tool.get("input_schema") or {}
        required = set(schema.get("required") or ())
        properties = schema.get("properties") or {}
        commands.append(
            CliCommand(
                name=str(tool.get("name") or tool_name),
                summary=str(tool.get("summary") or ""),
                params=tuple(
                    CliParameter(
                        _dashed_flag(str(name)),
                        name in required,
                        takes_value=_takes_value(property_schema),
                    )
                    for name, property_schema in properties.items()
                ),
            )
        )
    return tuple(commands)


def _replace_path_params(path: str, values: Mapping[str, object]) -> str:
    """Fill one route's path placeholders with URL-encoded caller values."""
    for key, value in values.items():
        path = path.replace("{" + key + "}", urllib.parse.quote(str(value), safe=""))
    return path


def request_spec_command(
    spec: Mapping[str, Any],
    command: Mapping[str, str],
    input_data: Mapping[str, object],
    base_url: str | None = None,
) -> object:
    """Send one declared operation over HTTP and return its decoded result."""
    base_url = (
        base_url
        or os.environ.get("API_URL")
        or (spec.get("servers") or [{}])[0].get("url", "http://localhost:3000")
    )
    client = create_openapi_client(spec, base_url=base_url)
    return client.call_route(
        command["method"],
        _replace_path_params(command["path"], input_data),
        dict(input_data),
    )


def run_spec_cli(
    spec: Mapping[str, Any],
    argv: Sequence[str] | None = None,
    base_url: str | None = None,
) -> None:
    """Run an OpenAPI document's operations as CLI commands over HTTP."""
    routes = {
        str(operation["operationId"]): {
            "method": str(http_method).upper(),
            "path": str(url_path),
        }
        for url_path, methods in (spec.get("paths") or {}).items()
        if isinstance(methods, Mapping)
        for http_method, operation in methods.items()
        if isinstance(operation, Mapping) and operation.get("operationId")
    }

    def call(
        command: CliCommand, input_data: Mapping[str, object], context: CliContext
    ) -> object:
        del context
        route = routes.get(command.name, {"method": "POST", "path": "/" + command.name})
        return request_spec_command(spec, route, input_data, base_url=base_url)

    options = CliOptions(
        call=call,
        title=str((spec.get("info") or {}).get("title") or "API"),
        io=CliIo(log=lambda text: logger.info("%s", text)),
    )
    code = run_cli(
        commands_from_spec(spec), options, tuple(sys.argv[1:] if argv is None else argv)
    )
    if code:
        raise SystemExit(code)


# ── commands from controllers, in process ──────────────────


def controller_operations(
    *controller_classes: type[Any],
) -> tuple[
    tuple[CliCommand, ...],
    Callable[[CliCommand, Mapping[str, object], CliContext], object],
]:
    """Describe controllers' operations and return the in-process transport for them.

    Every registered operation becomes one command, and its declared input contract is
    validated exactly as the HTTP endpoint would validate it. No server is started.
    """
    from .server import create_server

    server = create_server(
        {
            "openapi": False,
            "swagger": False,
            "redoc": False,
            "rpc": False,
            "calls": None,
        },
        *controller_classes,
    )

    def call(
        command: CliCommand, input_data: Mapping[str, object], context: CliContext
    ) -> object:
        del context
        operation = server.rpc_operations_by_id.get(command.name)
        if operation is None:
            raise ValueError(f"{command.name} is not a registered PLAT operation")
        input_model = operation.route_meta.input_model
        if input_model is None:
            return operation.bound_method()
        return operation.bound_method(input_model(**dict(input_data)))

    return commands_from_tools(server.tools), call


def run_controller_cli(
    *controller_classes: type[Any],
    argv: Sequence[str] | None = None,
    options: CliOptions | None = None,
) -> int:
    """Run controllers' own operations as CLI commands in this process, with no server."""
    commands, call = controller_operations(*controller_classes)
    settings = options or CliOptions()
    settings.call = call
    return run_cli(commands, settings, argv)


if __name__ == "__main__":
    print(default_help((), CliOptions(title="example")))
