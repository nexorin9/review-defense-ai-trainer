# 评审知识库扩展工具

本目录提供知识库扩展工具，用于从评审标准文档中自动抽取问答对、校验质量和合并知识库。

## 工具列表

### 1. DocumentQAExtractor - 文档问答抽取器

从评审标准文档（txt/md/json格式）中自动抽取结构化问答对。

**功能特性：**
- 支持LLM智能抽取和规则抽取两种模式
- 自动识别问题类别和难度级别
- 智能提取关键词
- 支持批量处理长文档

**使用方法：**

```bash
# 使用LLM抽取（需要配置LLM客户端）
python -m src.tools.cli_extractor extract input.txt -o output.json --stats

# 使用规则抽取（无需LLM）
python -m src.tools.cli_extractor extract input.txt -o output.json --no-llm

# 指定默认类别和难度
python -m src.tools.cli_extractor extract input.txt -o output.json \
    --category "医疗质量" --difficulty "分析"
```

### 2. QAValidator - 问答质量校验器

对问答对进行多维度质量校验，确保符合评审标准要求。

**校验维度：**
- 问题长度和格式（10-200字）
- 回答完整性和结构化程度
- 类别和难度级别规范性
- 关键词覆盖度
- 语义相关性（需要LLM）

**使用方法：**

```bash
# 校验知识库文件
python -m src.tools.cli_extractor validate data/grading_review_qa.json

# 保存详细报告
python -m src.tools.cli_extractor validate data/grading_review_qa.json \
    -o data/validation_report.json --show-issues

# 严格模式
python -m src.tools.cli_extractor validate data/grading_review_qa.json --strict

# 只显示失败的
python -m src.tools.cli_extractor validate data/grading_review_qa.json --filter fail
```

### 3. KnowledgeMerger - 知识库合并工具

合并多个知识库文件，支持自动去重和冲突处理。

**功能特性：**
- 按类别智能合并
- 基于相似度的自动去重
- 多种冲突解决策略
- 合并统计报告

**使用方法：**

```bash
# 合并多个知识库文件
python -m src.tools.cli_extractor merge file1.json file2.json file3.json \
    -o data/merged.json --stats

# 指定冲突解决策略
python -m src.tools.cli_extractor merge file1.json file2.json \
    -o data/merged.json -s keep_longest

# 调整相似度阈值
python -m src.tools.cli_extractor merge file1.json file2.json \
    -o data/merged.json --threshold 0.9
```

**冲突解决策略：**
- `keep_first`: 保留第一个文件的问答对
- `keep_last`: 保留最后一个文件的问答对
- `keep_longest`: 保留回答最详细的
- `keep_shortest`: 保留回答最简洁的

## Python API 使用

### 抽取器

```python
from src.tools.document_qa_extractor import DocumentQAExtractor

extractor = DocumentQAExtractor(
    llm_client=None,  # 可选LLM客户端
    default_category="科室管理",
    default_difficulty="应用",
)

# 从文件抽取
qa_list = extractor.extract_from_file("input.txt", use_llm=False)

# 获取统计信息
stats = extractor.get_extraction_stats(qa_list)
print(f"共抽取 {stats['total']} 组问答对")

# 保存结果
extractor.save_to_file(qa_list, "output.json", format="json")
```

### 校验器

```python
from src.tools.qa_validator import QAValidator

validator = QAValidator(strict_mode=False)

# 校验单个问答对
result = validator.validate({
    "question": "问题内容",
    "answer": "回答内容",
    "category": "科室管理",
    "difficulty": "应用",
    "keywords": ["关键词1", "关键词2"],
})

print(f"质量分: {result.score}/10")
print(f"是否通过: {result.is_valid}")

# 批量校验
results = validator.validate_batch(qa_list)

# 生成报告
report = validator.get_validation_report(results)
print(f"通过率: {report['pass_rate']:.1%}")
```

### 合并器

```python
from src.tools.knowledge_merger import KnowledgeMerger

merger = KnowledgeMerger(
    merge_strategy="keep_first",
    similarity_threshold=0.85,
)

# 合并多个文件
result = merger.merge_files(
    ["file1.json", "file2.json"],
    "merged.json",
)

print(f"合并完成: {result.merged_count} 组")
print(f"去重: {result.duplicate_count} 组")

# 向现有知识库添加新问答对
result = merger.add_to_knowledge_base(
    "existing.json",
    new_qa_list,
)

# 比较两个知识库差异
diff = merger.compare_knowledge_bases("base.json", "new.json")
print(f"新增: {diff['added_count']} 组")
print(f"删除: {diff['removed_count']} 组")
```

## 输出格式

### 抽取器输出 (JSON)

```json
[
  {
    "question": "问题内容",
    "answer": "回答内容",
    "category": "科室管理",
    "difficulty": "应用",
    "keywords": ["关键词1", "关键词2"],
    "confidence": 0.9
  }
]
```

### 校验器报告 (JSON)

```json
{
  "total": 100,
  "passed": 85,
  "failed": 15,
  "pass_rate": 0.85,
  "average_score": 7.5,
  "issue_statistics": {
    "question_length": 5,
    "answer_structure": 8,
    "keywords": 3
  },
  "results": [
    {
      "question": "...",
      "answer": "...",
      "is_valid": true,
      "score": 8.5,
      "issues": [],
      "suggestions": []
    }
  ]
}
```

## 注意事项

1. **LLM集成**：抽取器和校验器的深度功能需要配置LLM客户端
2. **去重阈值**：默认0.85相似度阈值，可根据需求调整
3. **文件编码**：所有文件使用UTF-8编码
4. **数据备份**：合并前建议备份原文件