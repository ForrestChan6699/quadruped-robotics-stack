# Project: Embodied Quadruped Software Maturity & AI RSI MVP

## 1. 项目背景与目标
本项目面向 **200 人规模的具身机器狗（Quadruped Robot）研发团队**，旨在基于开源仓库 `darshmenon/quadruped-robotics-stack`（Fork 至 `ForrestChan6699/quadruped-robotics-stack`），搭建一套**软件成熟度自动化评估 + 受控 AI 递归自迭代（Bounded AI RSI）**的 MVP Demo。

后续验证跑通后，将把数据源从开源仓库平滑迁移至公司内部系统（GitLab / Jira / 产线 EOL / 真机 Rosbag）。

### MVP 聚焦范围（2 个核心维度）
1. **主维度 — 交付质量与安全门禁**：拦截高风险 PR，降低缺陷逃逸率。
2. **辅助维度 — 仿真与 Sim2Real 验证**：将 Gazebo/真机逃逸故障自动回流为 MuJoCo 极端工况回归用例。

---

## 2. 系统架构（双层 Agent 闭环）

* **第一层：执行与评估层（`eval_and_review.py`）**
  * 触发时机：研发提交 PR（涉及 `training/**`, `intelligence/**`, `ros2/**`）。
  * 核心动作：读取动态规则库审查 Git Diff -> 运行 MuJoCo 极端工况回归集 -> 输出 `maturity_report.json` 并执行 CI 门禁拦截（不达标则 `exit 1`）。
* **第二层：RSI 元优化层（`meta_rsi_optimizer.py`）**
  * 触发时机：仓库新增带有 `sim2real-failure` 标签的 Issue（模拟真机/Gazebo 逃逸故障）。
  * 核心动作：分析故障日志与漏检根因 -> 自动向 `review_rules.md` 追加精准审查规则 -> 自动向 `corner_cases.json` 注入新极端工况 -> 通过 GitHub Actions 自动发起 `[AI-RSI]` PR，由人工（EPG）审批合并（HITL）。

---

## 3. 仓库目录结构

```text
quadruped-robotics-stack/
├── training/envs/
│   ├── go2_mujoco_env.py            # 被测核心代码（奖励函数、物理参数、观测空间）
│   └── make_outdoor_steps_world.py  # Gazebo 户外台阶场景生成器
├── intelligence/perception/
│   └── terrain_estimator.py         # 地形与坡度估计模块
├── .github/workflows/
│   └── maturity_rsi_gate.yml        # GitHub Actions 门禁与 RSI 触发流水线
└── .ai-maturity/                    # 【核心开发目录】
    ├── rules/
    │   └── review_rules.md          # 动态 PR 审查规则库（V1 基线 -> RSI 自进化）
    ├── scenarios/
    │   └── corner_cases.json        # MuJoCo 极端工况回归集（V1 基线 -> RSI 自扩充）
    ├── agents/
    │   ├── eval_and_review.py       # 执行层 Agent（纯 Python 标准库）
    │   └── meta_rsi_optimizer.py    # 元优化层 Agent（纯 Python 标准库）
    └── maturity_report.json         # 运行时生成的成熟度评估报告
    
##4. 环境与大模型接口配置
脚本使用 Python 标准库 urllib.request 直接请求 OpenAI 兼容接口（零第三方依赖），当前对接 DeepSeek：
• GitHub Secrets：
• LLM_API_KEY：DeepSeek API Key
• GitHub Variables：
• LLM_BASE_URL：https://api.deepseek.com/chat/completions（必须包含完整路径）
• LLM_MODEL：deepseek-chat
• GitHub Actions 权限要求：
• Settings -> Actions -> General -> Workflow permissions 需勾选 Allow GitHub Actions to create and approve pull requests。
##5. 硬性开发红线（Codex 必须遵守）
1. 禁止 AI 直接修改业务算法代码：RSI 元优化层只能修改 .ai-maturity/rules/ 和 .ai-maturity/scenarios/ 下的过程资产，严禁自动修改 training/、intelligence/、ros2/ 中的机器人控制代码。
2. 物理安全边界只严不宽：任何 RSI 规则生成与用例更新，严禁放宽物理安全阈值（如 Unitree Go2 最大关节力矩 23.7 N·m、安全倾角上限等）。
3. 保持轻量化与零侵入：MVP 阶段不引入重型数据库或复杂前后端框架，优先使用 JSON/Markdown 产物与 GitHub 原生能力（PR Comment / Actions Summary）。
4. 强制 HITL（人在回路）：所有 RSI 产出的规则与用例变更必须通过独立分支发起 PR，经人工 Approve 后方可合入 main。
6. 当前进度与待办任务（Next Steps for Codex）
已完成
• [x] 完成 MVP 方案定型与目录结构设计
• [x] 编写初版 review_rules.md、corner_cases.json、eval_and_review.py、meta_rsi_optimizer.py
• [x] 编写 .github/workflows/maturity_rsi_gate.yml 并适配 DeepSeek 接口
待继续开发与优化（请 Codex 协助推进）
1. 端到端联调与健壮性加固：
• 为 eval_and_review.py 和 meta_rsi_optimizer.py 增加 LLM 返回非标准 JSON 时的容错解析与重试机制。
• 在 maturity_rsi_gate.yml 中补充自动将 maturity_report.json 格式化为 Markdown 表格并回写到 PR Comment 的步骤。
2. 接入真实/半真实 MuJoCo 校验：
• 将 eval_and_review.py 中 run_sim_regression() 的模拟规则判断，升级为调用仓库内实际的 MuJoCo 环境或参数校验逻辑，支持读取 corner_cases.json 动态注入地形/速度/转向参数。
3. 历史回放验证（Offline Replay）：
• 在 meta_rsi_optimizer.py 提出新规则前，增加离线回放校验脚本：验证新规则能拦截历史故障 Diff，同时对正常 PR 不产生误报。
4. 可视化成熟度看板：
• 基于历次 maturity_report.json 生成一个单页静态 HTML 或 Markdown 趋势图（展示 V1 -> V2 缺陷拦截率与仿真通过率变化），用于内部立项演示。