"""
配置管理模块
负责加载环境变量、管理系统配置
"""

import os
from dataclasses import dataclass, field
from typing import Optional, List
from pathlib import Path

from dotenv import load_dotenv


@dataclass
class LLMConfig:
    """LLM API配置"""
    api_key: str
    api_base: str = "https://api.openai.com/v1"
    model: str = "gpt-3.5-turbo"
    provider: str = "openai"
    temperature: float = 0.7
    max_tokens: int = 2000


@dataclass
class SystemConfig:
    """系统运行配置"""
    max_agents: int = 100
    simulation_steps: int = 50
    memory_size: int = 50
    log_level: str = "INFO"
    database_url: str = "sqlite:///mirrorfish.db"


@dataclass
class AgentPersonalityConfig:
    """智能体性格配置模板"""
    personalities: List[str] = field(default_factory=lambda: [
        "激进派", "保守派", "中立派", "乐观主义者", "悲观主义者",
        "怀疑论者", "狂热支持者", "冷静分析者", "情绪化表达者",
        "逻辑导向型", "情感导向型", "社交活跃型", "沉默观察型",
        "创新思维者", "传统维护者", "风险偏好型", "风险厌恶型"
    ])
    
    age_ranges: List[str] = field(default_factory=lambda: [
        "18-25岁", "26-35岁", "36-45岁", "46-55岁", "55岁以上"
    ])
    
    occupations: List[str] = field(default_factory=lambda: [
        "学生", "工程师", "教师", "医生", "企业家", "艺术家",
        "公务员", "媒体从业者", "金融从业者", "自由职业者",
        "退休人员", "家庭主妇/主夫"
    ])
    
    education_levels: List[str] = field(default_factory=lambda: [
        "高中及以下", "大专", "本科", "硕士", "博士"
    ])


class ConfigManager:
    """配置管理器"""
    
    _instance = None
    
    def __new__(cls):
        if cls._instance is None:
            cls._instance = super().__new__(cls)
            cls._instance._initialized = False
        return cls._instance
    
    def __init__(self):
        if self._initialized:
            return
        
        env_path = Path(__file__).parent.parent / ".env"
        if env_path.exists():
            load_dotenv(env_path)
        else:
            env_example_path = Path(__file__).parent.parent / ".env.example"
            if env_example_path.exists():
                load_dotenv(env_example_path)
        
        self.llm = self._load_llm_config()
        self.system = self._load_system_config()
        self.personality = AgentPersonalityConfig()
        self._initialized = True
    
    def _load_llm_config(self) -> LLMConfig:
        """加载LLM配置"""
        api_key = os.getenv("OPENAI_API_KEY", "")
        
        if not api_key:
            api_key = os.getenv("ANTHROPIC_API_KEY", "")
            provider = "anthropic"
            model = os.getenv("ANTHROPIC_MODEL", "claude-3-sonnet-20240229")
            api_base = ""
        else:
            provider = "openai"
            model = os.getenv("LLM_MODEL", "gpt-3.5-turbo")
            api_base = os.getenv("OPENAI_API_BASE", "https://api.openai.com/v1")
        
        return LLMConfig(
            api_key=api_key,
            api_base=api_base,
            model=model,
            provider=provider,
            temperature=0.7,
            max_tokens=2000
        )
    
    def _load_system_config(self) -> SystemConfig:
        """加载系统配置"""
        return SystemConfig(
            max_agents=int(os.getenv("MAX_AGENTS", "100")),
            simulation_steps=int(os.getenv("SIMULATION_STEPS", "50")),
            memory_size=int(os.getenv("MEMORY_SIZE", "50")),
            log_level=os.getenv("LOG_LEVEL", "INFO"),
            database_url=os.getenv("DATABASE_URL", "sqlite:///mirrorfish.db")
        )
    
    def get_llm_config(self) -> LLMConfig:
        """获取LLM配置"""
        return self.llm
    
    def get_system_config(self) -> SystemConfig:
        """获取系统配置"""
        return self.system
    
    def get_personality_config(self) -> AgentPersonalityConfig:
        """获取性格配置"""
        return self.personality


config = ConfigManager()
