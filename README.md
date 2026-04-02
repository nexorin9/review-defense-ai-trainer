# 评审答辩AI陪练系统

模拟评审环境，AI扮演评审专家角色，让医务人员在演练中熟悉问答节奏，减少正式评审时的紧张感。支持CLI和HTML双模式输出。

## 项目简介

本系统旨在为医院等级评审、飞行检查等评审场景提供AI陪练服务。通过模拟评审专家的提问方式，帮助医务人员：

- 熟悉评审问答的节奏和方式
- 了解常见问题的标准回答
- 发现自身回答中的不足
- 在演练中提升应答能力

## 功能特性

- **多场景支持**：支持等级医院评审、知情人访谈、飞检现场检查等多种评审场景
- **分角色陪练**：支持科主任、护士长、医务科主任、检验科主任等不同角色
- **多难度分级**：基础（了解）、应用（理解）、分析（分析）三个难度级别
- **智能追问**：AI评审专家会根据回答质量进行智能追问
- **实时评估**：对回答进行完整性、准确性、条理性、专业性四个维度的评估
- **时间压力模拟**：模拟真实评审中的时间限制，增强临场感
- **对话历史管理**：支持保存、回放和导出评审对话记录

## 项目架构

```
┌─────────────────────────────────────────────────────────────────────┐
│                        评审答辩AI陪练系统                              │
├─────────────────────────────────────────────────────────────────────┤
│                                                                     │
│  ┌─────────────┐    ┌─────────────┐    ┌─────────────┐              │
│  │   CLI模式    │    │   Web模式    │    │   API模式    │              │
│  │ (main.py)   │    │ (web.py)    │    │ (FastAPI)   │              │
│  └──────┬──────┘    └──────┬──────┘    └──────┬──────┘              │
│         │                  │                  │                     │
│         └──────────────────┼──────────────────┘                     │
│                            ▼                                        │
│              ┌─────────────────────────┐                            │
│              │     对话引擎核心         │                            │
│              │  ConversationManager    │                            │
│              │  DialogueGenerator      │                            │
│              │  FollowUpStrategy      │                            │
│              └───────────┬─────────────┘                            │
│                          │                                          │
│         ┌────────────────┼────────────────┐                         │
│         ▼                ▼                ▼                         │
│  ┌─────────────┐  ┌─────────────┐  ┌─────────────┐                 │
│  │   评估系统   │  │  难度适配器  │  │  时间压力   │                 │
│  │ AnswerEval  │  │ Difficulty  │  │  控制器      │                 │
│  │Improvement  │  │ Adapter     │  │TimerCtrl    │                 │
│  └─────────────┘  └─────────────┘  └─────────────┘                 │
│                            │                                        │
│                            ▼                                        │
│              ┌─────────────────────────┐                            │
│              │     LLM 调用层          │                            │
│              │  (OpenAI/Anthropic)     │                            │
│              └─────────────────────────┘                            │
│                                                                     │
│  ┌─────────────────────────────────────────────┐                   │
│  │                  数据层                       │                   │
│  │  ┌──────────┐ ┌──────────┐ ┌──────────┐    │                   │
│  │  │ 知识库   │ │ 历史存储  │ │ 角色定义  │    │                   │
│  │  │(JSON)   │ │ (SQLite) │ │ (JSON)   │    │                   │
│  │  └──────────┘ └──────────┘ └──────────┘    │                   │
│  └─────────────────────────────────────────────┘                   │
└─────────────────────────────────────────────────────────────────────┘
```

**模块说明：**

| 模块 | 路径 | 功能说明 |
|------|------|----------|
| 对话引擎 | `src/engine/` | 核心对话管理、LLM调用、追问策略 |
| 评估系统 | `src/evaluation/` | 四维度评分、改进建议生成 |
| 难度适配 | `src/engine/difficulty_adapter.py` | 根据历史表现动态调整难度 |
| 时间压力 | `src/time_pressure/` | 计时器、倒计时提示、压力评估 |
| 历史管理 | `src/history/` | SQLite存储、查询、回放、导出 |
| 角色定义 | `src/roles/` | 各角色专属问答库 |
| CLI | `src/cli/` | 命令行交互界面 |
| API | `src/api/` | RESTful API服务 |
| 工具 | `src/tools/` | 文档抽取、问答校验、知识库合并 |

## 快速开始

### 安装依赖

```bash
pip install -r requirements.txt
```

### 配置环境

```bash
cp .env.example .env
# 编辑 .env，填入您的 API Key
```

## CLI模式详细使用

### 基本用法

```bash
# 交互式启动（引导选择场景）
python src/cli/main.py

# 快速启动（指定参数）
python src/cli/main.py --scenario 等级评审 --role 科主任 --difficulty 应用

# 查看帮助
python src/cli/main.py --help
```

### 命令行参数

| 参数 | 说明 | 可选值 |
|------|------|--------|
| `--scenario` | 评审场景 | `等级评审`, `飞检` |
| `--role` | 被评审角色 | `科主任`, `护士长`, `医务科主任`, `检验科主任`, `信息科主任`, `院感科主任` |
| `--difficulty` | 难度级别 | `基础`, `应用`, `分析` |
| `--time-pressure` | 启用时间压力模式 | flag |
| `--time-limit` | 单题时间限制（秒） | 整数，默认120 |
| `--rounds` | 对话轮次 | 整数，默认3-5 |
| `--fast` | 快速模式（跳过确认） | flag |

### 时间压力模式

```bash
# 启用时间压力模式
python src/cli/main.py --scenario 等级评审 --role 科主任 --difficulty 应用 --time-pressure

# 自定义每题时间限制
python src/cli/main.py --scenario 飞检 --role 护士长 --time-pressure --time-limit 90

# 总时间限制模式
python src/cli/main.py --scenario 等级评审 --role 科主任 --time-pressure --total-time 600
```

**时间压力等级显示：**
- 🟢 绿色：时间充裕，可从容回答
- 🔵 青色：时间过半，需注意节奏
- 🟡 黄色：时间紧张，加快答题
- 🔴 红色：即将超时，立即回答

### 历史管理命令

```bash
# 查看所有历史记录
python src/cli/main.py --history

# 查看历史统计
python src/cli/main.py --history-stats

# 搜索历史记录
python src/cli/main.py --history-search "等级评审"

# 回放历史对话
python src/cli/main.py --replay <session_id>

# 导出对话记录
python src/cli/main.py --history-export <session_id> --format json

# 删除历史记录
python src/cli/main.py --history-delete <session_id>
```

### 评估报告导出

```bash
# 演练结束后导出JSON格式报告
# 在CLI交互中输入 "导出报告" 或 "export"

# 导出TXT格式
python src/cli/main.py --history-export <session_id> --format txt
```

## Web模式详细使用

### 启动Web服务

```bash
python src/api/web.py
# 访问 http://localhost:5000
```

### Docker部署

```bash
# 使用Docker Compose启动
docker-compose up -d

# 访问 http://localhost:5000
```

### Web界面功能

1. **场景选择**：选择评审类型、角色和难度
2. **对话演练**：与AI评审专家进行多轮对话
3. **实时评估**：每轮回答后显示四维度评分
4. **雷达图展示**：可视化展示各项能力得分
5. **综合报告**：演练结束后生成完整评估报告

### API接口

| 接口 | 方法 | 说明 |
|------|------|------|
| `/api/scenarios` | GET | 获取可用场景列表 |
| `/api/sessions` | POST | 创建新会话 |
| `/api/dialogue` | POST | 发送回答，获取下一问题 |
| `/api/evaluate` | POST | 获取评估报告 |
| `/api/health` | GET | 健康检查 |

**API调用示例：**

```bash
# 创建会话
curl -X POST http://localhost:5000/api/sessions \
  -H "Content-Type: application/json" \
  -d '{"scenario": "等级评审", "role": "科主任", "difficulty": "应用"}'

# 发送回答
curl -X POST http://localhost:5000/api/dialogue \
  -H "Content-Type: application/json" \
  -d '{"session_id": "xxx", "answer": "我们的质量管理制度..."}'

# 获取评估报告
curl -X POST http://localhost:5000/api/evaluate \
  -H "Content-Type: application/json" \
  -d '{"session_id": "xxx"}'
```

## 评审场景与角色

### 场景类型

| 场景 | 说明 | 适用角色 |
|------|------|----------|
| 等级评审 | 医院等级评审全面模拟 | 所有角色 |
| 飞检 | 现场检查和核心制度执行 | 所有角色 |

### 角色问答库

| 角色 | 主要问答方向 |
|------|-------------|
| 科主任 | 科室管理、医疗质量、患者安全、学科建设 |
| 护士长 | 护理管理、院感控制、患者安全、护理质量 |
| 医务科主任 | 医疗质量管理、核心制度、医师管理、法规执行 |
| 检验科主任 | 实验室管理、质量控制、生物安全、设备管理 |
| 信息科主任 | 信息安全、数据治理、系统维护、隐私保护 |
| 院感科主任 | 院感监测、防控措施、抗菌药物管理、培训 |

### 难度级别

| 难度 | 问题类型 | 考察重点 |
|------|----------|----------|
| 基础（了解） | 事实性问题 | 对制度、流程的了解程度 |
| 应用（理解） | 理解性问题 | 对制度的理解和简单应用 |
| 分析（分析） | 分析性问题 | 综合分析、问题解决、决策能力 |

## 示例对话演示

项目提供示例对话数据，展示完整的评审问答流程：

```bash
# 查看示例对话列表
cat data/sample_dialogue.json | python -m json.tool --head 50

# 查看示例评估报告
cat data/sample_report.json | python -m json.tool --head 50
```

**示例对话示例：**

```
【第1轮 - 等级评审 · 科主任 · 应用难度】

评审专家提问：
"请介绍一下本科室在医疗质量持续改进方面的主要做法。"

用户回答：
"我们科室建立了完善的医疗质量管理体系，包括：
1. 每月召开质量分析会，对存在的问题进行讨论
2. 设立了专人对病历质量进行监控
3. 定期组织三基培训
4. 对不良事件进行上报和分析整改"

评估结果：
- 完整性: 7.0（回答了主要做法，但可更系统）
- 准确性: 8.0（做法描述基本准确）
- 条理性: 7.5（列点清晰，但可更结构化）
- 专业性: 7.0（可引用更多规范依据）
- 总分: 7.4

追问问题：
"您提到每月召开质量分析会，请具体说一下最近一次会议讨论的主要内容是什么？有哪些具体的改进措施？"
```

详细说明请参考 [EXAMPLES.md](EXAMPLES.md)。

## 知识库扩展

系统支持从评审标准文档自动抽取问答对：

```bash
# 抽取问答对
python -m src.tools.cli_extractor extract --input 评审标准文档.pdf --output data/custom_qa.json

# 校验问答质量
python -m src.tools.cli_extractor validate --input data/custom_qa.json

# 合并知识库
python -m src.tools.cli_extractor merge --inputs data/grading_review_qa.json data/custom_qa.json --output data/merged_qa.json
```

详细说明请参考 [tools/README.md](tools/README.md)。

## 常见问题FAQ

### Q1: 提示 "API Key 未配置" 错误

**A:** 请确保已正确配置环境变量：

```bash
cp .env.example .env
# 编辑 .env 文件，填入您的 OpenAI API Key
# 对于 Azure OpenAI，请同时配置 AZURE_OPENAI_* 相关变量
```

### Q2: 评估评分较低，如何提高？

**A:** 提高评分的建议：

1. **完整性**：回答时覆盖问题的各个方面，使用"首先...其次...最后"结构
2. **准确性**：引用具体制度、规章、指南作为依据
3. **条理性**：使用编号、分类等结构化表达
4. **专业性**：使用规范的专业术语，避免口语化表达

详见 `data/difficulty_levels.json` 中的评分指南。

### Q3: 如何导出对话记录？

**CLI模式：**
- 演练结束后输入 "导出报告" 或 "export"
- 使用 `--history-export <session_id> --format json/txt` 命令

**Web模式：**
- 演练结束后点击"导出报告"按钮

### Q4: 时间压力模式无法输入中文？

**A:** 如果在时间压力模式下遇到输入问题：

1. 确保终端编码设置为UTF-8
2. 尝试使用 `--time-limit` 参数增加每题时间
3. 检查系统语言设置是否正确

### Q5: Docker部署后API无法访问？

**A:** 请按以下步骤排查：

1. 检查容器是否正常运行：`docker-compose ps`
2. 查看容器日志：`docker-compose logs -f`
3. 确认端口映射：`docker-compose port web 5000`
4. 检查防火墙设置

### Q6: 如何添加自定义问答到知识库？

**A:** 有两种方式：

1. **手动添加**：编辑 `data/grading_review_qa.json` 或 `data/inspection_qa.json`
2. **自动抽取**：使用 `src/tools/` 中的工具从文档自动抽取

详细格式请参考 EXAMPLES.md 中的"扩展示例数据"章节。

### Q7: 支持哪些LLM提供商？

**A:** 当前版本支持：

- OpenAI GPT-4 / GPT-3.5
- Anthropic Claude
- Azure OpenAI Service

可通过 `.env` 配置不同提供商的API Key。

### Q8: 对话历史保存在哪里？

**A:** 默认保存在：

- **SQLite数据库**：`data/review_history.db`
- **CLI历史记录**：`~/.reviewDefenseTrainer/history/`（用户目录下）

可通过 `--db-path` 参数指定自定义路径。

## 目录结构

```
review-defense-ai-trainer/
├── data/                      # 知识库与数据文件
│   ├── grading_review_qa.json    # 等级评审问答库
│   ├── inspection_qa.json        # 飞检问答库
│   ├── difficulty_levels.json     # 难度分级配置
│   ├── sample_dialogue.json       # 示例对话
│   ├── sample_report.json         # 示例报告
│   └── review_history.db          # SQLite历史数据库
├── src/
│   ├── api/                  # Web API服务
│   │   ├── app.py               # Flask应用
│   │   ├── models.py            # API数据模型
│   │   └── routes.py             # API路由
│   ├── cli/                  # CLI交互界面
│   │   ├── main.py               # CLI主入口
│   │   ├── cli_welcome.py       # 欢迎界面
│   │   ├── cli_scenario_selector.py  # 场景选择
│   │   ├── cli_dialogue_loop.py # 对话循环
│   │   └── cli_report_output.py # 报告输出
│   ├── config/               # 配置管理
│   │   ├── review_scenario.py   # 场景配置类
│   │   ├── validators.py        # 配置验证器
│   │   └── loaders.py           # 配置加载器
│   ├── engine/               # 对话引擎核心
│   │   ├── conversation_manager.py   # 对话管理器
│   │   ├── dialogue_generator.py     # 对话生成器
│   │   ├── reviewer_prompt_template.py # Prompt模板
│   │   ├── followup_strategy.py      # 追问策略
│   │   ├── difficulty_adapter.py     # 难度适配器
│   │   ├── question_classifier.py    # 问题分类器
│   │   └── followup_depth_controller.py # 追问深度
│   ├── evaluation/           # 评估系统
│   │   ├── answer_evaluator.py      # 质量评估器
│   │   ├── improvement_generator.py  # 改进建议生成器
│   │   └── score_report_generator.py # 报告生成器
│   ├── history/              # 历史管理
│   │   ├── history_store.py       # 历史存储
│   │   ├── history_query.py        # 历史查询
│   │   ├── dialogue_playback.py   # 对话回放
│   │   └── dialogue_exporter.py   # 对话导出
│   ├── roles/                # 角色定义
│   │   ├── department_director.json    # 科主任
│   │   ├── nurse_manager.json          # 护士长
│   │   ├── medical_affairs_director.json  # 医务科主任
│   │   └── lab_director.json           # 检验科主任
│   ├── time_pressure/        # 时间压力模拟
│   │   ├── timer_controller.py       # 计时器控制器
│   │   ├── time_pressure_notifier.py # 压力通知器
│   │   └── time_pressure_evaluation.py # 压力评估
│   ├── tools/                # 扩展工具
│   │   ├── document_qa_extractor.py  # 文档抽取器
│   │   ├── qa_validator.py           # 问答校验器
│   │   └── knowledge_merger.py       # 知识库合并
│   └── performance/          # 性能优化
│       ├── dialogue_summarizer.py    # 对话摘要
│       ├── response_cache.py         # 响应缓存
│       └── question_preloader.py     # 问题预加载
├── templates/
│   └── index.html            # Web界面模板
├── tools/
│   └── README.md             # 工具使用文档
├── .env.example               # 环境变量示例
├── requirements.txt           # Python依赖
├── Dockerfile                 # Docker配置
├── docker-compose.yml         # Docker Compose配置
└── README.md                  # 本文档
```

## 许可协议

本项目仅供学习和研究使用。

---

## 支持作者

如果您觉得这个项目对您有帮助，欢迎打赏支持！
Wechat:gdgdmp
![Buy Me a Coffee](buymeacoffee.png)

**Buy me a coffee (crypto)**

| 币种 | 地址 |
|------|------|
| BTC | `bc1qc0f5tv577z7yt59tw8sqaq3tey98xehy32frzd` |
| ETH / USDT | `0x3b7b6c47491e4778157f0756102f134d05070704` |
| SOL | `6Xuk373zc6x6XWcAAuqvbWW92zabJdCmN3CSwpsVM6sd` |
