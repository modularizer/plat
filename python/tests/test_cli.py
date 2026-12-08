from __future__ import annotations

import unittest
from typing import Any

from pydantic import BaseModel, ConfigDict

from plat import Controller, POST
from plat.cli import (
    CliCommand,
    CliContext,
    CliCustomCommand,
    CliExtension,
    CliIo,
    CliOptions,
    CliParameter,
    CliParsed,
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
)


class AskInput(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)
    question: str = ""


@Controller()
class DiscoveryApi:
    @POST()
    def how(self, input: AskInput) -> dict[str, str]:
        """Answer a feature question."""
        return {"answer": input.question}


class _RequiredFlag(BaseModel):
    """Declare one field so a refused answer has a flag to name."""

    model_config = ConfigDict(extra="forbid")

    budget: int


class _NoExtraFields(BaseModel):
    """Accept one field and refuse everything else, so a stray flag has a name."""

    model_config = ConfigDict(extra="forbid")

    question: str


def _io() -> tuple[CliIo, list[str], list[str]]:
    printed: list[str] = []
    errors: list[str] = []
    return CliIo(log=printed.append, error=errors.append), printed, errors


class NameTests(unittest.TestCase):
    def test_every_spelling_shares_one_key(self) -> None:
        self.assertEqual(name_words("runCloneFeed"), ("run", "clone", "feed"))
        self.assertEqual(name_words("run-clone-feed"), ("run", "clone", "feed"))
        self.assertEqual(normalize_name("run_clone_feed"), "runclonefeed")
        self.assertEqual(normalize_name("RunCloneFeed"), normalize_name("run clone feed"))

    def test_longest_spelling_wins_and_duplicates_are_ambiguous(self) -> None:
        resolved = resolve_command(("run", "runCloneFeed"), ["run", "clone", "feed", "x"])
        self.assertEqual((resolved.name, resolved.consumed), ("runCloneFeed", 3))
        self.assertEqual(resolve_command(("run",), ["run"]).consumed, 1)
        ambiguous = resolve_command(
            ("runCloneFeed", "run_clone_feed"), ["run", "clone", "feed"]
        )
        self.assertEqual(ambiguous.reason, "ambiguous")
        self.assertEqual(ambiguous.candidates, ("runCloneFeed", "run_clone_feed"))
        self.assertFalse(resolve_command(("run",), ["walk"]).matched)


class ParseTests(unittest.TestCase):
    def test_flags_values_format_and_words_keep_their_order(self) -> None:
        parsed = default_parse_args(
            ["--context", "--agent=claude", "--limit=3", "--json={}", "how", "do", "i"]
        )
        self.assertEqual(parsed.input["context"], True)
        self.assertEqual(parsed.input["agent"], "claude")
        self.assertEqual(parsed.input["limit"], 3)
        self.assertEqual(parsed.input["json"], {})
        self.assertEqual(parsed.words, ("how", "do", "i"))
        spaced = default_parse_args(["a", "--format=table", "b"])
        self.assertEqual((spaced.format, spaced.words), ("table", ("a", "b")))

    def test_a_value_flag_takes_the_next_word_and_a_switch_never_does(self) -> None:
        command = CliCommand(
            name="do",
            params=(
                CliParameter("context", takes_value=False),
                CliParameter("model"),
            ),
        )
        spaced = default_parse_args(
            ["--model", "claude-sonnet-4-5", "--context", "add", "a", "banner"], command
        )
        self.assertEqual(spaced.input, {"model": "claude-sonnet-4-5", "context": True})
        self.assertEqual(spaced.words, ("add", "a", "banner"))
        joined = default_parse_args(["--model=claude-sonnet-4-5"], command)
        self.assertEqual(joined.input, {"model": "claude-sonnet-4-5"})

    def test_an_undeclared_flag_never_swallows_a_positional_word(self) -> None:
        parsed = default_parse_args(["--verbose", "how", "do", "i", "log"])
        self.assertEqual(parsed.input, {"verbose": True})
        self.assertEqual(parsed.words, ("how", "do", "i", "log"))

    def test_boolean_operation_properties_are_switches(self) -> None:
        commands = commands_from_tools(
            {
                "make": {
                    "name": "make",
                    "input_schema": {
                        "properties": {"dry_run": {"type": "boolean"}, "name": {"type": "string"}}
                    },
                }
            }
        )
        self.assertEqual(
            [(param.name, param.takes_value) for param in commands[0].params],
            [("dry-run", False), ("name", True)],
        )
        self.assertEqual(
            commands_from_tools(
                {"how": {"name": "how", "input_schema": {"properties": {"env_file": {}}}}}
            )[0].params[0].name,
            "env-file",
        )

    def test_positional_words_roll_into_the_last_parameter(self) -> None:
        _io_value, printed, errors = _io()
        seen: list[dict[str, Any]] = []

        def handler(context: Any) -> None:
            seen.append(dict(context.input))
            context.log("ran")

        options = CliOptions(
            commands={
                "how": CliCustomCommand(handler=handler, positional=("first", "question"))
            },
            io=_io_value,
        )
        self.assertEqual(run_cli((), options, ["how", "one", "two", "three"]), 0)
        self.assertEqual(seen[0], {"first": "one", "question": "two three"})
        self.assertEqual(printed, ["ran"])
        self.assertEqual(errors, [])


class DispatchTests(unittest.TestCase):
    def test_extension_keeps_the_operation_and_adds_flags(self) -> None:
        io, printed, errors = _io()
        seen: list[dict[str, Any]] = []

        def how(context: Any) -> None:
            seen.append(dict(context.input))
            answer = context.invoke({"question": context.input["question"]})
            context.log(f"spoken: {answer['answer']}")

        options = CliOptions(
            extensions={
                "how": CliExtension(
                    handler=how,
                    params=(CliParameter("context"), CliParameter("agent")),
                    positional=("question",),
                )
            },
            aliases={"howTo": "how", "topics": "how"},
            io=io,
        )
        argv = ["howTo", "how", "do", "i", "configure", "logging", "--context"]
        self.assertEqual(run_controller_cli(DiscoveryApi, argv=argv, options=options), 0)
        self.assertEqual(seen[0]["question"], "how do i configure logging")
        self.assertEqual(printed, ["spoken: how do i configure logging"])
        self.assertEqual(errors, [])

    def test_custom_command_runs_without_a_transport(self) -> None:
        io, printed, errors = _io()
        options = CliOptions(
            commands={
                "do": CliCustomCommand(
                    handler=lambda context: {"task": context.input["task"]},
                    positional=("task",),
                )
            },
            io=io,
        )
        self.assertEqual(run_cli((), options, ["do", "add", "a", "banner"]), 0)
        self.assertEqual(printed, ['{\n  "task": "add a banner"\n}'])
        self.assertEqual(errors, [])

    def test_unknown_words_reach_the_fallback_then_the_engine(self) -> None:
        io, printed, errors = _io()

        def fallback(report: Any, _context: Any) -> bool:
            printed.append(report.words)
            return True

        self.assertEqual(run_cli((), CliOptions(io=io, on_unknown=fallback), ["configure", "x"]), 0)
        self.assertEqual(printed, ["configure x"])
        plain = CliOptions(io=io, commands={"how": CliCustomCommand(handler=lambda context: None)})
        self.assertEqual(run_cli((), plain, ["nowhere"]), 1)
        self.assertIn("nowhere is not an action", errors[-1])
        self.assertIn("how", errors[-1])
        ambiguous = CliOptions(
            io=io,
            commands={
                "runCloneFeed": CliCustomCommand(handler=lambda context: None),
                "run_clone_feed": CliCustomCommand(handler=lambda context: None),
            },
        )
        self.assertEqual(run_cli((), ambiguous, ["run", "clone", "feed"]), 1)
        self.assertIn("Ambiguous command", errors[-1])

    def test_a_word_nothing_claims_is_refused(self) -> None:
        """A bare word the command declares no place for is named instead of dropped."""
        io, _printed, errors = _io()
        seen: list[dict[str, object]] = []
        options = CliOptions(
            io=io,
            commands={
                "read": CliCustomCommand(
                    handler=lambda context: seen.append(dict(context.input)),
                    params=(CliParameter("file", help="the file to read"),),
                )
            },
            title="pyg reader",
        )

        self.assertEqual(run_cli((), options, ["read", "--file=one.txt", "extra"]), 1)

        self.assertEqual(
            errors[-1], "read: extra is not an option or a value here; --help lists the ones it has"
        )
        self.assertEqual(seen, [])

    def test_a_declared_positional_still_takes_its_word(self) -> None:
        """A declared positional consumes the bare word and the command runs."""
        io, _printed, errors = _io()
        seen: list[dict[str, object]] = []
        options = CliOptions(
            io=io,
            commands={
                "read": CliCustomCommand(
                    handler=lambda context: seen.append(dict(context.input)),
                    positional=("file",),
                )
            },
            title="pyg reader",
        )

        self.assertEqual(run_cli((), options, ["read", "one.txt"]), 0)

        self.assertEqual(seen, [{"file": "one.txt"}])
        self.assertEqual(errors, [])

    def test_an_unknown_verb_names_its_command_and_the_verbs_it_has(self) -> None:
        """A mistyped verb says which command it was given to and what that command does."""
        io, _printed, errors = _io()
        options = CliOptions(
            io=io,
            commands={
                "gather": CliCustomCommand(handler=lambda context: None),
                "list": CliCustomCommand(handler=lambda context: None),
                "withdraw": CliCustomCommand(handler=lambda context: None),
            },
            title="pyg evidence",
        )

        self.assertEqual(run_cli((), options, ["nonsense"]), 1)

        self.assertEqual(
            errors[-1], "evidence: nonsense is not an action; use gather, list or withdraw"
        )

    def test_many_verbs_are_counted_and_a_lone_one_is_named(self) -> None:
        """A long verb table is counted, one verb is named, and none points at the help."""
        io, _printed, errors = _io()
        many = CliOptions(
            io=io,
            commands={
                f"verb{index}": CliCustomCommand(handler=lambda context: None)
                for index in range(8)
            },
            title="pyg many",
        )
        lone = CliOptions(
            io=io,
            commands={"only": CliCustomCommand(handler=lambda context: None)},
            title="pyg lonely",
        )
        empty = CliOptions(io=io, title="pyg empty")

        self.assertEqual(run_cli((), many, ["nonsense"]), 1)
        self.assertEqual(
            errors[-1], "many: nonsense is not an action; --help lists the 8 it has"
        )
        self.assertEqual(run_cli((), lone, ["nonsense"]), 1)
        self.assertEqual(errors[-1], "lonely: nonsense is not an action; use only")
        self.assertEqual(run_cli((), empty, ["nonsense"]), 1)
        self.assertEqual(
            errors[-1], "empty: nonsense is not an action; --help lists what it does"
        )

    def test_help_shows_operations_on_their_own_flags_and_words(self) -> None:
        io, printed, errors = _io()
        options = CliOptions(
            extensions={
                "how": CliExtension(
                    handler=lambda context: None,
                    params=(CliParameter("context"),),
                    positional=("question",),
                )
            },
            aliases={"howTo": "how"},
            io=io,
            title="pyg",
        )
        self.assertEqual(run_controller_cli(DiscoveryApi, argv=["--help"], options=options), 0)
        self.assertEqual(printed[0].count("how"), 1)
        self.assertIn("[--context]", printed[0])
        self.assertIn("<question...>", printed[0])
        self.assertEqual(errors, [])
        self.assertIn("Commands:", default_help((), CliOptions()))

    def test_failures_are_one_actionable_line(self) -> None:
        io, printed, errors = _io()

        def explode(_context: Any) -> None:
            raise ValueError("the answer needs a question")

        options = CliOptions(commands={"how": CliCustomCommand(handler=explode)}, io=io)
        self.assertEqual(run_cli((), options, ["how"]), 1)
        self.assertEqual(errors, ["how: the answer needs a question"])
        self.assertEqual(printed, [])

    def test_a_refused_input_names_the_flag_and_no_url(self) -> None:
        io, printed, errors = _io()

        def refuse(_context: Any) -> Any:
            return _RequiredFlag()

        options = CliOptions(commands={"how": CliCustomCommand(handler=refuse)}, io=io)
        self.assertEqual(run_cli((), options, ["how"]), 1)
        self.assertEqual(printed, [])
        self.assertEqual(len(errors), 1)
        self.assertIn("how: ", errors[0])
        self.assertIn("--budget is required", errors[0])
        self.assertNotIn("errors.pydantic.dev", errors[0])
        self.assertNotIn("\n", errors[0])

    def test_an_unexpected_flag_is_named_as_one(self) -> None:
        io, _printed, errors = _io()

        def refuse(_context: Any) -> Any:
            return _NoExtraFields(question="why", no_open=True)

        options = CliOptions(commands={"how": CliCustomCommand(handler=refuse)}, io=io)
        self.assertEqual(run_cli((), options, ["how"]), 1)
        self.assertIn("--no-open is not an option here", errors[0])
        self.assertNotIn("errors.pydantic.dev", errors[0])

    def test_a_flag_the_command_never_declared_is_refused(self) -> None:
        io, printed, errors = _io()

        def handler(context: Any) -> None:
            context.log(str(context.input))

        options = CliOptions(
            commands={
                "how": CliCustomCommand(
                    handler=handler, params=(CliParameter("question", True),)
                )
            },
            io=io,
        )
        self.assertEqual(run_cli((), options, ["how", "--question=why", "--reprot=x"]), 1)
        self.assertEqual(printed, [])
        self.assertIn("--reprot is not an option here", errors[0])
        self.assertEqual(run_cli((), options, ["how", "--question=why"]), 0)

    def test_transport_is_required_only_for_operations(self) -> None:
        io, _printed, errors = _io()
        self.assertEqual(run_cli((CliCommand("how"),), CliOptions(io=io), ["how"]), 1)
        self.assertIn("needs a transport", errors[0])


class FormatTests(unittest.TestCase):
    def test_declared_formats_and_unknown_formats(self) -> None:
        io, printed, errors = _io()
        options = CliOptions(
            commands={"how": CliCustomCommand(handler=lambda context: {"a": 1, "b": 2})},
            io=io,
        )
        for fmt in ("json", "yaml", "human", "table", "csv"):
            self.assertEqual(run_cli((), options, ["how", f"--format={fmt}"]), 0)
        self.assertEqual(printed[0], '{\n  "a": 1,\n  "b": 2\n}')
        self.assertEqual(printed[1], "a: 1\nb: 2")
        self.assertEqual(printed[2], "a: 1\nb: 2")
        self.assertIn("\u2502 a \u2502", printed[3])
        self.assertEqual(printed[4].splitlines(), ["a,b", "1,2"])
        self.assertEqual(run_cli((), options, ["how", "--format=bogus"]), 1)
        self.assertIn("unknown format bogus", errors[0])

    def test_custom_formatter_and_typed_results(self) -> None:
        io, printed, _errors = _io()
        options = CliOptions(
            commands={"how": CliCustomCommand(handler=lambda context: AskInput(question="q"))},
            formatters={"brief": lambda value: f"brief {value.question}"},
            io=io,
        )
        self.assertEqual(run_cli((), options, ["how", "--format=brief"]), 0)
        self.assertEqual(printed, ["brief q"])
        self.assertEqual(run_cli((), options, ["how"]), 0)
        self.assertEqual(printed[-1], '{\n  "question": "q"\n}')


class SourceTests(unittest.TestCase):
    def test_operations_and_specs_describe_the_same_commands(self) -> None:
        commands, call = controller_operations(DiscoveryApi)
        self.assertEqual([command.name for command in commands], ["how"])
        self.assertEqual(commands[0].params, (CliParameter("question"),))
        self.assertEqual(call(commands[0], {"question": "cube"}, None), {"answer": "cube"})
        with self.assertRaises(Exception):
            call(commands[0], {"bogus": True}, None)
        spec = {
            "paths": {
                "/how": {
                    "post": {
                        "operationId": "how",
                        "summary": "Answer",
                        "requestBody": {
                            "content": {
                                "application/json": {
                                    "schema": {
                                        "properties": {"question": {"type": "string"}},
                                        "required": ["question"],
                                    }
                                }
                            }
                        },
                    }
                }
            }
        }
        from_spec = commands_from_spec(spec)
        self.assertEqual(
            from_spec, (CliCommand("how", "Answer", (CliParameter("question", True),)),)
        )
        from_tools = commands_from_tools(
            {"how": {"name": "how", "input_schema": {"properties": {"q": {}}}}}
        )
        self.assertEqual(from_tools, (CliCommand("how", "", (CliParameter("q"),)),))

    def test_a_dashed_flag_reaches_its_snake_case_contract_field(self) -> None:
        parsed = default_parse_args(
            ["--env-file", "x.env"], CliCommand("how", "", (CliParameter("env-file"),))
        )
        self.assertEqual(parsed.input, {"env_file": "x.env"})
        context = CliContext(
            name="how",
            command=CliCommand("how", "", (CliParameter("env-file"),)),
            input={"env_file": "x.env", "context": True},
            argv=(),
            format="human",
            log=print,
            error=print,
        )
        self.assertEqual(context.operation_input(), {"env_file": "x.env"})

    def test_parsed_values_are_the_input_contract(self) -> None:
        parsed = CliParsed(input={"question": "x"}, words=("y",))
        self.assertEqual(parsed.input, {"question": "x"})
        self.assertEqual(parsed.words, ("y",))


if __name__ == "__main__":
    unittest.main()
