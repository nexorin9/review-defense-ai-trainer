#!/usr/bin/env python3
"""
评审答辩AI陪练系统 - Web服务入口

启动Web API服务，支持前后端分离部署。
"""

import os
import sys

# 添加项目根目录到路径
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from src.api.app import create_app, run_server


def main():
    """主函数"""
    import argparse

    parser = argparse.ArgumentParser(description="评审答辩AI陪练系统 - API服务")
    parser.add_argument(
        "--host",
        default="0.0.0.0",
        help="主机地址 (默认: 0.0.0.0)",
    )
    parser.add_argument(
        "--port",
        type=int,
        default=5000,
        help="端口号 (默认: 5000)",
    )
    parser.add_argument(
        "--debug",
        action="store_true",
        help="启用调试模式",
    )

    args = parser.parse_args()

    print("=" * 60)
    print("评审答辩AI陪练系统 - Web API服务")
    print("=" * 60)
    print(f"服务地址: http://{args.host}:{args.port}")
    print(f"API端点: http://{args.host}:{args.port}/api")
    print(f"前端页面: http://{args.host}:{args.port}/")
    print("-" * 60)
    print("可用API端点:")
    print("  GET  /api/scenarios    - 获取可用场景列表")
    print("  POST /api/sessions     - 创建新会话")
    print("  POST /api/dialogue     - 提交回答")
    print("  POST /api/evaluate      - 获取评估报告")
    print("  GET  /api/sessions/<id> - 获取会话状态")
    print("  DELETE /api/sessions/<id> - 删除会话")
    print("  GET  /api/health       - 健康检查")
    print("=" * 60)

    run_server(host=args.host, port=args.port, debug=args.debug)


if __name__ == "__main__":
    main()
