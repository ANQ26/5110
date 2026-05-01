"""
增强版工具模块
提供日志、序列化、进度条、性能监控等通用功能
"""

import logging
import sys
import time
import json
import uuid
import threading
import traceback
from typing import Optional, Dict, Any, Callable, List
from pathlib import Path
from datetime import datetime
from functools import wraps
from contextlib import contextmanager
from collections import defaultdict
from dataclasses import dataclass, field


_logger_instance: Optional[logging.Logger] = None
_logger_lock = threading.Lock()


class ColoredFormatter(logging.Formatter):
    """
    彩色日志格式化器
    为不同级别的日志添加颜色
    """
    
    COLOR_CODES = {
        'DEBUG': '\033[94m',
        'INFO': '\033[92m',
        'WARNING': '\033[93m',
        'ERROR': '\033[91m',
        'CRITICAL': '\033[95m',
        'RESET': '\033[0m'
    }
    
    def __init__(self, *args, use_color: bool = True, **kwargs):
        super().__init__(*args, **kwargs)
        self.use_color = use_color and sys.platform != 'win32'
    
    def format(self, record):
        log_str = super().format(record)
        
        if self.use_color and record.levelname in self.COLOR_CODES:
            color = self.COLOR_CODES[record.levelname]
            reset = self.COLOR_CODES['RESET']
            log_str = f"{color}{log_str}{reset}"
        
        return log_str


class DetailedFormatter(logging.Formatter):
    """
    详细日志格式化器
    包含线程ID、模块名、函数名等详细信息
    """
    
    def format(self, record):
        record.thread_id = threading.get_ident()
        return super().format(record)


def get_logger(name: str = "mirrorfish") -> logging.Logger:
    """
    获取增强版日志记录器
    支持控制台彩色输出和文件日志
    """
    global _logger_instance
    
    if _logger_instance is not None:
        return _logger_instance
    
    with _logger_lock:
        if _logger_instance is not None:
            return _logger_instance
        
        from .config import config
        sys_config = config.get_system_config()
        
        logger = logging.getLogger(name)
        logger.setLevel(getattr(logging, sys_config.log_level.upper(), logging.INFO))
        logger.propagate = False
        
        console_format = "%(asctime)s - %(levelname)s - %(message)s"
        file_format = "%(asctime)s - %(levelname)s - [%(module)s:%(funcName)s:%(lineno)d] - %(thread_id)s - %(message)s"
        
        date_format = "%Y-%m-%d %H:%M:%S"
        
        console_handler = logging.StreamHandler(sys.stdout)
        console_handler.setLevel(getattr(logging, sys_config.log_level.upper(), logging.INFO))
        
        if sys_config.log_format == "detailed":
            console_formatter = ColoredFormatter(console_format, datefmt=date_format)
        else:
            console_formatter = ColoredFormatter(console_format, datefmt=date_format)
        
        console_handler.setFormatter(console_formatter)
        logger.addHandler(console_handler)
        
        if sys_config.log_file:
            try:
                log_path = Path(sys_config.log_file)
                log_path.parent.mkdir(parents=True, exist_ok=True)
                
                file_handler = logging.FileHandler(log_path, encoding='utf-8')
                file_handler.setLevel(logging.DEBUG)
                
                detailed_formatter = DetailedFormatter(file_format, datefmt=date_format)
                file_handler.setFormatter(detailed_formatter)
                
                logger.addHandler(file_handler)
                
            except Exception as e:
                print(f"警告: 无法创建日志文件: {e}")
        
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
    log_level = level_map.get(level.upper(), logging.INFO)
    logger.setLevel(log_level)
    
    for handler in logger.handlers:
        handler.setLevel(log_level)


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
    return str(uuid.uuid4())


def generate_short_id() -> str:
    """生成短ID"""
    return str(uuid.uuid4())[:8]


class SimpleProgressBar:
    """
    简单进度条
    不需要额外依赖
    """
    
    def __init__(
        self,
        total: int,
        description: str = "进度",
        bar_length: int = 50,
        show_eta: bool = True,
        show_percentage: bool = True,
        show_count: bool = True
    ):
        self.total = total
        self.description = description
        self.bar_length = bar_length
        self.show_eta = show_eta
        self.show_percentage = show_percentage
        self.show_count = show_count
        
        self.current = 0
        self.start_time = time.time()
        self.last_update_time = self.start_time
        
        self._lock = threading.Lock()
        self._closed = False
    
    def update(self, n: int = 1, force_print: bool = False):
        """更新进度"""
        with self._lock:
            self.current = min(self.total, self.current + n)
            
            now = time.time()
            should_print = force_print or (now - self.last_update_time > 0.1)
            
            if should_print and not self._closed:
                self._print_bar()
                self.last_update_time = now
    
    def _print_bar(self):
        """打印进度条"""
        if self.total <= 0:
            return
        
        percentage = self.current / self.total
        filled_length = int(self.bar_length * percentage)
        bar = '█' * filled_length + '░' * (self.bar_length - filled_length)
        
        parts = [f"\r{self.description}:"]
        
        if self.show_count:
            parts.append(f"{self.current}/{self.total}")
        
        if self.show_percentage:
            parts.append(f"[{percentage*100:.1f}%]")
        
        parts.append(f"|{bar}|")
        
        if self.show_eta and self.current > 0:
            elapsed = time.time() - self.start_time
            eta = (elapsed / self.current) * (self.total - self.current)
            parts.append(f"ETA: {eta:.1f}s")
        
        print(' '.join(parts), end='', flush=True)
    
    def close(self, print_newline: bool = True):
        """关闭进度条"""
        with self._lock:
            if not self._closed:
                self._closed = True
                if print_newline:
                    print()
    
    def __enter__(self):
        return self
    
    def __exit__(self, exc_type, exc_val, exc_tb):
        self.close()
        return False


class PerformanceMonitor:
    """
    性能监控器
    用于监控函数执行时间和资源使用
    """
    
    _instance = None
    _lock = threading.Lock()
    
    def __new__(cls):
        if cls._instance is None:
            with cls._lock:
                if cls._instance is None:
                    cls._instance = super().__new__(cls)
                    cls._instance._initialized = False
        return cls._instance
    
    def __init__(self):
        if self._initialized:
            return
        
        self._timers: Dict[str, List[float]] = defaultdict(list)
        self._counters: Dict[str, int] = defaultdict(int)
        self._lock = threading.Lock()
        self._initialized = True
    
    def start_timer(self, name: str) -> str:
        """启动计时器"""
        timer_id = f"{name}_{generate_short_id()}"
        with self._lock:
            self._counters[name] += 1
        
        return timer_id
    
    def stop_timer(self, timer_id: str):
        """停止计时器"""
        parts = timer_id.rsplit('_', 1)
        if len(parts) == 2:
            name = parts[0]
            elapsed = 0.0
            pass
    
    @contextmanager
    def measure(self, name: str):
        """上下文管理器，测量代码块执行时间"""
        start_time = time.perf_counter()
        try:
            yield
        finally:
            elapsed = time.perf_counter() - start_time
            with self._lock:
                self._timers[name].append(elapsed)
    
    def track_function(self, name: Optional[str] = None):
        """装饰器，跟踪函数执行"""
        def decorator(func: Callable):
            func_name = name or func.__name__
            
            @wraps(func)
            def wrapper(*args, **kwargs):
                start_time = time.perf_counter()
                try:
                    result = func(*args, **kwargs)
                    return result
                finally:
                    elapsed = time.perf_counter() - start_time
                    with self._lock:
                        self._timers[func_name].append(elapsed)
            
            return wrapper
        return decorator
    
    def increment(self, name: str, amount: int = 1):
        """增加计数器"""
        with self._lock:
            self._counters[name] += amount
    
    def get_stats(self) -> Dict[str, Any]:
        """获取统计信息"""
        with self._lock:
            timer_stats = {}
            for name, times in self._timers.items():
                if times:
                    timer_stats[name] = {
                        "count": len(times),
                        "total": sum(times),
                        "avg": sum(times) / len(times),
                        "min": min(times),
                        "max": max(times)
                    }
            
            counter_stats = dict(self._counters)
            
            return {
                "timers": timer_stats,
                "counters": counter_stats
            }
    
    def reset(self):
        """重置统计"""
        with self._lock:
            self._timers.clear()
            self._counters.clear()


performance_monitor = PerformanceMonitor()


def measure_time(name: Optional[str] = None):
    """测量函数执行时间的装饰器"""
    return performance_monitor.track_function(name)


@contextmanager
def timed_block(name: str):
    """测量代码块执行时间的上下文管理器"""
    with performance_monitor.measure(name):
        yield


class ErrorHandler:
    """
    错误处理器
    提供统一的错误处理和恢复机制
    """
    
    def __init__(self, logger: Optional[logging.Logger] = None):
        self.logger = logger or get_logger()
        self._error_count = 0
        self._recoverable_errors = []
    
    def handle_error(
        self,
        error: Exception,
        context: str = "",
        recoverable: bool = False,
        reraise: bool = False
    ) -> bool:
        """
        处理错误
        
        Args:
            error: 异常对象
            context: 错误上下文描述
            recoverable: 是否可恢复
            reraise: 是否重新抛出异常
        
        Returns:
            是否成功处理
        """
        self._error_count += 1
        
        error_type = type(error).__name__
        error_msg = str(error)
        
        self.logger.error(f"[{context}] {error_type}: {error_msg}")
        
        tb_str = traceback.format_exc()
        self.logger.debug(f"堆栈跟踪:\n{tb_str}")
        
        if recoverable:
            self._recoverable_errors.append({
                "time": datetime.now().isoformat(),
                "type": error_type,
                "message": error_msg,
                "context": context
            })
            self.logger.warning(f"错误标记为可恢复，继续执行...")
            return True
        
        if reraise:
            raise error
        
        return False
    
    @contextmanager
    def safe_execution(
        self,
        context: str = "",
        recoverable: bool = False,
        default_return: Any = None
    ):
        """
        安全执行上下文管理器
        
        Args:
            context: 执行上下文
            recoverable: 是否可恢复
            default_return: 发生错误时的默认返回值
        """
        try:
            yield
        except Exception as e:
            self.handle_error(e, context, recoverable)
    
    def safe_function(
        self,
        context: str = "",
        recoverable: bool = False,
        default_return: Any = None
    ):
        """
        安全执行装饰器
        
        Args:
            context: 执行上下文
            recoverable: 是否可恢复
            default_return: 发生错误时的默认返回值
        """
        def decorator(func: Callable):
            @wraps(func)
            def wrapper(*args, **kwargs):
                try:
                    return func(*args, **kwargs)
                except Exception as e:
                    self.handle_error(e, context or func.__name__, recoverable)
                    return default_return
            return wrapper
        return decorator
    
    def get_error_stats(self) -> Dict[str, Any]:
        """获取错误统计"""
        return {
            "total_errors": self._error_count,
            "recoverable_errors": len(self._recoverable_errors),
            "recent_errors": self._recoverable_errors[-10:]
        }


error_handler = ErrorHandler()


def safe_call(
    func: Callable,
    *args,
    context: str = "",
    recoverable: bool = True,
    default_return: Any = None,
    **kwargs
):
    """
    安全调用函数
    
    Args:
        func: 要调用的函数
        *args: 位置参数
        context: 上下文描述
        recoverable: 是否可恢复
        default_return: 错误时的默认返回值
        **kwargs: 关键字参数
    """
    try:
        return func(*args, **kwargs)
    except Exception as e:
        return error_handler.handle_error(
            e, context or func.__name__, recoverable, reraise=False
        )


class CheckpointManager:
    """
    检查点管理器
    用于保存和恢复模拟状态
    """
    
    def __init__(
        self,
        checkpoint_dir: str = "./checkpoints",
        max_checkpoints: int = 10
    ):
        self.checkpoint_dir = Path(checkpoint_dir)
        self.max_checkpoints = max_checkpoints
        self.logger = get_logger()
        
        self.checkpoint_dir.mkdir(parents=True, exist_ok=True)
    
    def save_checkpoint(
        self,
        data: Dict[str, Any],
        step: int,
        name: str = "checkpoint"
    ) -> str:
        """
        保存检查点
        
        Args:
            data: 要保存的数据
            step: 当前步骤
            name: 检查点名称
        
        Returns:
            检查点文件路径
        """
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        filename = f"{name}_step_{step}_{timestamp}.json"
        filepath = self.checkpoint_dir / filename
        
        checkpoint_data = {
            "step": step,
            "timestamp": timestamp,
            "saved_at": datetime.now().isoformat(),
            "data": data
        }
        
        save_to_json(checkpoint_data, str(filepath))
        
        self.logger.info(f"检查点已保存: {filepath}")
        
        self._cleanup_old_checkpoints()
        
        latest_link = self.checkpoint_dir / f"{name}_latest.json"
        if latest_link.exists():
            latest_link.unlink()
        latest_link.write_text(filename)
        
        return str(filepath)
    
    def load_checkpoint(
        self,
        filepath: Optional[str] = None,
        name: str = "checkpoint"
    ) -> Optional[Dict[str, Any]]:
        """
        加载检查点
        
        Args:
            filepath: 检查点文件路径（可选）
            name: 检查点名称
        
        Returns:
            检查点数据，如果不存在则返回None
        """
        if filepath is None:
            latest_link = self.checkpoint_dir / f"{name}_latest.json"
            if latest_link.exists():
                filename = latest_link.read_text().strip()
                filepath = str(self.checkpoint_dir / filename)
            else:
                checkpoints = list(self.checkpoint_dir.glob(f"{name}_step_*.json"))
                if checkpoints:
                    checkpoints.sort(key=lambda x: x.stat().st_mtime, reverse=True)
                    filepath = str(checkpoints[0])
                else:
                    self.logger.warning("没有找到检查点文件")
                    return None
        
        if not Path(filepath).exists():
            self.logger.warning(f"检查点文件不存在: {filepath}")
            return None
        
        try:
            checkpoint_data = load_from_json(filepath)
            self.logger.info(f"检查点已加载: {filepath} (步骤 {checkpoint_data.get('step', 'unknown')})")
            return checkpoint_data.get("data")
        except Exception as e:
            self.logger.error(f"加载检查点失败: {e}")
            return None
    
    def _cleanup_old_checkpoints(self):
        """清理旧的检查点文件"""
        checkpoints = list(self.checkpoint_dir.glob("checkpoint_step_*.json"))
        
        if len(checkpoints) > self.max_checkpoints:
            checkpoints.sort(key=lambda x: x.stat().st_mtime)
            for old_checkpoint in checkpoints[:-self.max_checkpoints]:
                try:
                    old_checkpoint.unlink()
                    self.logger.debug(f"已删除旧检查点: {old_checkpoint}")
                except Exception as e:
                    self.logger.warning(f"删除旧检查点失败: {e}")
    
    def list_checkpoints(self) -> List[Dict[str, Any]]:
        """列出所有检查点"""
        checkpoints = []
        for filepath in self.checkpoint_dir.glob("checkpoint_step_*.json"):
            try:
                stat = filepath.stat()
                checkpoints.append({
                    "filename": filepath.name,
                    "path": str(filepath),
                    "size": stat.st_size,
                    "modified": datetime.fromtimestamp(stat.st_mtime).isoformat()
                })
            except Exception:
                pass
        
        checkpoints.sort(key=lambda x: x["modified"], reverse=True)
        return checkpoints


class RetryHandler:
    """
    重试处理器
    提供指数退避重试机制
    """
    
    def __init__(
        self,
        max_retries: int = 5,
        base_delay: float = 1.0,
        max_delay: float = 60.0,
        backoff_factor: float = 2.0,
        jitter: bool = True
    ):
        self.max_retries = max_retries
        self.base_delay = base_delay
        self.max_delay = max_delay
        self.backoff_factor = backoff_factor
        self.jitter = jitter
        self.logger = get_logger()
    
    def retry(
        self,
        func: Callable,
        *args,
        retry_exceptions: tuple = (Exception,),
        **kwargs
    ):
        """
        重试执行函数
        
        Args:
            func: 要执行的函数
            *args: 位置参数
            retry_exceptions: 需要重试的异常类型
            **kwargs: 关键字参数
        """
        last_exception = None
        
        for attempt in range(self.max_retries + 1):
            try:
                return func(*args, **kwargs)
            except retry_exceptions as e:
                last_exception = e
                
                if attempt >= self.max_retries:
                    self.logger.error(f"重试 {self.max_retries} 次后仍然失败: {e}")
                    raise
                
                delay = min(
                    self.max_delay,
                    self.base_delay * (self.backoff_factor ** attempt)
                )
                
                if self.jitter:
                    delay = delay * (0.5 + random.random())
                
                self.logger.warning(
                    f"尝试 {attempt + 1}/{self.max_retries} 失败: {e}, "
                    f"将在 {delay:.1f} 秒后重试..."
                )
                
                time.sleep(delay)
        
        if last_exception:
            raise last_exception
    
    def retry_decorator(
        self,
        retry_exceptions: tuple = (Exception,),
    ):
        """重试装饰器"""
        def decorator(func: Callable):
            @wraps(func)
            def wrapper(*args, **kwargs):
                return self.retry(func, *args, retry_exceptions=retry_exceptions, **kwargs)
            return wrapper
        return decorator


import random
