# 示例数据使用说明

本文档说明示例数据的用途和使用方法。

## 文件说明

本项目提供两组示例数据，用于演示系统功能和培训场景。

### 1. sample_dialogue.json - 示例对话

包含 3 轮完整的评审问答对话，涵盖不同场景和角色：

| 示例 | 场景 | 角色 | 难度 | 总分 |
|------|------|------|------|------|
| sample_001 | 等级评审 | 科主任 | 应用 | 7.5 |
| sample_002 | 飞检 | 护士长 | 应用 | 6.8 |
| sample_003 | 等级评审 | 医务科主任 | 分析 | 8.2 |

**数据结构：**

```json
{
  "scenario_id": "sample_001",
  "scenario_type": "等级评审",
  "role": "科主任",
  "difficulty": "应用",
  "total_rounds": 3,
  "session_info": {
    "date": "2024-03-15",
    "duration_minutes": 25,
    "overall_score": 7.5
  },
  "dialogue_rounds": [
    {
      "round": 1,
      "question_id": "grade_dept_001",
      "reviewer_question": "评审专家提问内容",
      "user_answer": "用户回答内容",
      "evaluation": {
        "completeness": 7.0,
        "accuracy": 8.0,
        "organization": 7.5,
        "professionalism": 7.0,
        "total_score": 7.4,
        "comment": "评估意见"
      },
      "followup_question": "追问问题（最后一轮为null）"
    }
  ]
}
```

**示例对话内容（sample_001）：**

**第1轮 - 等级评审 · 科主任 · 应用难度**

评审专家提问：
> "请介绍一下本科室在医疗质量持续改进方面的主要做法。"

用户回答：
> "我们科室建立了完善的医疗质量管理体系，包括：
> 1. 每月召开质量分析会，对存在的问题进行讨论
> 2. 设立了专人对病历质量进行监控
> 3. 定期组织三基培训
> 4. 对不良事件进行上报和分析整改"

评估结果：
- 完整性: 7.0（回答了主要做法，但可更系统）
- 准确性: 8.0（做法描述基本准确）
- 条理性: 7.5（列点清晰，但可更结构化）
- 专业性: 7.0（可引用更多规范依据）
- 总分: 7.4

追问问题：
> "您提到每月召开质量分析会，请具体说一下最近一次会议讨论的主要内容是什么？有哪些具体的改进措施？"

**第2轮 - 等级评审 · 科主任 · 应用难度**

评审专家提问：
> "您提到每月召开质量分析会，请具体说一下最近一次会议讨论的主要内容是什么？有哪些具体的改进措施？"

用户回答：
> "最近一次质量分析会主要讨论了一例术后并发症的案例。我们分析了并发症发生的原因，包括手术时机选择和术后管理方面的不足。会议制定了三项改进措施：一是加强术前评估，二是规范术后观察流程，三是完善危急值报告机制。目前这些措施已实施一个月。"

评估结果：
- 完整性: 8.0（包含了事件描述、原因分析、改进措施）
- 准确性: 8.5（分析较为客观准确）
- 条理性: 8.5（按时间线清晰叙述）
- 专业性: 8.0（使用了专业术语）
- 总分: 8.3

追问问题：
> "这些改进措施实施一个月以来，效果如何评估？有无数据支撑？"

**第3轮 - 等级评审 · 科主任 · 分析难度**

评审专家提问：
> "这些改进措施实施一个月以来，效果如何评估？有无数据支撑？"

用户回答：
> "我们建立了效果评估机制，主要通过三个维度进行评估：一是术后并发症发生率对比，实施前后分别为1.8%和1.2%；二是术后平均住院日，从9.5天缩短至8.8天；三是患者满意度，从92%提升至95%。不过，由于观察时间较短，样本量还不够大，我们会继续跟踪三个月后再做全面评估。"

评估结果：
- 完整性: 9.0（完整回答了评估方法和数据）
- 准确性: 8.5（数据客观准确）
- 条理性: 9.0（评估维度清晰，数据对比明确）
- 专业性: 8.5（规范的数据呈现方式）
- 总分: 8.8

追问问题: null（最后一轮）

### 2. sample_report.json - 示例评估报告

包含 2 份完整的评估报告模板：

| 示例 | 角色 | 总分 | 等级 |
|------|------|------|------|
| report_sample_001 | 科主任 | 7.5 | 良好 |
| report_sample_002 | 护士长 | 6.8 | 合格 |

**报告结构：**

```json
{
  "session_info": {
    "session_id": "session_xxx",
    "scenario_type": "等级评审",
    "review_role": "科主任",
    "difficulty": "应用",
    "date": "2024-03-15",
    "duration_minutes": 25,
    "total_rounds": 3
  },
  "overall_evaluation": {
    "completeness": 8.0,
    "accuracy": 8.2,
    "organization": 8.3,
    "professionalism": 8.0,
    "total_score": 8.1
  },
  "radar_scores": {
    "labels": ["完整性", "准确性", "条理性", "专业性"],
    "datasets": [
      {"label": "得分", "data": [8.0, 8.2, 8.3, 8.0]}
    ]
  },
  "strengths": [
    "回答内容较为完整，覆盖了问题的主要方面",
    "能够结合实际案例进行分析",
    "条理性较强，结构清晰"
  ],
  "areas_for_improvement": [
    "部分回答可更深入地引用制度依据",
    "专业术语使用可更规范",
    "数据支撑可更具体"
  ],
  "improvement_suggestions": [
    {
      "priority": "高",
      "suggestion": "建议进一步学习《医疗质量管理办法》等规范性文件，在回答中适当引用"
    },
    {
      "priority": "中",
      "suggestion": "加强数据收集意识，用具体数据支撑观点"
    }
  ],
  "practice_recommendations": "建议继续进行模拟演练，重点加强分析类问题的应答能力"
}
```

## 使用场景

### 1. 功能演示

示例数据可用于向新用户演示系统功能：

```bash
# 查看示例对话格式
python -c "import json; print(json.dumps(json.load(open('data/sample_dialogue.json')), indent=2, ensure_ascii=False))"

# 查看示例报告格式
python -c "import json; print(json.dumps(json.load(open('data/sample_report.json')), indent=2, ensure_ascii=False))"
```

### 2. 培训学习

用户可通过学习示例对话了解：

- 评审问题的常见问法
- 标准回答的结构和要点
- 如何应对评审专家的追问
- 各难度级别的回答深度差异

**学习建议：**

1. **先看示例再练习**：先阅读示例对话，了解评审节奏
2. **对比评分找差距**：将自己的回答与示例对比
3. **模仿优秀回答**：学习高分回答的结构和表达方式

### 3. 测试验证

开发者在测试系统功能时，可使用示例数据进行验证：

```python
# 加载示例对话
import json
with open('data/sample_dialogue.json', 'r', encoding='utf-8') as f:
    dialogues = json.load(f)

# 使用第一个示例场景
sample = dialogues['scenarios'][0]
print(f"场景: {sample['scenario_type']}")
print(f"角色: {sample['role']}")
print(f"难度: {sample['difficulty']}")
```

### 4. 回放学习

CLI 模式下支持对话回放功能：

```bash
# 回放示例对话（需系统支持历史回放）
python src/cli/main.py --replay session_20240315_001

# 导出示例对话为TXT格式
python src/cli/main.py --history-export sample_001 --format txt
```

## 评分标准详解

系统采用四维度评分：

| 维度 | 说明 | 分值范围 | 评分要点 |
|------|------|----------|----------|
| 完整性 | 回答内容是否完整覆盖问题要点 | 1-10 | 是否回答了问题的各个方面 |
| 准确性 | 回答内容是否准确无误 | 1-10 | 事实、数据、制度引用是否正确 |
| 条理性 | 回答是否有清晰的逻辑结构 | 1-10 | 结构是否清晰，逻辑是否连贯 |
| 专业性 | 是否使用规范的专业术语 | 1-10 | 术语使用是否规范准确 |

### 各难度级别的评分重点

| 难度 | 完整性权重 | 准确性权重 | 条理性权重 | 专业性权重 |
|------|-----------|-----------|-----------|-----------|
| 基础 | 35% | 30% | 20% | 15% |
| 应用 | 30% | 30% | 20% | 20% |
| 分析 | 25% | 25% | 20% | 30% |

### 等级划分

| 总分区间 | 等级 | 说明 |
|----------|------|------|
| 9-10 | 优秀 | 全面、准确、专业，可作为标准回答参考 |
| 8-9 | 良好 | 较为全面，有少量不足需改进 |
| 7-8 | 中等 | 覆盖主要方面，但有明显改进空间 |
| 6-7 | 合格 | 基本回答了问题，但不够深入 |
| <6 | 需加强 | 未能有效回答问题，需要加强学习 |

## 扩展示例数据

如需添加更多示例数据，可参考以下格式：

```json
{
  "scenario_id": "your_custom_id",
  "scenario_type": "等级评审",
  "role": "科主任",
  "difficulty": "应用",
  "total_rounds": 3,
  "session_info": {
    "date": "YYYY-MM-DD",
    "duration_minutes": XX,
    "overall_score": X.X
  },
  "dialogue_rounds": [
    {
      "round": 1,
      "question_id": "自定义问题ID",
      "reviewer_question": "评审专家提问内容",
      "user_answer": "用户回答内容",
      "evaluation": {
        "completeness": X,
        "accuracy": X,
        "organization": X,
        "professionalism": X,
        "total_score": X.X,
        "comment": "评估意见"
      },
      "followup_question": "追问问题（最后一轮为null）"
    }
  ]
}
```

**添加新示例的步骤：**

1. 编辑 `data/sample_dialogue.json`
2. 在 `scenarios` 数组中添加新的场景对象
3. 确保 JSON 格式正确
4. 测试验证：`python -c "import json; json.load(open('data/sample_dialogue.json'))"`

## 注意事项

1. 示例数据仅供演示和培训使用，不构成真实评审标准答案
2. 示例回答为优秀回答的示范，实际评审回答可能有所不同
3. 建议结合本单位实际情况调整和补充示例数据
4. 示例数据会随系统更新而更新，请使用最新版本
5. 评分标准仅供参考，实际评审以官方标准为准
