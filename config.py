"""全局配置。可通过环境变量覆盖 BASE_URL，便于多环境切换。"""
import os

# 靶场地址：本地 petstore mock API
BASE_URL = os.getenv("BASE_URL", "http://127.0.0.1:8090")

# 统一超时（秒）
TIMEOUT = 10
