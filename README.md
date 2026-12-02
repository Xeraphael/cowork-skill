# Research Orchestrator

**A research collaboration skill for Google Antigravity**

**English** · [简体中文](README.zh-CN.md)

## What it is

Research Orchestrator lets you start a research task from one Antigravity conversation. The Antigravity agent makes a plan and delegates the work through the local Codex CLI. A separate read-only reviewer checks the artifacts and whether the evidence supports the research conclusion. The Antigravity agent decides what to revise and when the task is ready to wrap up.

Enter `/cowork` to start collaborating. You get material findings, decisions that need your input, and the final report in the same conversation. Ordinary messages stay in solo mode.

## How to use

You need **Google Antigravity**, **Python 3.9+**, and a signed-in **Codex CLI** with access to worker and reviewer models.

1. Install the skill in Antigravity's user skills directory.

   ```sh
   mkdir -p "$HOME/.gemini/config/skills"
   git clone https://github.com/Xeraphael/cowork-skill.git "$HOME/.gemini/config/skills/cowork"
   ```

2. Open your research project in the Antigravity desktop app and start a conversation with terminal access. For the CLI, run `agy` from your project directory.
3. Enter `/cowork` followed by your research goal.

   ```text
   /cowork Write a script to summarize the existing experiment results and review whether the method comparison is fair. Do not run additional training.
   ```

   ```text
   /cowork Independently review whether the existing experiments support the claim that the new module improved performance. Keep the project read-only.
   ```

You can add data, budget limits, or deliverable requirements in the same conversation. Add “plan only” to stop after the plan. You can also use `/cowork` in an Antigravity conversation in t3code.

[MIT License](LICENSE)
