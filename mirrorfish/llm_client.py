"""
增强版 LLM API 客户端模块
添加速率限制、缓存、详细日志、多提供商支持
"""

import json
import time
import hashlib
import threading
from abc import ABC, abstractmethod
from typing import Optional, List, Dict, Any, Generator, Callable
from dataclasses import dataclass, asdict
from datetime import datetime
from collections import OrderedDict
import logging

from ..utils import get_logger


@dataclass
class ChatMessage:
    """聊天消息结构"""
    role: str
    content: str
    name: Optional[str] = None
    
    def to_dict(self) -> Dict[str, str]:
        result = {"role": self.role, "content": self.content}
        if self.name:
            result["name"] = self.name
        return result


@dataclass
class LLMResponse:
    """LLM响应结构"""
    content: str
    model: str
    usage: Dict[str, int]
    finish_reason: str
    raw_response: Any = None
    response_time: float = 0.0
    cached: bool = False


@dataclass
class LLMStats:
    """LLM调用统计"""
    total_calls: int = 0
    total_tokens: int = 0
    prompt_tokens: int = 0
    completion_tokens: int = 0
    cache_hits: int = 0
    cache_misses: int = 0
    errors: int = 0
    total_response_time: float = 0.0
    
    def get_avg_response_time(self) -> float:
        return self.total_response_time / self.total_calls if self.total_calls > 0 else 0.0
    
    def get_cache_hit_rate(self) -> float:
        total = self.cache_hits + self.cache_misses
        return self.cache_hits / total if total > 0 else 0.0


class BaseLLMProvider(ABC):
    """LLM提供商基类"""
    
    @abstractmethod
    def chat(
        self,
        messages: List[ChatMessage],
        temperature: float = 0.7,
        max_tokens: int = 2000,
        **kwargs
    ) -> LLMResponse:
        """同步聊天调用"""
        pass
    
    @abstractmethod
    def chat_stream(
        self,
        messages: List[ChatMessage],
        temperature: float = 0.7,
        max_tokens: int = 2000,
        **kwargs
    ) -> Generator[str, None, None]:
        """流式聊天调用"""
        pass
    
    def get_model_name(self) -> str:
        """获取模型名称"""
        return getattr(self, 'model', 'unknown')


class OpenAIProvider(BaseLLMProvider):
    """OpenAI API 提供商（增强版）"""
    
    def __init__(
        self,
        api_key: str,
        api_base: str = "https://api.openai.com/v1",
        model: str = "gpt-3.5-turbo",
        timeout: int = 120,
        max_retries: int = 5,
        organization: Optional[str] = None
    ):
        self.api_key = api_key
        self.api_base = api_base.rstrip("/")
        self.model = model
        self.timeout = timeout
        self.max_retries = max_retries
        self.organization = organization
        
        self._logger = get_logger()
        
        try:
            from openai import OpenAI
            client_kwargs = {
                "api_key": api_key,
                "base_url": api_base,
                "timeout": timeout
            }
            if organization:
                client_kwargs["organization"] = organization
            self.client = OpenAI(**client_kwargs)
        except ImportError:
            raise ImportError("请安装openai库: pip install openai>=1.0.0")
    
    def chat(
        self,
        messages: List[ChatMessage],
        temperature: float = 0.7,
        max_tokens: int = 2000,
        **kwargs
    ) -> LLMResponse:
        """同步聊天调用（增强版，带指数退避重试）"""
        messages_dicts = [msg.to_dict() for msg in messages]
        
        start_time = time.time()
        
        for attempt in range(self.max_retries):
            try:
                response = self.client.chat.completions.create(
                    model=self.model,
                    messages=messages_dicts,
                    temperature=temperature,
                    max_tokens=max_tokens,
                    **kwargs
                )
                
                content = response.choices[0].message.content or ""
                usage = {
                    "prompt_tokens": response.usage.prompt_tokens,
                    "completion_tokens": response.usage.completion_tokens,
                    "total_tokens": response.usage.total_tokens
                }
                
                response_time = time.time() - start_time
                
                return LLMResponse(
                    content=content,
                    model=response.model,
                    usage=usage,
                    finish_reason=response.choices[0].finish_reason,
                    raw_response=response,
                    response_time=response_time
                )
                
            except Exception as e:
                error_msg = str(e)
                
                is_retriable = (
                    "rate limit" in error_msg.lower() or
                    "503" in error_msg or
                    "502" in error_msg or
                    "500" in error_msg or
                    "timeout" in error_msg.lower() or
                    "connection" in error_msg.lower()
                )
                
                if attempt < self.max_retries - 1 and is_retriable:
                    wait_time = min(60, (attempt + 1) * 4)
                    self._logger.warning(
                        f"LLM调用失败（尝试 {attempt+1}/{self.max_retries}），"
                        f"{wait_time}秒后重试... 错误: {error_msg[:100]}"
                    )
                    time.sleep(wait_time)
                else:
                    self._logger.error(f"LLM调用失败，已重试{self.max_retries}次: {error_msg}")
                    raise
    
    def chat_stream(
        self,
        messages: List[ChatMessage],
        temperature: float = 0.7,
        max_tokens: int = 2000,
        **kwargs
    ) -> Generator[str, None, None]:
        """流式聊天调用"""
        messages_dicts = [msg.to_dict() for msg in messages]
        
        response = self.client.chat.completions.create(
            model=self.model,
            messages=messages_dicts,
            temperature=temperature,
            max_tokens=max_tokens,
            stream=True,
            **kwargs
        )
        
        for chunk in response:
            if chunk.choices and chunk.choices[0].delta.content:
                yield chunk.choices[0].delta.content


class AnthropicProvider(BaseLLMProvider):
    """Anthropic Claude API 提供商（增强版）"""
    
    def __init__(
        self,
        api_key: str,
        model: str = "claude-3-5-sonnet-20240620",
        timeout: int = 120,
        max_retries: int = 5
    ):
        self.api_key = api_key
        self.model = model
        self.timeout = timeout
        self.max_retries = max_retries
        
        self._logger = get_logger()
        
        try:
            from anthropic import Anthropic
            self.client = Anthropic(api_key=api_key, timeout=timeout)
        except ImportError:
            raise ImportError("请安装anthropic库: pip install anthropic>=0.18.0")
    
    def chat(
        self,
        messages: List[ChatMessage],
        temperature: float = 0.7,
        max_tokens: int = 2000,
        **kwargs
    ) -> LLMResponse:
        """同步聊天调用"""
        system_message = ""
        user_messages = []
        
        for msg in messages:
            if msg.role == "system":
                system_message = msg.content
            else:
                user_messages.append(msg.to_dict())
        
        start_time = time.time()
        
        for attempt in range(self.max_retries):
            try:
                response = self.client.messages.create(
                    model=self.model,
                    system=system_message if system_message else None,
                    messages=user_messages,
                    temperature=temperature,
                    max_tokens=max_tokens,
                    **kwargs
                )
                
                content = ""
                for block in response.content:
                    if block.type == "text":
                        content += block.text
                
                usage = {
                    "prompt_tokens": response.usage.input_tokens,
                    "completion_tokens": response.usage.output_tokens,
                    "total_tokens": response.usage.input_tokens + response.usage.output_tokens
                }
                
                response_time = time.time() - start_time
                
                return LLMResponse(
                    content=content,
                    model=response.model,
                    usage=usage,
                    finish_reason=response.stop_reason or "stop",
                    raw_response=response,
                    response_time=response_time
                )
                
            except Exception as e:
                error_msg = str(e)
                
                is_retriable = (
                    "rate limit" in error_msg.lower() or
                    "503" in error_msg or
                    "502" in error_msg or
                    "500" in error_msg or
                    "timeout" in error_msg.lower()
                )
                
                if attempt < self.max_retries - 1 and is_retriable:
                    wait_time = min(60, (attempt + 1) * 4)
                    self._logger.warning(
                        f"Claude调用失败（尝试 {attempt+1}/{self.max_retries}），"
                        f"{wait_time}秒后重试..."
                    )
                    time.sleep(wait_time)
                else:
                    self._logger.error(f"Claude调用失败: {error_msg}")
                    raise
    
    def chat_stream(
        self,
        messages: List[ChatMessage],
        temperature: float = 0.7,
        max_tokens: int = 2000,
        **kwargs
    ) -> Generator[str, None, None]:
        """流式聊天调用"""
        system_message = ""
        user_messages = []
        
        for msg in messages:
            if msg.role == "system":
                system_message = msg.content
            else:
                user_messages.append(msg.to_dict())
        
        with self.client.messages.stream(
            model=self.model,
            system=system_message if system_message else None,
            messages=user_messages,
            temperature=temperature,
            max_tokens=max_tokens,
            **kwargs
        ) as stream:
            for text in stream.text_stream:
                yield text


class DashScopeProvider(BaseLLMProvider):
    """阿里云 DashScope (灵积) API 提供商"""
    
    def __init__(
        self,
        api_key: str,
        model: str = "qwen-plus",
        timeout: int = 120,
        max_retries: int = 5
    ):
        self.api_key = api_key
        self.model = model
        self.timeout = timeout
        self.max_retries = max_retries
        
        self._logger = get_logger()
        
        try:
            import dashscope
            dashscope.api_key = api_key
            self.dashscope = dashscope
        except ImportError:
            raise ImportError("请安装dashscope库: pip install dashscope")
    
    def chat(
        self,
        messages: List[ChatMessage],
        temperature: float = 0.7,
        max_tokens: int = 2000,
        **kwargs
    ) -> LLMResponse:
        """同步聊天调用"""
        messages_dicts = [msg.to_dict() for msg in messages]
        
        start_time = time.time()
        
        for attempt in range(self.max_retries):
            try:
                response = self.dashscope.Generation.call(
                    model=self.model,
                    messages=messages_dicts,
                    temperature=temperature,
                    max_tokens=max_tokens,
                    result_format='message',
                    **kwargs
                )
                
                if response.status_code != 200:
                    raise Exception(f"API错误: {response.code} - {response.message}")
                
                content = response.output.choices[0].message.content
                usage = {
                    "prompt_tokens": response.usage.input_tokens,
                    "completion_tokens": response.usage.output_tokens,
                    "total_tokens": response.usage.total_tokens
                }
                
                response_time = time.time() - start_time
                
                return LLMResponse(
                    content=content,
                    model=self.model,
                    usage=usage,
                    finish_reason=response.output.choices[0].finish_reason or "stop",
                    raw_response=response,
                    response_time=response_time
                )
                
            except Exception as e:
                if attempt < self.max_retries - 1:
                    wait_time = min(60, (attempt + 1) * 4)
                    self._logger.warning(
                        f"DashScope调用失败（尝试 {attempt+1}/{self.max_retries}），"
                        f"{wait_time}秒后重试... 错误: {str(e)[:100]}"
                    )
                    time.sleep(wait_time)
                else:
                    self._logger.error(f"DashScope调用失败: {e}")
                    raise
    
    def chat_stream(
        self,
        messages: List[ChatMessage],
        temperature: float = 0.7,
        max_tokens: int = 2000,
        **kwargs
    ) -> Generator[str, None, None]:
        """流式聊天调用"""
        messages_dicts = [msg.to_dict() for msg in messages]
        
        responses = self.dashscope.Generation.call(
            model=self.model,
            messages=messages_dicts,
            temperature=temperature,
            max_tokens=max_tokens,
            result_format='message',
            stream=True,
            **kwargs
        )
        
        for response in responses:
            if response.status_code == 200:
                if response.output.choices:
                    content = response.output.choices[0].message.content
                    if content:
                        yield content
            else:
                raise Exception(f"API错误: {response.code}")


class LLMRateLimiter:
    """
    LLM 速率限制器
    用于控制API调用频率，避免超出配额
    """
    
    def __init__(
        self,
        requests_per_minute: int = 60,
        tokens_per_minute: int = 100000,
        requests_per_day: Optional[int] = None
    ):
        self.requests_per_minute = requests_per_minute
        self.tokens_per_minute = tokens_per_minute
        self.requests_per_day = requests_per_day
        
        self._requests_minute: List[float] = []
        self._tokens_minute: List[tuple] = []
        self._requests_day: List[float] = []
        
        self._lock = threading.Lock()
        self._logger = get_logger()
    
    def _cleanup_old(self):
        """清理过期的记录"""
        now = time.time()
        
        self._requests_minute = [
            t for t in self._requests_minute if now - t < 60
        ]
        
        self._tokens_minute = [
            (t, c) for t, c in self._tokens_minute if now - t < 60
        ]
        
        if self.requests_per_day:
            self._requests_day = [
                t for t in self._requests_day if now - t < 86400
            ]
    
    def can_make_request(self, estimated_tokens: int = 0) -> bool:
        """检查是否可以发出请求"""
        with self._lock:
            self._cleanup_old()
            
            if len(self._requests_minute) >= self.requests_per_minute:
                return False
            
            current_tokens = sum(c for _, c in self._tokens_minute)
            if current_tokens + estimated_tokens > self.tokens_per_minute:
                return False
            
            if self.requests_per_day and len(self._requests_day) >= self.requests_per_day:
                return False
            
            return True
    
    def record_request(self, tokens_used: int = 0):
        """记录一次请求"""
        with self._lock:
            now = time.time()
            self._requests_minute.append(now)
            self._tokens_minute.append((now, tokens_used))
            if self.requests_per_day:
                self._requests_day.append(now)
    
    def wait_for_available(self, estimated_tokens: int = 0, timeout: float = 120.0) -> bool:
        """等待直到有可用的配额"""
        start_time = time.time()
        
        while time.time() - start_time < timeout:
            if self.can_make_request(estimated_tokens):
                return True
            
            with self._lock:
                self._cleanup_old()
                
                wait_times = []
                if self._requests_minute:
                    oldest_request = min(self._requests_minute)
                    wait_times.append(60 - (time.time() - oldest_request))
                
                if self._tokens_minute:
                    current_tokens = sum(c for _, c in self._tokens_minute)
                    if current_tokens + estimated_tokens > self.tokens_per_minute:
                        for t, c in self._tokens_minute:
                            if time.time() - t < 60:
                                wait_times.append(60 - (time.time() - t))
                                break
                
                wait_time = min(wait_times) if wait_times else 1.0
                wait_time = max(0.5, wait_time + 0.1)
            
            self._logger.debug(f"速率限制，等待 {wait_time:.1f} 秒...")
            time.sleep(wait_time)
        
        return False


class LLMResponseCache:
    """
    LLM 响应缓存
    用于缓存相同输入的响应，减少API调用成本
    """
    
    def __init__(self, max_size: int = 1000, ttl_seconds: int = 3600):
        self.max_size = max_size
        self.ttl_seconds = ttl_seconds
        
        self._cache: OrderedDict = OrderedDict()
        self._lock = threading.Lock()
        self._logger = get_logger()
        
        self.hits = 0
        self.misses = 0
    
    def _generate_key(
        self,
        messages: List[ChatMessage],
        model: str,
        temperature: float,
        max_tokens: int,
        **kwargs
    ) -> str:
        """生成缓存键"""
        key_parts = [
            str([msg.to_dict() for msg in messages]),
            model,
            str(temperature),
            str(max_tokens),
            str(sorted(kwargs.items()))
        ]
        
        key_str = "|".join(key_parts)
        return hashlib.md5(key_str.encode('utf-8')).hexdigest()
    
    def get(self, key: str) -> Optional[LLMResponse]:
        """获取缓存"""
        with self._lock:
            if key not in self._cache:
                self.misses += 1
                return None
            
            entry = self._cache[key]
            now = time.time()
            
            if now - entry["timestamp"] > self.ttl_seconds:
                del self._cache[key]
                self.misses += 1
                return None
            
            self._cache.move_to_end(key)
            self.hits += 1
            
            cached_response = entry["response"]
            cached_response.cached = True
            return cached_response
    
    def set(self, key: str, response: LLMResponse):
        """设置缓存"""
        with self._lock:
            if len(self._cache) >= self.max_size:
                self._cache.popitem(last=False)
            
            self._cache[key] = {
                "response": response,
                "timestamp": time.time()
            }
    
    def clear(self):
        """清空缓存"""
        with self._lock:
            self._cache.clear()
            self.hits = 0
            self.misses = 0
    
    def get_stats(self) -> Dict[str, Any]:
        """获取缓存统计"""
        with self._lock:
            total = self.hits + self.misses
            return {
                "size": len(self._cache),
                "max_size": self.max_size,
                "hits": self.hits,
                "misses": self.misses,
                "hit_rate": self.hits / total if total > 0 else 0.0
            }


class EnhancedLLMClient:
    """
    增强版 LLM 客户端
    整合速率限制、缓存、统计、详细日志
    """
    
    _instance = None
    _lock = threading.Lock()
    
    def __new__(cls, config=None):
        if cls._instance is None:
            with cls._lock:
                if cls._instance is None:
                    cls._instance = super().__new__(cls)
                    cls._instance._initialized = False
        return cls._instance
    
    def __init__(self, config=None):
        if self._initialized:
            return
        
        if config is None:
            from .config import config as global_config
            config = global_config
        
        self.llm_config = config.get_llm_config()
        self._logger = get_logger()
        
        self._provider = self._create_provider()
        
        self._rate_limiter = LLMRateLimiter(
            requests_per_minute=getattr(self.llm_config, 'requests_per_minute', 60),
            tokens_per_minute=getattr(self.llm_config, 'tokens_per_minute', 100000)
        )
        
        self._cache = LLMResponseCache(
            max_size=getattr(self.llm_config, 'cache_size', 1000),
            ttl_seconds=getattr(self.llm_config, 'cache_ttl', 3600)
        )
        
        self._stats = LLMStats()
        self._stats_lock = threading.Lock()
        
        self._use_cache = getattr(self.llm_config, 'use_cache', True)
        self._use_rate_limit = getattr(self.llm_config, 'use_rate_limit', True)
        
        self._initialized = True
        self._logger.info(f"增强版LLM客户端初始化完成，模型: {self._provider.get_model_name()}")
    
    def _create_provider(self) -> BaseLLMProvider:
        """根据配置创建LLM提供商"""
        if getattr(self.llm_config, 'use_mock', False):
            self._logger.warning("使用 Mock LLM 模式 - 不会调用真实API")
            return MockLLMProvider(
                model=getattr(self.llm_config, 'model', 'mock-model'),
                delay=getattr(self.llm_config, 'mock_delay', 0.1)
            )
        
        provider_name = self.llm_config.provider.lower()
        
        if provider_name == "openai":
            return OpenAIProvider(
                api_key=self.llm_config.api_key,
                api_base=self.llm_config.api_base,
                model=self.llm_config.model
            )
        elif provider_name == "anthropic":
            return AnthropicProvider(
                api_key=self.llm_config.api_key,
                model=self.llm_config.model
            )
        elif provider_name in ["dashscope", "qwen", "aliyun"]:
            return DashScopeProvider(
                api_key=self.llm_config.api_key,
                model=self.llm_config.model
            )
        else:
            raise ValueError(f"不支持的LLM提供商: {provider_name}")
    
    def _update_stats(self, response: LLMResponse, is_cached: bool = False):
        """更新统计信息"""
        with self._stats_lock:
            self._stats.total_calls += 1
            self._stats.total_response_time += response.response_time
            
            if is_cached:
                self._stats.cache_hits += 1
            else:
                self._stats.cache_misses += 1
                self._stats.total_tokens += response.usage.get("total_tokens", 0)
                self._stats.prompt_tokens += response.usage.get("prompt_tokens", 0)
                self._stats.completion_tokens += response.usage.get("completion_tokens", 0)
    
    def chat(
        self,
        messages: List[ChatMessage],
        temperature: Optional[float] = None,
        max_tokens: Optional[int] = None,
        use_cache: Optional[bool] = None,
        **kwargs
    ) -> LLMResponse:
        """
        增强版聊天调用
        支持缓存、速率限制、详细日志
        """
        temp = temperature if temperature is not None else self.llm_config.temperature
        tokens = max_tokens if max_tokens is not None else self.llm_config.max_tokens
        should_cache = use_cache if use_cache is not None else self._use_cache
        
        start_time = time.time()
        
        if should_cache:
            cache_key = self._cache._generate_key(
                messages, self._provider.get_model_name(), temp, tokens, **kwargs
            )
            cached_response = self._cache.get(cache_key)
            
            if cached_response:
                cached_response.response_time = time.time() - start_time
                self._update_stats(cached_response, is_cached=True)
                
                self._logger.debug(
                    f"LLM缓存命中 | "
                    f"模型: {self._provider.get_model_name()} | "
                    f"耗时: {cached_response.response_time:.3f}s"
                )
                return cached_response
        
        if self._use_rate_limit:
            estimated_tokens = len(str([m.to_dict() for m in messages])) // 4 + tokens
            if not self._rate_limiter.wait_for_available(estimated_tokens):
                raise Exception("速率限制等待超时")
        
        self._logger.debug(
            f"LLM调用开始 | "
            f"模型: {self._provider.get_model_name()} | "
            f"消息数: {len(messages)} | "
            f"温度: {temp} | "
            f"最大token: {tokens}"
        )
        
        try:
            response = self._provider.chat(messages, temp, tokens, **kwargs)
            
            if response.usage:
                self._logger.info(
                    f"LLM调用完成 | "
                    f"模型: {response.model} | "
                    f"耗时: {response.response_time:.3f}s | "
                    f"Token: {response.usage.get('total_tokens', 0)} "
                    f"(输入: {response.usage.get('prompt_tokens', 0)}, "
                    f"输出: {response.usage.get('completion_tokens', 0)})"
                )
            
            if should_cache and temp < 0.5:
                self._cache.set(cache_key, response)
            
            if self._use_rate_limit:
                self._rate_limiter.record_request(response.usage.get("total_tokens", 0))
            
            self._update_stats(response, is_cached=False)
            
            return response
            
        except Exception as e:
            with self._stats_lock:
                self._stats.errors += 1
            
            self._logger.error(f"LLM调用失败: {e}")
            raise
    
    def chat_stream(
        self,
        messages: List[ChatMessage],
        temperature: Optional[float] = None,
        max_tokens: Optional[int] = None,
        **kwargs
    ) -> Generator[str, None, None]:
        """流式聊天调用"""
        temp = temperature if temperature is not None else self.llm_config.temperature
        tokens = max_tokens if max_tokens is not None else self.llm_config.max_tokens
        
        self._logger.debug(
            f"LLM流式调用开始 | 模型: {self._provider.get_model_name()}"
        )
        
        yield from self._provider.chat_stream(messages, temp, tokens, **kwargs)
    
    def simple_chat(
        self,
        system_prompt: str,
        user_message: str,
        temperature: Optional[float] = None,
        max_tokens: Optional[int] = None,
        **kwargs
    ) -> str:
        """简单聊天接口"""
        messages = [
            ChatMessage(role="system", content=system_prompt),
            ChatMessage(role="user", content=user_message)
        ]
        
        response = self.chat(messages, temperature, max_tokens, **kwargs)
        return response.content
    
    def json_chat(
        self,
        system_prompt: str,
        user_message: str,
        temperature: Optional[float] = None,
        max_tokens: Optional[int] = None,
        **kwargs
    ) -> Dict[str, Any]:
        """JSON格式聊天"""
        system_prompt = system_prompt + "\n请以JSON格式回复，不要包含其他内容。"
        response = self.simple_chat(system_prompt, user_message, temperature, max_tokens, **kwargs)
        
        try:
            response = response.strip()
            if response.startswith("```"):
                lines = response.split("\n")
                if lines[0].startswith("```"):
                    lines = lines[1:]
                if lines[-1].startswith("```"):
                    lines = lines[:-1]
                response = "\n".join(lines)
            
            return json.loads(response)
        except json.JSONDecodeError as e:
            self._logger.error(f"JSON解析失败: {response[:200]}... 错误: {e}")
            return {"raw_response": response}
    
    def get_stats(self) -> Dict[str, Any]:
        """获取调用统计"""
        with self._stats_lock:
            cache_stats = self._cache.get_stats()
            return {
                "total_calls": self._stats.total_calls,
                "total_tokens": self._stats.total_tokens,
                "prompt_tokens": self._stats.prompt_tokens,
                "completion_tokens": self._stats.completion_tokens,
                "errors": self._stats.errors,
                "avg_response_time": self._stats.get_avg_response_time(),
                "cache": {
                    "hits": cache_stats["hits"],
                    "misses": cache_stats["misses"],
                    "hit_rate": cache_stats["hit_rate"],
                    "size": cache_stats["size"]
                }
            }
    
    def clear_cache(self):
        """清空缓存"""
        self._cache.clear()
        self._logger.info("LLM缓存已清空")


class MockLLMProvider(BaseLLMProvider):
    """
    模拟 LLM 提供商
    用于测试和开发，不需要真实API
    """
    
    def __init__(self, model: str = "mock-model", delay: float = 0.1):
        self.model = model
        self.delay = delay
        self._logger = get_logger()
        
        self._mock_responses = {
            "default": "这是一个模拟回复。在实际使用中，这里会是LLM生成的真实内容。",
            "positive": "我完全同意这个观点！这真是太棒了，我非常支持。",
            "negative": "我不太同意这个看法。我认为这里有一些问题需要仔细考虑。",
            "neutral": "这个话题很有意思，让我想想...我需要更多信息才能做出判断。",
            "comment": "我想补充一点自己的看法。关于这个问题，我觉得...",
            "argue": "恕我直言，我不完全同意。我的观点是...",
            "agree": "说得太好了！我完全赞同你的观点。"
        }
    
    def chat(
        self,
        messages: List[ChatMessage],
        temperature: float = 0.7,
        max_tokens: int = 2000,
        **kwargs
    ) -> LLMResponse:
        """模拟聊天调用"""
        import random
        
        start_time = time.time()
        
        if self.delay > 0:
            time.sleep(self.delay + random.random() * 0.2)
        
        last_message = messages[-1].content.lower() if messages else ""
        
        response_type = "default"
        if "同意" in last_message or "支持" in last_message or "好" in last_message:
            if random.random() > 0.5:
                response_type = random.choice(["positive", "agree"])
        elif "反对" in last_message or "不好" in last_message or "问题" in last_message:
            if random.random() > 0.5:
                response_type = random.choice(["negative", "argue"])
        elif "评论" in last_message or "回复" in last_message:
            response_type = random.choice(["comment", "positive", "neutral"])
        
        response = self._mock_responses.get(response_type, self._mock_responses["default"])
        
        user_content = last_message[:50] if last_message else "..."
        response = f"[模拟回复] 针对「{user_content}」的回应: {response}"
        
        if "json" in str(messages).lower() or "action" in str(messages).lower():
            actions = ["发布内容", "评论", "分享", "点赞", "忽略", "争论", "同意"]
            selected = random.choice(actions)
            
            json_response = json.dumps({
                "action": selected,
                "content": f"这是关于 {user_content} 的{selected}内容..." if selected not in ["忽略", "点赞"] else "",
                "reasoning": f"基于我的性格和偏好，我选择{selected}"
            }, ensure_ascii=False)
            
            response = json_response
        
        response_time = time.time() - start_time
        
        prompt_tokens = len(str([m.to_dict() for m in messages])) // 4
        completion_tokens = len(response) // 4
        
        return LLMResponse(
            content=response,
            model=self.model,
            usage={
                "prompt_tokens": prompt_tokens,
                "completion_tokens": completion_tokens,
                "total_tokens": prompt_tokens + completion_tokens
            },
            finish_reason="stop",
            response_time=response_time
        )
    
    def chat_stream(
        self,
        messages: List[ChatMessage],
        temperature: float = 0.7,
        max_tokens: int = 2000,
        **kwargs
    ) -> Generator[str, None, None]:
        """模拟流式调用"""
        response = self.chat(messages, temperature, max_tokens, **kwargs).content
        
        for i in range(0, len(response), 5):
            time.sleep(0.02)
            yield response[i:i+5]


LLMClient = EnhancedLLMClient


def create_message(role: str, content: str, name: Optional[str] = None) -> ChatMessage:
    """创建聊天消息的辅助函数"""
    return ChatMessage(role=role, content=content, name=name)
