"""
Web API 模块

提供RESTful API接口，支持前后端分离部署。
"""

from .app import create_app

__all__ = ["create_app"]
