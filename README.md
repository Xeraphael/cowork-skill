# cowork

**面向 Google Antigravity 的科研协作技能**

**简体中文** · [English](README.en.md)

## 是什么

在 Antigravity 输入 `/cowork`，由 **Gemini 4 Neon** 主持一次科研任务。Neon 先给出方案，再通过本机 Codex CLI 派工。默认由 **Sol** 执行，**Astra** 在独立的只读会话中检查实际产物，以及证据能否支持科研结论。Neon 根据审核安排返工或收尾。

你始终在原对话里和 Neon 交流。Neon 在有实质发现、需要你决策或任务完成时汇报。普通消息由 Neon 单独处理。

## 怎么用

需要 **Google Antigravity**、**Python 3.9+** 和已登录的 **Codex CLI**。你的账号需能使用 Gemini 4 Neon、GPT-6.2-Sol 和 GPT-6.2-Astra。

1. 将技能安装到 Antigravity 的用户技能目录。

   ```sh
   mkdir -p "$HOME/.gemini/config/skills"
   git clone https://github.com/Xeraphael/cowork-skill.git "$HOME/.gemini/config/skills/cowork"
   ```

2. 在 Antigravity 桌面应用中打开科研项目，新建对话，选择 **Gemini 4 Neon**，将推理档位设为 **High**。用 Antigravity CLI 时，在科研项目目录运行 `agy --model gemini-4-neon --effort high`。
3. 输入 `/cowork` 和科研目标。技能自动将 Sol 和 Astra 的推理档位设为 `high`。

   ```text
   /cowork 为现有实验编写结果汇总脚本，并审核不同方法的比较是否公平。不追加训练。
   ```

   ```text
   /cowork 请 Astra 只读审核现有实验是否支持“新模块带来了提升”。
   ```

可以在同一对话里补充数据、预算或交付要求。只需要 Neon 给方案时，在任务里加上「先给方案」。通过 t3code 使用 Antigravity 时，也可在 Neon 对话里输入 `/cowork`。

[MIT 许可证](LICENSE)
