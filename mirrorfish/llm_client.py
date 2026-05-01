"""
LLM API 客户端模块
封装不同LLM提供商的API调用，提供统一的调用接口
"""

import json
import time
from abc import ABC, abstractmethod
from typing import Optional, List, Dict, Any, Generator
from dataclasses import dataclass, asdict
import logging

logger = logging.getLogger(__name__)


@dataclass
class ChatMessage:
    """聊天消息结构"""
    role: str
    content: str
    
    def to_dict(self) -> Dict[str, str]:
        return {"role": self.role, "content": self.content}


@dataclass
class LLMResponse:
    """LLM响应结构"""
    content: str
    model: str
    usage: Dict[str, int]
    finish_reason: str
    raw_response: Any = None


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


class OpenAIProvider(BaseLLMProvider):
    """OpenAI API 提供商"""
    
    def __init__(
        self,
        api_key: str,
        api_base: str = "https://api.openai.com/v1",
        model: str = "gpt-3.5-turbo",
        timeout: int = 60,
        max_retries: int = 3
    ):
        self.api_key = api_key
        self.api_base = api_base.rstrip("/")
        self.model = model
        self.timeout = timeout
        self.max_retries = max_retries
        
        try:
            from openai import OpenAI
            self.client = OpenAI(
                api_key=api_key,
                base_url=api_base,
                timeout=timeout
            )
        except ImportError:
            raise ImportError("请安装openai库: pip install openai")
    
    def chat(
        self,
        messages: List[ChatMessage],
        temperature: float = 0.7,
        max_tokens: int = 2000,
        **kwargs
    ) -> LLMResponse:
        """同步聊天调用"""
        messages_dicts = [msg.to_dict() for msg in messages]
        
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
                
                return LLMResponse(
                    content=content,
                    model=response.model,
                    usage=usage,
                    finish_reason=response.choices[0].finish_reason,
                    raw_response=response
                )
                
            except Exception as e:
                if attempt < self.max_retries - 1:
                    wait_time = (attempt + 1) * 2
                    logger.warning(f"LLM调用失败，{wait_time}秒后重试... 错误: {e}")
                    time.sleep(wait_time)
                else:
                    logger.error(f"LLM调用失败，已重试{self.max_retries}次: {e}")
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
            if chunk.choices[0].delta.content:
                yield chunk.choices[0].delta.content


class AnthropicProvider(BaseLLMProvider):
    """Anthropic Claude API 提供商"""
    
    def __init__(
        self,
        api_key: str,
        model: str = "claude-3-sonnet-20240229",
        timeout: int = 60,
        max_retries: int = 3
    ):
        self.api_key = api_key
        self.model = model
        self.timeout = timeout
        self.max_retries = max_retries
        
        try:
            from anthropic import Anthropic
            self.client = Anthropic(api_key=api_key, timeout=timeout)
        except ImportError:
            raise ImportError("请安装anthropic库: pip install anthropic")
    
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
                    "input_tokens": response.usage.input_tokens,
                    "output_tokens": response.usage.output_tokens
                }
                
                return LLMResponse(
                    content=content,
                    model=response.model,
                    usage=usage,
                    finish_reason=response.stop_reason or "stop",
                    raw_response=response
                )
                
            except Exception as e:
                if attempt < self.max_retries - 1:
                    wait_time = (attempt + 1) * 2
                    logger.warning(f"LLM调用失败，{wait_time}秒后重试... 错误: {e}")
                    time.sleep(wait_time)
                else:
                    logger.error(f"LLM调用失败，已重试{self.max_retries}次: {e}")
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


class LLMClient:
    """LLM客户端 - 统一接口"""
    
    _instance = None
    
    def __new__(cls, config=None):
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
        self._provider = self._create_provider()
        self._initialized = True
    
    def _create_provider(self) -> BaseLLMProvider:
        """根据配置创建LLM提供商"""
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
        else:
            raise ValueError(f"不支持的LLM提供商: {provider_name}")
    
    def chat(
        self,
        messages: List[ChatMessage],
        temperature: Optional[float] = None,
        max_tokens: Optional[int] = None,
        **kwargs
    ) -> LLMResponse:
        """聊天调用"""
        temp = temperature if temperature is not None else self.llm_config.temperature
        tokens = max_tokens if max_tokens is not None else self.llm_config.max_tokens
        
        return self._provider.chat(messages, temp, tokens, **kwargs)
    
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
        
        return self._provider.chat_stream(messages, temp, tokens, **kwargs)
    
    def simple_chat(
        self,
        system_prompt: str,
        user_message: str,
        temperature: Optional[float] = None,
        max_tokens: Optional[int] = None,
        **kwargs
    ) -> str:
        """简单聊天接口 - 快速调用"""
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
        """JSON格式聊天 - 自动解析返回的JSON"""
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
            logger.error(f"JSON解析失败: {response[:200]}... 错误: {e}")
            return {"raw_response": response}


def create_message(role: str, content: str) -> ChatMessage:
    """创建聊天消息的辅助函数"""
    return ChatMessage(role=role, content=content)
