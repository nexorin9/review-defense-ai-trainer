"""
CLI报告输出模块

格式化输出评分报告。
"""

from typing import Optional
from ..evaluation.score_report_generator import ScoreReport, ScoreReportGenerator
from .cli_welcome import CLIWelcome


class CLIReportOutput:
    """CLI评分报告输出器"""

    @classmethod
    def output_report(cls, report: ScoreReport, detailed: bool = True) -> None:
        """
        输出评分报告到控制台

        Args:
            report: 评分报告
            detailed: 是否输出详细信息
        """
        # 使用ScoreReportGenerator的文本格式化
        generator = ScoreReportGenerator()
        text_report = generator.format_report_as_text(report)
        print(text_report)

    @classmethod
    def output_summary(cls, report: ScoreReport) -> None:
        """
        输出简洁摘要

        Args:
            report: 评分报告
        """
        print("\n" + "=" * 50)
        print("评审演练摘要")
        print("=" * 50)
        print(f"评审类型：{report.scenario_type}")
        print(f"被评审角色：{report.review_role}")
        print(f"问答轮次：{report.total_rounds}轮")
        print()

        # 评分条形图
        score_bar = "█" * int(report.overall_score) + "░" * (10 - int(report.overall_score))
        print(f"综合评分：[{score_bar}] {report.overall_score}/10")
        print(f"评级：{report.overall_level.value}")
        print()
        print(report.overall_comment)
        print()

        # 维度得分
        dim_names = {
            "completeness": "完整性",
            "accuracy": "准确性",
            "organization": "条理性",
            "professionalism": "专业性",
        }

        print("各维度得分：")
        for dim_key, score in report.dimension_averages.items():
            dim_name = dim_names.get(dim_key, dim_key)
            bar = "█" * int(score) + "░" * (10 - int(score))
            print(f"  {dim_name}：[{bar}] {score}")
        print()

        # 亮点和不足
        if report.strengths:
            print("亮点：")
            for i, s in enumerate(report.strengths, 1):
                print(f"  {i}. {s}")
            print()

        if report.weaknesses:
            print("不足：")
            for i, w in enumerate(report.weaknesses, 1):
                print(f"  {i}. {w}")
            print()

        print("=" * 50)

    @classmethod
    def output_detailed_report(cls, report: ScoreReport) -> None:
        """
        输出详细报告（含每轮详情）

        Args:
            report: 评分报告
        """
        cls.output_summary(report)

        # 每轮详情
        print("\n" + "-" * 50)
        print("各轮次详情")
        print("-" * 50)

        for rs in report.round_scores:
            print(f"\n【第 {rs.round_number} 轮】")
            print(f"问题：{rs.question_preview}")
            print(f"回答：{rs.answer_preview}")
            print(f"得分：{rs.evaluation.overall_score}/10 ({rs.evaluation.overall_level.value})")
            print(f"评语：{rs.evaluation.overall_comment}")

            if rs.evaluation.strengths:
                print(f"亮点：{', '.join(rs.evaluation.strengths)}")
            if rs.evaluation.weaknesses:
                print(f"不足：{', '.join(rs.evaluation.weaknesses)}")

        # 改进建议
        if report.improvement_suggestions:
            print("\n" + "-" * 50)
            print("改进建议")
            print("-" * 50)

            for i, suggestion in enumerate(report.improvement_suggestions, 1):
                priority_stars = "⭐" * suggestion.get("priority", 1)
                print(f"\n{i}. {suggestion.get('title', '')} {priority_stars}")
                print(f"   {suggestion.get('description', '')}")
                actions = suggestion.get('actions', [])
                if actions:
                    print("   具体措施：")
                    for j, action in enumerate(actions, 1):
                        print(f"     {j}. {action}")

        # 练习计划
        if report.practice_plan:
            print("\n" + "-" * 50)
            print("推荐练习计划")
            print("-" * 50)
            print(f"建议练习时长：{report.practice_plan.get('suggested_duration', 'N/A')}")
            print(f"建议重点：{report.practice_plan.get('focus_areas', 'N/A')}")

            practice_exercises = report.practice_plan.get('practice_exercises', [])
            if practice_exercises:
                print("\n推荐练习：")
                for i, exercise in enumerate(practice_exercises, 1):
                    print(f"  {i}. {exercise}")

        print("\n" + "=" * 50)

    @classmethod
    def output_json_report(cls, report: ScoreReport) -> str:
        """
        输出JSON格式报告

        Args:
            report: 评分报告

        Returns:
            JSON字符串
        """
        return report.to_json()

    @classmethod
    def save_report_prompt(cls, report: ScoreReport) -> None:
        """
        提示用户是否保存报告

        Args:
            report: 评分报告
        """
        print("\n是否保存详细报告？")
        print("  1. 保存为文本文件 (.txt)")
        print("  2. 保存为JSON文件 (.json)")
        print("  3. 不保存")

        try:
            choice = input("\n请选择 (1-3): ").strip()
            if choice == "1":
                filename = cls._save_as_text(report)
                print(f"报告已保存至：{filename}")
            elif choice == "2":
                filename = cls._save_as_json(report)
                print(f"报告已保存至：{filename}")
            elif choice == "3":
                print("报告未保存。")
            else:
                print("无效选择，报告未保存。")
        except (KeyboardInterrupt, EOFError):
            print("\n操作取消。")

    @classmethod
    def _save_as_text(cls, report: ScoreReport) -> str:
        """
        保存为文本文件

        Args:
            report: 评分报告

        Returns:
            保存的文件名
        """
        from datetime import datetime
        import json

        generator = ScoreReportGenerator()
        text_content = generator.format_report_as_text(report)

        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        filename = f"review_report_{timestamp}.txt"

        with open(filename, "w", encoding="utf-8") as f:
            f.write(text_content)

        return filename

    @classmethod
    def _save_as_json(cls, report: ScoreReport) -> str:
        """
        保存为JSON文件

        Args:
            report: 评分报告

        Returns:
            保存的文件名
        """
        from datetime import datetime

        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        filename = f"review_report_{timestamp}.json"

        with open(filename, "w", encoding="utf-8") as f:
            f.write(report.to_json())

        return filename

    @classmethod
    def show_next_steps(cls, report: ScoreReport) -> None:
        """
        显示后续建议

        Args:
            report: 评分报告
        """
        print("\n" + "=" * 50)
        print("后续建议")
        print("=" * 50)

        if report.overall_score >= 8:
            print("\n您的表现非常出色！")
            print("建议：")
            print("  1. 继续保持，熟悉更多场景")
            print("  2. 挑战更高难度级别")
            print("  3. 尝试不同的角色演练")
        elif report.overall_score >= 6:
            print("\n您的表现良好，还有提升空间。")
            print("建议：")
            print("  1. 针对薄弱维度加强练习")
            print("  2. 复习相关评审标准")
            print("  3. 再次尝试本场景演练")
        else:
            print("\n建议您系统复习后再继续练习。")
            print("建议：")
            print("  1. 复习评审标准和工作流程")
            print("  2. 从基础难度开始")
            print("  3. 熟悉本科室核心制度")

        print("\n再次感谢使用评审答辩AI陪练系统！")
        print("=" * 50)