"""
CLI历史管理模块

提供 --history 和 --replay 命令功能。
"""

import sys
from pathlib import Path

# 添加项目根目录到路径
project_root = Path(__file__).parent.parent.parent
sys.path.insert(0, str(project_root))

from src.history.history_store import DialogueHistoryStore
from src.history.history_query import DialogueHistoryQuery
from src.history.dialogue_playback import DialoguePlayback
from src.history.dialogue_exporter import DialogueExporter


def print_history_list(sessions, show_details=False):
    """
    打印会话列表

    Args:
        sessions: 会话列表
        show_details: 是否显示详细信息
    """
    if not sessions:
        print("\n没有找到对话历史记录。")
        return

    print(f"\n找到 {len(sessions)} 条对话记录:\n")

    for i, session in enumerate(sessions, 1):
        session_id = session.get("session_id", "N/A")
        scenario_type = session.get("scenario_type", "N/A")
        review_role = session.get("review_role", "N/A")
        difficulty = session.get("difficulty", "N/A")
        created_at = session.get("created_at", "N/A")[:19] if session.get("created_at") else "N/A"
        total_rounds = session.get("total_rounds", 0)
        avg_score = session.get("average_score")
        is_completed = "已完成" if session.get("is_completed") else "未完成"

        print(f"{i}. 会话ID: {session_id}")
        print(f"   场景: {scenario_type} | 角色: {review_role} | 难度: {difficulty}")
        print(f"   开始: {created_at} | 轮次: {total_rounds} | {is_completed}")

        if avg_score is not None:
            print(f"   平均分: {avg_score:.1f}/10")

        if show_details:
            print(f"   最大轮次: {session.get('max_rounds', 'N/A')}")
            print(f"   更新: {session.get('updated_at', 'N/A')[:19] if session.get('updated_at') else 'N/A'}")

        print()


def handle_history_list(args):
    """处理 --history list 命令"""
    store = DialogueHistoryStore()
    query = DialogueHistoryQuery(store)

    # 根据参数筛选
    if args.scenario:
        sessions = query.query_by_scenario_type(args.scenario, limit=args.limit)
    elif args.role:
        sessions = query.query_by_role(args.role, limit=args.limit)
    elif args.days:
        sessions = query.query_recent(days=args.days, limit=args.limit)
    elif args.completed:
        sessions = query.query_completed(limit=args.limit)
    elif args.score:
        try:
            min_score, max_score = map(float, args.score.split("-"))
            sessions = query.query_by_score_range(min_score=min_score, max_score=max_score, limit=args.limit)
        except ValueError:
            print("错误: --score 参数格式应为 'min-max'，例如 '7-10'")
            return
    else:
        sessions = store.get_all_sessions(limit=args.limit)

    print_history_list(sessions, show_details=args.verbose)


def handle_history_stats(args):
    """处理 --history stats 命令"""
    store = DialogueHistoryStore()
    query = DialogueHistoryQuery(store)

    stats = query.get_session_statistics()

    print("\n" + "=" * 50)
    print("对话历史统计")
    print("=" * 50)

    print(f"\n总会话数: {stats['total_sessions']}")
    print(f"已完成: {stats['completed_sessions']}")
    print(f"未完成: {stats['incomplete_sessions']}")

    if stats['overall_average_score'] is not None:
        print(f"总体平均分: {stats['overall_average_score']:.1f}/10")
    else:
        print("总体平均分: 暂无")

    print("\n评分分布:")
    dist = stats['score_distribution']
    print(f"  优秀 (9-10分): {dist['excellent']} 次")
    print(f"  良好 (7-8分): {dist['good']} 次")
    print(f"  一般 (5-6分): {dist['average']} 次")
    print(f"  较差 (<5分): {dist['poor']} 次")

    print("\n按场景类型:")
    for scenario, info in stats['by_scenario_type'].items():
        score_str = f"{info['average_score']:.1f}/10" if info['average_score'] else "暂无"
        print(f"  {scenario}: {info['count']}次 | 平均分: {score_str}")

    print("\n按角色:")
    for role, info in stats['by_review_role'].items():
        score_str = f"{info['average_score']:.1f}/10" if info['average_score'] else "暂无"
        print(f"  {role}: {info['count']}次 | 平均分: {score_str}")

    print("\n" + "=" * 50)


def handle_history_search(args):
    """处理 --history search 命令"""
    if not args.keyword:
        print("错误: --search 需要指定关键词")
        return

    store = DialogueHistoryStore()
    query = DialogueHistoryQuery(store)

    results = query.search_by_keyword(args.keyword, limit=args.limit)

    if not results:
        print(f"\n未找到包含 '{args.keyword}' 的对话记录。")
        return

    print(f"\n找到 {len(results)} 条包含 '{args.keyword}' 的对话记录:\n")

    for i, session in enumerate(results, 1):
        print(f"{i}. 会话ID: {session.get('session_id')}")
        print(f"   场景: {session.get('scenario_type')} | 角色: {session.get('review_role')}")
        print(f"   匹配消息数: {len(session.get('matching_messages', []))}")

        # 显示匹配的消息片段
        for msg in session.get("matching_messages", [])[:2]:  # 最多显示2条
            content = msg.get("content", "")[:100]
            role = msg.get("role")
            print(f"   [{role}] {content}...")

        print()


def handle_history_progress(args):
    """处理 --history progress 命令"""
    store = DialogueHistoryStore()
    query = DialogueHistoryQuery(store)

    days = args.days or 30
    role = args.role

    progress = query.get_personal_progress(review_role=role, days=days)

    print("\n" + "=" * 50)
    print(f"进步轨迹 (近{days}天)")
    print("=" * 50)

    if role:
        print(f"筛选角色: {role}")
    else:
        print("所有角色")

    print(f"\n练习次数: {progress['total_sessions']}")
    print(f"平均评分: {progress['average_score']:.1f}/10" if progress['average_score'] else "平均评分: 暂无")
    print(f"趋势: {progress['trend']}")

    if progress['sessions']:
        print("\n练习记录:")
        print("-" * 50)
        for session in progress['sessions'][-15:]:  # 最近15条
            score = session['score']
            cum_avg = session['cumulative_avg']
            date = session['date']
            scenario = session['scenario_type']
            difficulty = session['difficulty']

            print(f"  {date} | {scenario} | {difficulty} | 评分: {score:.1f} | 累计: {cum_avg:.1f}")

    print("\n" + "=" * 50)


def handle_replay(args):
    """处理 --replay 命令"""
    if not args.session_id:
        print("错误: --replay 需要指定会话ID (--session-id)")
        return

    store = DialogueHistoryStore()
    playback = DialoguePlayback(store)

    success = playback.print_replay_to_console(args.session_id)

    if not success:
        print(f"\n错误: 会话 {args.session_id} 不存在或无法加载。")
        print("\n使用 --history list 查看可用会话ID。")


def handle_export(args):
    """处理 --history export 命令"""
    if not args.session_id:
        print("错误: --export 需要指定会话ID (--session-id)")
        return

    store = DialogueHistoryStore()
    exporter = DialogueExporter(store)

    if args.format == "json":
        output_path = exporter.export_session_to_json(args.session_id, args.output)
        if output_path:
            print(f"已导出为JSON: {output_path}")
        else:
            print(f"错误: 会话 {args.session_id} 不存在。")

    elif args.format == "txt":
        output_path = exporter.export_session_to_txt(args.session_id, args.output)
        if output_path:
            print(f"已导出为TXT: {output_path}")
        else:
            print(f"错误: 会话 {args.session_id} 不存在。")


def handle_export_report(args):
    """处理 --history report 命令"""
    store = DialogueHistoryStore()
    exporter = DialogueExporter(store)

    output_path = exporter.export_summary_report(
        output_path=args.output,
        days=args.days or 30,
    )

    if args.output:
        print(f"已导出报告: {output_path}")
    else:
        print(output_path)


def handle_delete(args):
    """处理 --history delete 命令"""
    if not args.session_id:
        print("错误: --delete 需要指定会话ID (--session-id)")
        return

    if not args.force:
        confirm = input(f"确认删除会话 {args.session_id}? (y/N): ")
        if confirm.lower() != "y":
            print("已取消。")
            return

    store = DialogueHistoryStore()
    success = store.delete_session(args.session_id)

    if success:
        print(f"会话 {args.session_id} 已删除。")
    else:
        print(f"错误: 会话 {args.session_id} 不存在。")


def add_history_commands(subparsers):
    """添加 history 子命令"""
    history_parser = subparsers.add_parser(
        "history",
        help="对话历史管理",
        description="管理对话历史记录，包括查看、搜索、导出等",
    )

    history_subparsers = history_parser.add_subparsers(dest="history_command", help="历史命令")

    # history list
    list_parser = history_subparsers.add_parser("list", help="列出对话历史")
    list_parser.add_argument("--scenario", "-s", help="按场景类型筛选 (等级评审/飞检)")
    list_parser.add_argument("--role", "-r", help="按角色筛选 (科主任/护士长等)")
    list_parser.add_argument("--days", "-d", type=int, help="查看最近N天的记录")
    list_parser.add_argument("--completed", "-c", action="store_true", help="仅显示已完成的")
    list_parser.add_argument("--score", help="按评分范围筛选 (如 7-10)")
    list_parser.add_argument("--limit", "-l", type=int, default=20, help="返回数量限制 (默认20)")
    list_parser.add_argument("--verbose", "-v", action="store_true", help="显示详细信息")
    list_parser.set_defaults(func=handle_history_list)

    # history stats
    stats_parser = history_subparsers.add_parser("stats", help="显示统计信息")
    stats_parser.set_defaults(func=handle_history_stats)

    # history search
    search_parser = history_subparsers.add_parser("search", help="搜索对话内容")
    search_parser.add_argument("keyword", help="搜索关键词")
    search_parser.add_argument("--limit", "-l", type=int, default=20, help="返回数量限制 (默认20)")
    search_parser.set_defaults(func=handle_history_search)

    # history progress
    progress_parser = history_subparsers.add_parser("progress", help="显示进步轨迹")
    progress_parser.add_argument("--days", "-d", type=int, help="时间范围天数 (默认30)")
    progress_parser.add_argument("--role", "-r", help="按角色筛选")
    progress_parser.set_defaults(func=handle_history_progress)

    # history export
    export_parser = history_subparsers.add_parser("export", help="导出会话")
    export_parser.add_argument("session_id", help="会话ID")
    export_parser.add_argument("--output", "-o", help="输出文件路径")
    export_parser.add_argument(
        "--format", "-f",
        choices=["json", "txt"],
        default="txt",
        help="导出格式 (默认txt)"
    )
    export_parser.set_defaults(func=handle_export)

    # history report
    report_parser = history_subparsers.add_parser("report", help="导出学习报告")
    report_parser.add_argument("--output", "-o", help="输出文件路径")
    report_parser.add_argument("--days", "-d", type=int, help="统计天数 (默认30)")
    report_parser.set_defaults(func=handle_export_report)

    # history delete
    delete_parser = history_subparsers.add_parser("delete", help="删除会话")
    delete_parser.add_argument("session_id", help="会话ID")
    delete_parser.add_argument("--force", "-f", action="store_true", help="强制删除无需确认")
    delete_parser.set_defaults(func=handle_delete)


def add_replay_command(subparsers):
    """添加 replay 命令"""
    replay_parser = subparsers.add_parser(
        "replay",
        help="回放历史对话",
        description="回放历史对话进行复盘学习",
    )
    replay_parser.add_argument("session_id", help="会话ID")
    replay_parser.set_defaults(func=handle_replay)