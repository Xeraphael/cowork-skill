# cowork

**A research collaboration skill for Google Antigravity**

[简体中文](README.md) · **English**

## What it is

Type `/cowork` in Antigravity to start a research task led by **Gemini 4 Neon**. Neon proposes a plan and delegates through the local Codex CLI. By default, **Sol** carries out the work and **Astra** reviews the actual artifacts in a separate, read-only session, checking whether the evidence supports the research conclusion. Neon decides whether to send the work back for revision or wrap up.

You work with Neon in the original conversation. Neon reports material findings, asks for decisions when needed, and delivers the final result. For ordinary messages, Neon works on its own.

## How to use

You need **Google Antigravity**, **Python 3.9+**, and a signed-in **Codex CLI**. Your accounts need access to Gemini 4 Neon, GPT-6.2-Sol, and GPT-6.2-Astra.

1. Install the skill in Antigravity's user skills directory.

   ```sh
   mkdir -p "$HOME/.gemini/config/skills"
   git clone https://github.com/Xeraphael/cowork-skill.git "$HOME/.gemini/config/skills/cowork"
   ```

2. Open your research project in the Antigravity desktop app, start a new conversation, select **Gemini 4 Neon**, and set its thinking level to **High**. To use the Antigravity CLI, run `agy --model gemini-4-neon --effort high` from your project directory.
3. Enter `/cowork` followed by your research goal. The skill sets Sol and Astra's reasoning effort to `high`.

   ```text
   /cowork Write a script to summarize the existing experiment results and review whether the method comparison is fair. Do not run additional training.
   ```

   ```text
   /cowork Ask Astra for a read-only review of whether the existing experiments support the claim that the new module improved performance.
   ```

You can add data, budget limits, or deliverable requirements in the same conversation. Add “plan only” to ask Neon for a plan. If you use Antigravity through t3code, enter `/cowork` in your Neon conversation there.

[MIT License](LICENSE)
