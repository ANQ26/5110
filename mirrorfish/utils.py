"""
工具模块
提供日志、序列化等通用功能
"""

import logging
import sys
from typing import Optional
from pathlib import Path
import json


_logger_instance: Optional[logging.Logger] = None


def get_logger(name: str = "mirrorfish") -> logging.Logger:
    """获取日志记录器"""
    global _logger_instance
    
    if _logger_instance is not None:
        return _logger_instance
    
    logger = logging.getLogger(name)
    logger.setLevel(logging.INFO)
    
    handler = logging.StreamHandler(sys.stdout)
    handler.setLevel(logging.INFO)
    
    formatter = logging.Formatter(
        '%(asctime)s - %(name)s - %(levelname)s - %(message)s',
        datefmt='%Y-%m-%d %H:%M:%S'
    )
    handler.setFormatter(formatter)
    
    logger.addHandler(handler)
    logger.propagate = False
    
    _logger_instance = logger
    return logger


def set_log_level(level: str):
    """设置日志级别"""
    logger = get_logger()
    level_map = {
        'DEBUG': logging.DEBUG,
        'INFO': logging.INFO,
        'WARNING': logging.WARNING,
        'ERROR': logging.ERROR,
        'CRITICAL': logging.CRITICAL
    }
    logger.setLevel(level_map.get(level.upper(), logging.INFO))


def save_to_json(data: dict, filepath: str, indent: int = 2):
    """保存数据到JSON文件"""
    path = Path(filepath)
    path.parent.mkdir(parents=True, exist_ok=True)
    
    with open(path, 'w', encoding='utf-8') as f:
        json.dump(data, f, ensure_ascii=False, indent=indent, default=str)


def load_from_json(filepath: str) -> dict:
    """从JSON文件加载数据"""
    path = Path(filepath)
    
    if not path.exists():
        raise FileNotFoundError(f"文件不存在: {filepath}")
    
    with open(path, 'r', encoding='utf-8') as f:
        return json.load(f)


def ensure_directory(path: str):
    """确保目录存在"""
    Path(path).mkdir(parents=True, exist_ok=True)


def generate_id() -> str:
    """生成唯一ID"""
    import uuid
    return str(uuid.uuid4())
