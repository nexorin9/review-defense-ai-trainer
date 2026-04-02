"""
知识库扩展CLI命令

提供命令行接口用于问答抽取、校验和知识库合并。
"""

import argparse
import json
import sys
from pathlib import Path
from typing import Optional, Any

from ..tools.document_qa_extractor import DocumentQAExtractor
from ..tools.qa_validator import QAValidator
from ..tools.knowledge_merger import KnowledgeMerger


def create_extractor_parser(subparsers: Optional[argparse.ArgumentParser] = None) -> argparse.ArgumentParser:
    """创建抽取器命令解析器"""
    if subparsers is None:
        parser = argparse.ArgumentParser(prog="extract")
        parser.description = "从文档中抽取问答对"
    else:
        parser = subparsers.add_parser("extract", help="从文档中抽取问答对")
        parser.description = "从评审标准文档中抽取问答对"

    parser.add_argument(
        "input_file",
        help="输入文件路径（支持txt/md/json格式）",
    )
    parser.add_argument(
        "-o", "--output",
        help="输出文件路径（默认：data/extracted_qa.json）",
        default="data/extracted_qa.json",
    )
    parser.add_argument(
        "-f", "--format",
        choices=["json", "txt"],
        default="json",
        help="输出格式（默认：json）",
    )
    parser.add_argument(
        "--no-llm",
        action="store_true",
        help="禁用LLM抽取（使用规则抽取）",
    )
    parser.add_argument(
        "--category",
        default="科室管理",
        help="默认问题类别（默认：科室管理）",
    )
    parser.add_argument(
        "--difficulty",
        choices=["基础", "应用", "分析"],
        default="应用",
        help="默认难度级别（默认：应用）",
    )
    parser.add_argument(
        "--stats",
        action="store_true",
        help="显示抽取统计信息",
    )

    return parser


def run_extractor(args: argparse.Namespace) -> int:
    """执行抽取命令"""
    try:
        extractor = DocumentQAExtractor(
            llm_client=None,  # 可以在此集成LLM客户端
            default_category=args.category,
            default_difficulty=args.difficulty,
        )

        print(f"正在从 {args.input_file} 抽取问答对...")

        qa_list = extractor.extract_from_file(
            args.input_file,
            use_llm=not args.no_llm,
        )

        if not qa_list:
            print("未抽取到任何问答对")
            return 1

        print(f"成功抽取 {len(qa_list)} 组问答对")

        # 保存结果
        extractor.save_to_file(qa_list, args.output, args.format)
        print(f"结果已保存到 {args.output}")

        # 显示统计信息
        if args.stats:
            stats = extractor.get_extraction_stats(qa_list)
            print("\n=== 抽取统计 ===")
            print(f"总计: {stats['total']} 组")
            print(f"按类别: {stats['by_category']}")
            print(f"按难度: {stats['by_difficulty']}")
            print(f"平均置信度: {stats['avg_confidence']:.2f}")

        return 0

    except FileNotFoundError as e:
        print(f"错误: {e}", file=sys.stderr)
        return 1
    except Exception as e:
        print(f"错误: {e}", file=sys.stderr)
        return 1


def create_validator_parser(subparsers: Optional[argparse.ArgumentParser] = None) -> argparse.ArgumentParser:
    """创建校验器命令解析器"""
    if subparsers is None:
        parser = argparse.ArgumentParser(prog="validate")
        parser.description = "校验问答对质量"
    else:
        parser = subparsers.add_parser("validate", help="校验问答对质量")
        parser.description = "校验问答对质量"

    parser.add_argument(
        "input_file",
        help="输入文件路径（JSON格式）",
    )
    parser.add_argument(
        "-o", "--output",
        help="输出报告路径（默认：data/validation_report.json）",
        default="data/validation_report.json",
    )
    parser.add_argument(
        "--strict",
        action="store_true",
        help="启用严格模式",
    )
    parser.add_argument(
        "--show-issues",
        action="store_true",
        help="显示所有问题详情",
    )
    parser.add_argument(
        "--filter",
        choices=["all", "pass", "fail"],
        default="all",
        help="过滤结果（默认：all）",
    )

    return parser


def run_validator(args: argparse.Namespace) -> int:
    """执行校验命令"""
    try:
        # 读取输入文件
        input_path = Path(args.input_file)
        if not input_path.exists():
            print(f"错误: 文件不存在 {args.input_file}", file=sys.stderr)
            return 1

        data = json.loads(input_path.read_text(encoding="utf-8"))

        # 提取问答对列表
        qa_list = []
        if isinstance(data, dict) and "categories" in data:
            for category_name, category_data in data.get("categories", {}).items():
                for qa in category_data.get("questions", []):
                    qa_copy = qa.copy()
                    qa_copy["category"] = category_name
                    qa_list.append(qa_copy)
        elif isinstance(data, list):
            qa_list = data

        if not qa_list:
            print("未找到可校验的问答对")
            return 1

        print(f"正在校验 {len(qa_list)} 组问答对...")

        # 校验
        validator = QAValidator(strict_mode=args.strict)
        results = validator.validate_batch(qa_list)

        # 过滤
        if args.filter == "pass":
            results = [r for r in results if r.is_valid]
        elif args.filter == "fail":
            results = [r for r in results if not r.is_valid]

        # 生成报告
        report = validator.get_validation_report(results)

        print("\n=== 校验结果 ===")
        print(f"总计: {report['total']} 组")
        print(f"通过: {report['passed']} 组")
        print(f"失败: {report['failed']} 组")
        print(f"通过率: {report['pass_rate']:.1%}")
        print(f"平均分: {report['average_score']:.2f}/10")

        # 保存报告
        report_output = {
            **report,
            "results": [r.to_dict() for r in results],
        }

        output_path = Path(args.output)
        output_path.parent.mkdir(parents=True, exist_ok=True)
        output_path.write_text(
            json.dumps(report_output, ensure_ascii=False, indent=2),
            encoding="utf-8",
        )
        print(f"\n详细报告已保存到 {args.output}")

        # 显示问题详情
        if args.show_issues:
            print("\n=== 问题详情 ===")
            for i, result in enumerate(results, 1):
                if result.issues:
                    print(f"\n[{i}] 问题: {result.question[:50]}...")
                    for issue in result.issues:
                        level_str = "错误" if issue.level.value == "error" else "警告"
                        print(f"  [{level_str}] {issue.message}")

        return 0

    except Exception as e:
        print(f"错误: {e}", file=sys.stderr)
        return 1


def create_merger_parser(subparsers: Optional[argparse.ArgumentParser] = None) -> argparse.ArgumentParser:
    """创建合并器命令解析器"""
    if subparsers is None:
        parser = argparse.ArgumentParser(prog="merge")
        parser.description = "合并知识库文件"
    else:
        parser = parser = subparsers.add_parser("merge", help="合并知识库文件")
        parser.description = "合并多个知识库文件"

    parser.add_argument(
        "input_files",
        nargs="+",
        help="输入文件路径（至少2个）",
    )
    parser.add_argument(
        "-o", "--output",
        help="输出文件路径（默认：data/merged_knowledge_base.json）",
        default="data/merged_knowledge_base.json",
    )
    parser.add_argument(
        "-s", "--strategy",
        choices=["keep_first", "keep_last", "keep_longest", "keep_shortest"],
        default="keep_first",
        help="冲突解决策略（默认：keep_first）",
    )
    parser.add_argument(
        "--threshold",
        type=float,
        default=0.85,
        help="相似度阈值（默认：0.85）",
    )
    parser.add_argument(
        "--stats",
        action="store_true",
        help="显示合并统计信息",
    )

    return parser


def run_merger(args: argparse.Namespace) -> int:
    """执行合并命令"""
    try:
        if len(args.input_files) < 2:
            print("错误: 至少需要2个输入文件", file=sys.stderr)
            return 1

        print(f"正在合并 {len(args.input_files)} 个知识库文件...")

        merger = KnowledgeMerger(
            merge_strategy=args.strategy,
            similarity_threshold=args.threshold,
        )

        result = merger.merge_files(args.input_files, args.output)

        print("\n=== 合并结果 ===")
        print(f"合并后总数: {result.merged_count} 组")
        print(f"去重数量: {result.duplicate_count} 组")
        print(f"冲突解决: {result.conflict_count} 组")
        print(f"输出文件: {result.output_path}")

        if args.stats:
            print("\n=== 统计信息 ===")
            stats = result.statistics
            print(f"按类别: {stats.get('by_category', {})}")
            print(f"按难度: {stats.get('by_difficulty', {})}")

        return 0

    except Exception as e:
        print(f"错误: {e}", file=sys.stderr)
        return 1


def create_tools_parser() -> argparse.ArgumentParser:
    """创建工具主命令解析器"""
    parser = argparse.ArgumentParser(
        prog="tools",
        description="评审知识库扩展工具",
    )

    subparsers = parser.add_subparsers(
        title="子命令",
        dest="tool_command",
        help="可用工具",
    )

    create_extractor_parser(subparsers)
    create_validator_parser(subparsers)
    create_merger_parser(subparsers)

    return parser


def run_tools(args: argparse.Namespace) -> int:
    """执行工具命令"""
    if args.tool_command == "extract":
        return run_extractor(args)
    elif args.tool_command == "validate":
        return run_validator(args)
    elif args.tool_command == "merge":
        return run_merger(args)
    else:
        print("未知命令，请使用 --help 查看帮助", file=sys.stderr)
        return 1


# 独立运行入口
if __name__ == "__main__":
    parser = create_tools_parser()
    args = parser.parse_args()
    sys.exit(run_tools(args))