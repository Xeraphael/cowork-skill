import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import textwrap
import unittest


WORKER = Path(__file__).resolve().parents[1] / "scripts" / "worker.py"
THREAD_ID = "bb3417dc-0112-4787-83b4-46a9f737dfc1"
TASK = "请核对这条需求。\n保留空格和换行。"
ANSWER = "已经核对。"

FAKE_CODEX = textwrap.dedent(
    """\
    #!/usr/bin/env python3
    import json
    import os
    from pathlib import Path
    import sys

    def emit(event):
        print(json.dumps(event, ensure_ascii=False))

    scenario = os.environ["TEST_CODEX_SCENARIO"]
    if "mcp" in sys.argv[1:] and "list" in sys.argv[1:]:
        if scenario == "mcp-unavailable":
            sys.exit(17)
        emit([{"name": "demo", "enabled": True}])
        sys.exit(0)

    call = {
        "args": sys.argv[1:], "cwd": os.getcwd(), "input": sys.stdin.read(),
        "inherited_agy_env": any(name in os.environ for name in ("AGY_TEST_MARKER", "T3CODE_PORT")),
    }
    Path(os.environ["TEST_CODEX_TRACE"]).write_text(json.dumps(call), encoding="utf-8")
    emit({"type": "thread.started", "thread_id": os.environ["TEST_THREAD_ID"]})
    emit({"type": "turn.started"})
    if scenario == "invalid-json":
        print("incomplete event")
        sys.exit(0)
    emit({"type": "item.completed", "item": {
        "id": "item_0", "type": "reasoning", "text": "internal reasoning"
    }})
    emit({"type": "item.completed", "item": {
        "id": "progress", "type": "agent_message", "phase": "commentary", "text": "working"
    }})
    if scenario == "failed":
        emit({"type": "turn.failed", "error": {"message": "simulated turn failure"}})
        sys.exit(0)
    if scenario != "no-answer":
        emit({"type": "item.completed", "item": {
            "id": "item_1", "type": "agent_message", "text": os.environ["TEST_ANSWER"]
        }})
    if scenario != "truncated":
        emit({"type": "turn.completed", "usage": {
            "input_tokens": 12, "cached_input_tokens": 0, "output_tokens": 4
        }})
    if scenario == "nonzero":
        sys.exit(23)
    """
)


class WorkerTest(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        root = Path(temp.name).resolve()
        self.workspace = root / "目标 workspace"
        self.workspace.mkdir()
        home = root / "home"
        home.mkdir()
        self.trace = root / "invocation.json"
        binaries = root / "bin"
        binaries.mkdir()
        fake = binaries / "codex"
        fake.write_text(FAKE_CODEX, encoding="utf-8")
        fake.chmod(0o755)
        self.env = {
            "PATH": os.pathsep.join((str(binaries), str(Path(sys.executable).parent), os.defpath)),
            "HOME": str(home),
            "PYTHONIOENCODING": "utf-8",
            "AGY_TEST_MARKER": "must stay in the parent",
            "T3CODE_PORT": "12345",
            "TEST_CODEX_TRACE": str(self.trace),
            "TEST_THREAD_ID": THREAD_ID,
            "TEST_ANSWER": ANSWER,
        }

    def run_worker(self, stage, *options, scenario="ok"):
        return subprocess.run(
            [sys.executable, str(WORKER), stage, "--workspace", str(self.workspace), *options],
            input=TASK,
            capture_output=True,
            encoding="utf-8",
            env={**self.env, "TEST_CODEX_SCENARIO": scenario},
            cwd=self.workspace.parent,
            timeout=15,
        )

    def assert_call(self, result, stage, model, sandbox):
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        reply = json.loads(result.stdout)
        self.assertIs(reply["ok"], True)
        self.assertEqual(reply["stage"], stage)
        self.assertEqual(reply["model"], model)
        self.assertEqual(reply["effort"], "high")
        self.assertEqual(reply["message"], ANSWER)
        call = json.loads(self.trace.read_text(encoding="utf-8"))
        self.assertEqual(Path(call["cwd"]).resolve(), self.workspace)
        self.assertIn(TASK, call["input"])
        self.assertIs(call["inherited_agy_env"], False)
        args = call["args"]
        self.assertEqual(args[-1], "-")
        self.assertIn("exec", args)
        self.assertIn("--json", args)
        self.assertIn("--skip-git-repo-check", args)
        self.assertEqual(args[args.index("-a") + 1], "never")
        self.assertEqual(args[args.index("-s") + 1], sandbox)
        self.assertEqual(args[args.index("-m") + 1], model)
        self.assertIn('model_reasoning_effort="high"', args)
        self.assertIn("mcp_servers.demo.enabled=false", [a.replace('"', "") for a in args])
        self.assertIn("agents.enabled=false", args)
        self.assertEqual(Path(args[args.index("-C") + 1]).resolve(), self.workspace)
        self.assertEqual(list(self.workspace.iterdir()), [])
        return reply, args

    def test_discuss_is_read_only_and_returns_session(self):
        reply, args = self.assert_call(
            self.run_worker("discuss"), "discuss", "gpt-6.2-sol", "read-only"
        )
        self.assertEqual(reply["thread_id"], THREAD_ID)
        self.assertNotIn("--ephemeral", args)
        self.assertNotIn("resume", args)

    def test_execute_defaults_to_sol_and_accepts_explicit_model(self):
        cases = (((), "sol"), (("--model", "sol"), "sol"), (("--model", "astra"), "astra"))
        for options, model in cases:
            with self.subTest(options=options):
                reply, args = self.assert_call(
                    self.run_worker("execute", *options),
                    "execute", "gpt-6.2-" + model, "workspace-write",
                )
                self.assertEqual(reply["thread_id"], THREAD_ID)
                self.assertNotIn("--ephemeral", args)

    def test_resume_names_exact_session(self):
        for stage, sandbox in (("discuss", "read-only"), ("execute", "workspace-write")):
            with self.subTest(stage=stage):
                reply, args = self.assert_call(
                    self.run_worker(stage, "--model", "sol", "--resume", THREAD_ID),
                    stage, "gpt-6.2-sol", sandbox,
                )
                self.assertEqual(reply["thread_id"], THREAD_ID)
                self.assertIn("resume", args)
                self.assertLess(args.index("-s"), args.index("resume"))
                self.assertLess(args.index("-C"), args.index("resume"))
                self.assertEqual(args[-2:], [THREAD_ID, "-"])
                self.assertNotIn("--last", args)

    def test_review_is_new_read_only_ephemeral_session(self):
        for options in ((), ("--model", "astra")):
            with self.subTest(options=options):
                _, args = self.assert_call(
                    self.run_worker("review", *options), "review", "gpt-6.2-astra", "read-only"
                )
                self.assertIn("--ephemeral", args)
                self.assertNotIn("resume", args)
        self.trace.unlink()
        for options in (("--model", "sol"), ("--resume", THREAD_ID)):
            with self.subTest(rejected=options):
                result = self.run_worker("review", *options)
                self.assertNotEqual(result.returncode, 0)
                self.assertIs(json.loads(result.stdout)["ok"], False)
                self.assertFalse(self.trace.exists())

    def test_resume_rejects_an_unexpected_returned_thread(self):
        result = self.run_worker("execute", "--resume", "ca61d81b-06b0-45ce-9cee-79b13d30464a")
        self.assertNotEqual(result.returncode, 0)
        self.assertIs(json.loads(result.stdout)["ok"], False)

    def test_failures_do_not_look_like_completed_work(self):
        for scenario in ("failed", "truncated", "no-answer", "nonzero", "invalid-json"):
            with self.subTest(scenario=scenario):
                result = self.run_worker("execute", scenario=scenario)
                self.assertNotEqual(result.returncode, 0)
                reply = json.loads(result.stdout)
                self.assertIs(reply["ok"], False)
                self.assertTrue(reply["error"])

    def test_mcp_probe_failure_stops_before_dispatch(self):
        result = self.run_worker("execute", scenario="mcp-unavailable")
        self.assertNotEqual(result.returncode, 0)
        self.assertIs(json.loads(result.stdout)["ok"], False)
        self.assertFalse(self.trace.exists())


if __name__ == "__main__":
    unittest.main()
