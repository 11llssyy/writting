"""WSGI 入口：供 gunicorn 等服务器加载（兼容不支持 --factory 的旧版 gunicorn）。"""
from app import create_app

app = create_app()
