# cowork

在 t3code 的 Antigravity 对话中输入 `/cowork`，让 Neon 主持一项科研任务。Neon 制订方案，通常派 Sol 实施，再派 Astra 在新的只读会话中独立审核。结果通过本地 Codex CLI 返回 Neon。Neon 决定返工、继续、收尾，或请你决策。

## 安装

需要 Python 3.9+、已登录且可使用 Sol 和 Astra 的 Codex CLI，以及可运行 Gemini 4 Neon 的 Antigravity。运行时仅使用 Python 标准库。安装前可用 `codex login status` 核对登录。

```sh
mkdir -p "$HOME/.gemini/config/skills"
git clone https://github.com/Xeraphael/cowork-skill.git "$HOME/.gemini/config/skills/cowork"
```

如果已有本地开发副本，可以在上面的技能目录建立名为 `cowork` 的符号链接，指向仓库根目录。已有同名技能时，先确认它的来源。重新打开一个 t3code 的 Antigravity 对话，模型选 **Gemini 4 Neon**，将 **Thinking Level** 设为 **High**，然后输入：

```text
/cowork 检查这组实验能否支持“新模块带来了提升”。先核对配置和评测口径，使用现有结果，不增加训练预算。
```

普通请求继续由 Neon 单独处理。已经启动的任务可以自然语言补充条件，收尾后再次使用协作时重新输入 `/cowork`。想只看方案时，在请求中写“先给方案”即可。

## 任务如何流转

- Neon 在当前对话给出研究问题、步骤和验收条件。授权范围内的工作随后直接推进。
- Sol 可以讨论方案、写代码、运行实验或核查材料。Neon 也可以指定 Astra 执行某项工作。工作目录取自当前科研项目或 worktree。
- Astra 另开会话，从原始需求和实际产物核查结果，包括混杂因素、对照是否充分和结论适用范围。有问题时 Neon 将具体发现送回执行者，再次安排复审。
- Neon 在发现足以改变判断的信息时汇报后继续。遇到预算或研究方向等取舍时，带着选项和建议询问你。最终报告在原对话内给出证据和未解决项。

## 调用与权限

技能通过 `scripts/worker.py` 调用本机 `codex exec --json`。讨论与执行会话可按完整 UUID 续聊，审核使用新的 `--ephemeral` 会话。每次派工、续聊及审核都传入 `model_reasoning_effort="high"`。Neon 的推理档位由 t3code 在会话开始时设置。普通 Codex 会话继续使用用户自己的配置。

| 阶段 | 默认模型 | 工作区权限 |
| --- | --- | --- |
| `discuss` | Sol | 只读 |
| `execute` | Sol，可指定 Astra | 工作区可写 |
| `review` | Astra | 只读，独立会话 |

任务从 stdin 传入，最终答复或失败信息以单条 JSON 返回。CLI 的退出码、完成事件和最终消息共同判定一次派工是否成功。模型回复中提到的实验仍需按实际产物核验。worker 以非交互方式运行，超权限事项由 Neon 带回原对话。交接无需在业务项目中写提示词、审核单或进度文件；可恢复会话使用 Codex 自身的会话存储。

协作接口只支持从 Neon 派给 Codex。worker 为子进程关闭应用、插件、内置多代理以及配置中发现的 MCP 服务。工作区沙箱仍允许运行研究代码和本地命令。需要从操作系统层面禁止运行其他代理程序的环境，应使用独立的执行账户或容器，隔离 agy 可执行文件、控制端点和凭证。

## 修改与验证

调整科研判断、汇报时机和角色分工，编辑 [SKILL.md](SKILL.md)。调整模型映射、CLI 参数和结果处理，编辑 [scripts/worker.py](scripts/worker.py)。在仓库中运行离线测试：

```sh
python3 -B -m unittest discover -s tests -v
```

要在自己的 t3code 中复验完整流程，可在一个空测试项目创建以下 `runs.csv`：

```csv
method,train_steps,seed,correct,total
base,100,3,70,100
base,100,7,74,100
new,200,3,78,100
new,200,7,82,100
```

在 Neon 中发起 `/cowork 用 Python 标准库写 summarize.py，计算每种方法的汇总正确率，并审核差异能否归因于方法。只用现有数据。` 在工具调用记录中核对 Sol 的执行和 Astra 的独立审核，运行交付的脚本复核结果。应观察到 72% 和 80%，两组训练步数不同，因此这 8 个百分点不能单独归因于方法。另开普通 Neon 会话提一个科研问题，核对没有 worker 调用。

还可以发起 `/cowork 只复核 runs.csv 是否支持方法提升，直接派 Astra，保持文件不变。` 检查 Neon 是否给出短方案、派发一次只读审核并返回结论，等待和阶段切换应留在 t3 工具记录中。

完整的实施、原会话返工和独立复审链路已在 macOS 上使用 t3code 0.1.13、Antigravity 1.5.21 和 Codex CLI 0.171.0-alpha.13 验证。更新已安装的克隆可使用 `git pull --ff-only`。本项目采用 [MIT 许可证](LICENSE)。
