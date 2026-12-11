#!/usr/bin/env python3
"""Run one bounded Codex CLI turn on behalf of the active Neon conversation."""

import argparse
import json
import os
from pathlib import Path
import re
import shutil
import signal
import subprocess
import sys
import threading
import uuid


MODELS = {"sol": "gpt-6.2-sol", "astra": "gpt-6.2-astra"}
EFFORTS = ("low", "medium", "high")
DEFAULT_EFFORT = {"discuss": "medium", "execute": "medium", "review": "high"}
MAC_CODEX = Path("/Applications/ChatGPT.app/Contents/Resources/codex-cli/CodexCLI.app/Contents/MacOS/codex")
LOCAL_TOOLS = [
    "--disable", "apps", "--disable", "plugins", "--disable", "computer_use",
    "--disable", "browser_use", "--disable", "multi_agent_v2", "-c", "agents.enabled=false",
]
ROLE = (
    "You are a Codex worker called by Neon. Only Neon coordinates the workflow. "
    "Return your findings to Neon in your final message. Do not launch or contact agy, "
    "Antigravity, Neon, another Codex CLI or any other agent, directly or via another tool. "
    "Do not bypass sandbox or approval decisions. Report blockers to Neon. "
)
STAGE_ROLE = {
    "discuss": "Discuss options, trade-offs and acceptance criteria concisely. Do not change files.",
    "execute": "Implement the assigned scope and run only the requested or minimal targeted verification. "
               "Inspect and preserve existing user changes before editing. Do not expand scope, run full "
               "experiments, or wait for long cluster jobs unless explicitly asked. Fix errors and rerun "
               "targeted checks within this turn before returning. Keep your final message concise: "
               "outcome, changed paths, checks actually run, and blockers (write lengthy logs to a file "
               "and cite its path).",
    "review": "Independently examine the actual artifacts against the requested review scope and "
              "research question. Check correctness and whether the evidence supports the claimed "
              "conclusion. Distinguish blocking objections from minor non-blocking notes, and cite "
              "reproducible evidence. Do not request extra experiments unless needed to resolve a "
              "blocking claim. Do not change files.",
}


class WorkerError(Exception):
    pass


def canonical_id(value):
    try:
        normalized = str(uuid.UUID(value))
    except (ValueError, AttributeError, TypeError):
        raise WorkerError("Expected a complete hyphenated Codex thread UUID.") from None
    if normalized != value.lower():
        raise WorkerError("Expected a complete hyphenated Codex thread UUID.")
    return normalized


def disable_configured_servers(binary, workspace, env):
    # An empty mcp_servers table merges with the caller's config and leaves servers enabled.
    # Query the effective local config, including the selected project's settings.
    try:
        result = subprocess.run(
            [binary, "mcp", "list", "--json", *LOCAL_TOOLS], cwd=workspace, env=env,
            stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, stdin=subprocess.DEVNULL,
            timeout=20, check=True,
        )
        servers = json.loads(result.stdout)
    except (subprocess.SubprocessError, ValueError) as exc:
        raise WorkerError("Cannot inspect Codex's configured MCP servers. Check codex mcp list locally.") from exc
    if not isinstance(servers, list):
        raise WorkerError("Unrecognized Codex MCP configuration output.")
    overrides = []
    for server in servers:
        if not isinstance(server, dict):
            raise WorkerError("Unrecognized Codex MCP server entry.")
        if server.get("enabled") is False:
            continue
        name = server.get("name")
        if not isinstance(name, str) or not re.fullmatch(r"[A-Za-z0-9_-]+", name):
            raise WorkerError("Cannot safely address an enabled MCP server in the Codex configuration.")
        overrides.extend(["-c", f"mcp_servers.{name}.enabled=false"])
    return overrides


def diagnose(event):
    # Raw provider/command errors can contain prompts, paths, credentials or request bodies.
    detail = event.get("error", event.get("message", ""))
    if isinstance(detail, dict):
        detail = detail.get("message", "")
    text = detail.lower() if isinstance(detail, str) else ""
    for tokens, message in [
        (("unauthorized", "authentication", "401", "login", "sign in"), "Check Codex CLI authentication."),
        (("429", "rate limit", "quota"), "Codex reported a rate or usage limit."),
        (("model not found", "unsupported model", "does not support", "model is not supported"),
         "Check model access and the requested reasoning effort."),
        (("permission", "sandbox", "approval"), "Codex reported a permission or approval blocker."),
        (("connect", "network", "timeout", "timed out"), "Codex reported a connection failure."),
    ]:
        if any(token in text for token in tokens):
            return message
    return "Codex reported a failed turn."


def send_prompt(pipe, prompt):
    try:
        with pipe:
            pipe.write(prompt.encode("utf-8"))
    except BrokenPipeError:
        pass  # Early CLI failures are reported from the exit code and event stream.


def stop_process(process):
    if process.poll() is not None:
        return
    try:
        if os.name == "posix":
            os.killpg(process.pid, signal.SIGTERM)
        else:
            process.terminate()
        process.wait(timeout=2)
    except subprocess.TimeoutExpired:
        if os.name == "posix":
            os.killpg(process.pid, signal.SIGKILL)
        else:
            process.kill()
        process.wait()
    except ProcessLookupError:
        pass


def run_turn(command, workspace, env, prompt, response, resume_id):
    process = subprocess.Popen(
        command, cwd=workspace, env=env, stdin=subprocess.PIPE, stdout=subprocess.PIPE,
        stderr=subprocess.DEVNULL, start_new_session=(os.name == "posix"),
    )
    try:
        # Codex may start streaming before a large task has finished writing to stdin.
        writer = threading.Thread(target=send_prompt, args=(process.stdin, prompt), daemon=True)
        writer.start()
        complete = False
        final_message = ""
        failure = None
        with process.stdout as events:
            for line in events:
                if not line.strip():
                    continue
                try:
                    event = json.loads(line)
                except ValueError:
                    raise WorkerError("Codex produced an unreadable JSONL event.") from None
                if not isinstance(event, dict):
                    raise WorkerError("Codex produced an invalid JSONL event.")
                kind = event.get("type")
                if kind == "thread.started":
                    thread_id = canonical_id(event.get("thread_id"))
                    if resume_id and resume_id != thread_id:
                        raise WorkerError("Codex resumed a different thread than requested.")
                    response["thread_id"] = thread_id
                elif kind == "item.completed":
                    item = event.get("item")
                    if (isinstance(item, dict) and item.get("type") == "agent_message"
                            and item.get("phase") != "commentary" and isinstance(item.get("text"), str)):
                        final_message = item["text"].strip()
                elif kind in ("turn.failed", "error"):
                    failure = diagnose(event)
                elif kind == "turn.completed":
                    complete = True
        exit_code = process.wait()
        writer.join()
        if failure:
            raise WorkerError(failure)
        if exit_code:
            raise WorkerError(f"Codex exited with status {exit_code}. Inspect CLI configuration and sign-in.")
        if not (complete and final_message and response["thread_id"]):
            raise WorkerError("Codex ended without a complete turn, thread ID and final message.")
        return final_message
    finally:
        stop_process(process)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("stage", choices=STAGE_ROLE)
    parser.add_argument("--workspace", required=True, type=Path)
    parser.add_argument("--model", choices=MODELS)
    parser.add_argument("--effort", choices=EFFORTS)
    parser.add_argument("--resume", metavar="UUID")
    args = parser.parse_args()
    model = MODELS[args.model or ("astra" if args.stage == "review" else "sol")]
    effort = args.effort or DEFAULT_EFFORT[args.stage]
    response = dict(ok=False, stage=args.stage, model=model, effort=effort, thread_id=None)
    try:
        workspace = args.workspace.expanduser().resolve()
        if not workspace.is_dir():
            raise WorkerError("The selected workspace directory does not exist.")
        if args.stage == "review" and args.model not in (None, "astra"):
            raise WorkerError("Independent review uses Astra.")
        if args.stage == "review" and args.resume is not None:
            raise WorkerError("Independent review requires a fresh thread.")
        resume_id = None if args.resume is None else canonical_id(args.resume)
        task = sys.stdin.buffer.read().decode("utf-8").strip()
        if not task:
            raise WorkerError("Provide a nonempty UTF-8 task on stdin.")
        binary = shutil.which("codex")
        if not binary and MAC_CODEX.is_file() and os.access(MAC_CODEX, os.X_OK):
            binary = str(MAC_CODEX)
        if not binary:
            raise WorkerError("Cannot find the Codex CLI in PATH or the macOS ChatGPT app.")
        parent_settings = ("AGY_", "ANTIGRAVITY_", "T3CODE_", "T3_", "GEMINI_")
        env = {k: v for k, v in os.environ.items() if not k.upper().startswith(parent_settings)}
        mcp_overrides = disable_configured_servers(binary, workspace, env)
        sandbox = "workspace-write" if args.stage == "execute" else "read-only"
        command = [binary, "-a", "never", "exec", "-C", str(workspace), "-s", sandbox]
        if resume_id:
            command.append("resume")
        command.extend(["--skip-git-repo-check", "--json", "-m", model, "-c",
                        f'model_reasoning_effort="{effort}"', *LOCAL_TOOLS, *mcp_overrides])
        if args.stage == "review":
            command.append("--ephemeral")
        if resume_id:
            command.append(resume_id)
        command.append("-")
        prompt = ROLE + STAGE_ROLE[args.stage] + "\n\nAssignment from Neon:\n" + task
        response["message"] = run_turn(command, workspace, env, prompt, response, resume_id)
        response["ok"] = True
    except WorkerError as exc:
        response["error"] = str(exc)
    except UnicodeError:
        response["error"] = "The task on stdin must be UTF-8."
    except OSError as exc:
        response["error"] = f"Cannot access the workspace or run the local Codex CLI (OS error {exc.errno})."
    except KeyboardInterrupt:
        response["error"] = "The Codex worker was interrupted."
    sys.stdout.buffer.write((json.dumps(response, ensure_ascii=False) + "\n").encode("utf-8"))
    return 0 if response["ok"] else 1


def interrupt(_signum, _frame):
    raise KeyboardInterrupt


if __name__ == "__main__":
    signal.signal(signal.SIGTERM, interrupt)
    if hasattr(signal, "SIGHUP"):
        signal.signal(signal.SIGHUP, interrupt)
    sys.exit(main())
