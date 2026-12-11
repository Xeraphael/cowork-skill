# Cowork Skill

[English](README.md) · **简体中文**

## 是什么

Cowork Skill 让你在一个 Antigravity 对话里推进科研任务。Antigravity 智能体先明确范围、验收标准与验证停止线，再通过本机 Codex CLI 派工，并在验证足以回答当前问题时即交付。涉及科研结论、高风险方法改动或用户明确要求审核时，再启动独立的只读审核会话检查产物与证据；Antigravity 智能体负责例外裁决、返工与收尾。

输入 `/cowork` 开始协作。关键发现、需要你做的决策和最终报告都会回到同一个对话。普通消息由 Antigravity 单独处理。

## 怎么用

需要 **Google Antigravity**、**Python 3.9+**，以及已登录、可使用执行和审核模型的 **Codex CLI**。

1. 将技能安装到 Antigravity 的用户技能目录。

   ```sh
   mkdir -p "$HOME/.gemini/config/skills"
   git clone https://github.com/Xeraphael/cowork-skill.git "$HOME/.gemini/config/skills/cowork"
   ```

2. 在 Antigravity 桌面应用中打开科研项目，发起可以使用终端工具的对话。使用 CLI 时，在科研项目目录运行 `agy`。
3. 输入 `/cowork` 和科研目标。

   ```text
   /cowork 为现有实验编写结果汇总脚本，并审核不同方法的比较是否公平。不追加训练。
   ```

   ```text
   /cowork 请独立审核现有实验是否支持“新模块带来了提升”。只读检查项目。
   ```

可以在同一对话里补充数据、预算或交付要求。只需要方案时，在任务里加上「先给方案」。

[MIT 许可证](LICENSE)
