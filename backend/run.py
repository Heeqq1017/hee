"""
应用启动脚本

将 backend/ 目录加入 Python 路径后启动 uvicorn，
确保 `from app.xxx import ...` 的导入能正常工作。

启动命令：python run.py
"""

import sys
import os

# 将当前目录（backend/）加入 sys.path，使 app 包可被正确导入
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import uvicorn

if __name__ == "__main__":
    uvicorn.run(
        "app.main:app",
        host="0.0.0.0",
        port=8000,
        reload=True,          # 开发模式：文件变更自动重载
        reload_dirs=["app"],  # 仅监听 app 目录的变更
    )
