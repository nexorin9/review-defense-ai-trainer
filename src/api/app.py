"""
Flask API 应用

提供RESTful API接口，支持前后端分离部署。
"""

import os
from flask import Flask, send_from_directory
from flask_cors import CORS

from .routes import api_bp


def create_app(host: str = "0.0.0.0", port: int = 5000, debug: bool = False):
    """
    创建Flask应用

    Args:
        host: 主机地址
        port: 端口号
        debug: 调试模式

    Returns:
        Flask应用实例
    """
    app = Flask(
        __name__,
        static_folder="../templates",
        static_url_path="",
        template_folder="../templates",
    )

    # 配置
    app.config["JSON_AS_ASCII"] = False
    app.config["JSON_SORT_KEYS"] = False

    # 启用CORS
    CORS(app, resources={r"/api/*": {"origins": "*"}})

    # 注册蓝图
    app.register_blueprint(api_bp)

    # 提供前端页面
    @app.route("/")
    def index():
        """返回前端页面"""
        return send_from_directory("../templates", "index.html")

    @app.route("/favicon.ico")
    def favicon():
        """返回favicon"""
        return send_from_directory("../templates", "favicon.ico")

    return app


def run_server(host: str = "0.0.0.0", port: int = 5000, debug: bool = False):
    """
    运行API服务器

    Args:
        host: 主机地址
        port: 端口号
        debug: 调试模式
    """
    app = create_app(host=host, port=port, debug=debug)
    app.run(host=host, port=port, debug=debug)


if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser(description="评审答辩AI陪练系统 - API服务")
    parser.add_argument("--host", default="0.0.0.0", help="主机地址 (默认: 0.0.0.0)")
    parser.add_argument("--port", type=int, default=5000, help="端口号 (默认: 5000)")
    parser.add_argument("--debug", action="store_true", help="启用调试模式")

    args = parser.parse_args()

    run_server(host=args.host, port=args.port, debug=args.debug)
