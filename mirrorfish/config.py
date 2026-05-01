"""
增强版配置管理模块
负责加载环境变量、管理系统配置
"""

import os
from dataclasses import dataclass, field
from typing import Optional, List, Dict, Any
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
    
    requests_per_minute: int = 60
    tokens_per_minute: int = 100000
    requests_per_day: Optional[int] = None
    
    use_cache: bool = True
    cache_size: int = 1000
    cache_ttl: int = 3600
    
    use_rate_limit: bool = True
    max_retries: int = 5
    timeout: int = 120
    
    use_mock: bool = False
    mock_delay: float = 0.1
    
    organization: Optional[str] = None


@dataclass
class SystemConfig:
    """系统运行配置"""
    max_agents: int = 100
    simulation_steps: int = 50
    
    log_level: str = "INFO"
    log_file: Optional[str] = "./logs/mirrorfish.log"
    log_format: str = "detailed"
    
    output_dir: str = "./output"
    checkpoint_dir: str = "./checkpoints"
    checkpoint_interval: int = 10
    auto_save: bool = True
    
    enable_progress_bar: bool = True
    enable_visualization: bool = True
    
    max_concurrent_agents: int = 10
    agent_think_timeout: int = 30
    
    database_url: str = "sqlite:///mirrorfish.db"
    use_database: bool = False
    
    debug_mode: bool = False
    test_mode: bool = False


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
    
    age_distribution: Dict[str, float] = field(default_factory=lambda: {
        "18-25岁": 0.25,
        "26-35岁": 0.35,
        "36-45岁": 0.20,
        "46-55岁": 0.12,
        "55岁以上": 0.08
    })
    
    occupations: List[str] = field(default_factory=lambda: [
        "学生", "软件工程师", "产品经理", "教师", "医生", "护士",
        "企业家", "自由职业者", "艺术家", "作家", "设计师",
        "公务员", "媒体从业者", "金融分析师", "会计师", "律师",
        "销售", "市场专员", "人力资源", "运营经理", "退休人员"
    ])
    
    education_levels: List[str] = field(default_factory=lambda: [
        "高中及以下", "大专", "本科", "硕士", "博士"
    ])
    
    education_distribution: Dict[str, float] = field(default_factory=lambda: {
        "高中及以下": 0.15,
        "大专": 0.20,
        "本科": 0.45,
        "硕士": 0.15,
        "博士": 0.05
    })
    
    locations: List[str] = field(default_factory=lambda: [
        "北京", "上海", "广州", "深圳", "杭州", "成都", "武汉",
        "南京", "西安", "重庆", "天津", "苏州", "其他城市"
    ])
    
    genders: List[str] = field(default_factory=lambda: [
        "男性", "女性", "其他"
    ])
    
    gender_distribution: Dict[str, float] = field(default_factory=lambda: {
        "男性": 0.48,
        "女性": 0.50,
        "其他": 0.02
    })


@dataclass
class AnalysisConfig:
    """分析算法配置"""
    sentiment_threshold_positive: float = 0.3
    sentiment_threshold_negative: float = -0.3
    
    controversy_threshold: float = 0.5
    polarization_threshold: float = 0.6
    
    viral_probability_threshold: float = 0.5
    
    trend_growth_threshold: float = 0.2
    trend_decline_threshold: float = -0.2
    
    sentiment_analysis_use_llm: bool = False
    opinion_clustering_method: str = "keyword"
    
    prediction_horizon: int = 10


@dataclass
class MemoryConfig:
    """记忆系统配置"""
    working_memory_capacity: int = 10
    long_term_memory_capacity: int = 1000
    
    memory_consolidation_threshold: float = 0.6
    emotional_memory_bonus: float = 0.3
    
    memory_decay_rate: float = 0.01
    
    persist_to_disk: bool = True
    persist_interval: int = 50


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
        self.analysis = self._load_analysis_config()
        self.memory = self._load_memory_config()
        self._initialized = True
    
    def _load_llm_config(self) -> LLMConfig:
        """加载LLM配置"""
        api_key = os.getenv("OPENAI_API_KEY", "")
        provider = os.getenv("LLM_PROVIDER", "openai").lower()
        
        if provider == "anthropic":
            api_key = os.getenv("ANTHROPIC_API_KEY", api_key)
            model = os.getenv("ANTHROPIC_MODEL", "claude-3-5-sonnet-20240620")
            api_base = ""
        elif provider in ["dashscope", "qwen", "aliyun"]:
            api_key = os.getenv("DASHSCOPE_API_KEY", api_key)
            model = os.getenv("QWEN_MODEL", "qwen-plus")
            api_base = ""
        else:
            model = os.getenv("LLM_MODEL", "gpt-3.5-turbo")
            api_base = os.getenv("OPENAI_API_BASE", "https://api.openai.com/v1")
        
        use_mock = os.getenv("USE_MOCK_LLM", "false").lower() in ["true", "1", "yes"]
        
        return LLMConfig(
            api_key=api_key,
            api_base=api_base,
            model=model,
            provider=provider,
            temperature=float(os.getenv("LLM_TEMPERATURE", "0.7")),
            max_tokens=int(os.getenv("LLM_MAX_TOKENS", "2000")),
            
            requests_per_minute=int(os.getenv("LLM_RPM", "60")),
            tokens_per_minute=int(os.getenv("LLM_TPM", "100000")),
            requests_per_day=int(os.getenv("LLM_RPD")) if os.getenv("LLM_RPD") else None,
            
            use_cache=os.getenv("LLM_USE_CACHE", "true").lower() in ["true", "1", "yes"],
            cache_size=int(os.getenv("LLM_CACHE_SIZE", "1000")),
            cache_ttl=int(os.getenv("LLM_CACHE_TTL", "3600")),
            
            use_rate_limit=os.getenv("LLM_USE_RATE_LIMIT", "true").lower() in ["true", "1", "yes"],
            max_retries=int(os.getenv("LLM_MAX_RETRIES", "5")),
            timeout=int(os.getenv("LLM_TIMEOUT", "120")),
            
            use_mock=use_mock,
            mock_delay=float(os.getenv("MOCK_DELAY", "0.1")),
            
            organization=os.getenv("OPENAI_ORGANIZATION")
        )
    
    def _load_system_config(self) -> SystemConfig:
        """加载系统配置"""
        return SystemConfig(
            max_agents=int(os.getenv("MAX_AGENTS", "100")),
            simulation_steps=int(os.getenv("SIMULATION_STEPS", "50")),
            
            log_level=os.getenv("LOG_LEVEL", "INFO"),
            log_file=os.getenv("LOG_FILE", "./logs/mirrorfish.log"),
            log_format=os.getenv("LOG_FORMAT", "detailed"),
            
            output_dir=os.getenv("OUTPUT_DIR", "./output"),
            checkpoint_dir=os.getenv("CHECKPOINT_DIR", "./checkpoints"),
            checkpoint_interval=int(os.getenv("CHECKPOINT_INTERVAL", "10")),
            auto_save=os.getenv("AUTO_SAVE", "true").lower() in ["true", "1", "yes"],
            
            enable_progress_bar=os.getenv("ENABLE_PROGRESS_BAR", "true").lower() in ["true", "1", "yes"],
            enable_visualization=os.getenv("ENABLE_VISUALIZATION", "true").lower() in ["true", "1", "yes"],
            
            max_concurrent_agents=int(os.getenv("MAX_CONCURRENT_AGENTS", "10")),
            agent_think_timeout=int(os.getenv("AGENT_THINK_TIMEOUT", "30")),
            
            database_url=os.getenv("DATABASE_URL", "sqlite:///mirrorfish.db"),
            use_database=os.getenv("USE_DATABASE", "false").lower() in ["true", "1", "yes"],
            
            debug_mode=os.getenv("DEBUG_MODE", "false").lower() in ["true", "1", "yes"],
            test_mode=os.getenv("TEST_MODE", "false").lower() in ["true", "1", "yes"]
        )
    
    def _load_analysis_config(self) -> AnalysisConfig:
        """加载分析配置"""
        return AnalysisConfig(
            sentiment_threshold_positive=float(os.getenv("SENTIMENT_POSITIVE_THRESHOLD", "0.3")),
            sentiment_threshold_negative=float(os.getenv("SENTIMENT_NEGATIVE_THRESHOLD", "-0.3")),
            
            controversy_threshold=float(os.getenv("CONTROVERSY_THRESHOLD", "0.5")),
            polarization_threshold=float(os.getenv("POLARIZATION_THRESHOLD", "0.6")),
            
            viral_probability_threshold=float(os.getenv("VIRAL_THRESHOLD", "0.5")),
            
            trend_growth_threshold=float(os.getenv("TREND_GROWTH_THRESHOLD", "0.2")),
            trend_decline_threshold=float(os.getenv("TREND_DECLINE_THRESHOLD", "-0.2")),
            
            sentiment_analysis_use_llm=os.getenv("SENTIMENT_USE_LLM", "false").lower() in ["true", "1", "yes"],
            opinion_clustering_method=os.getenv("CLUSTERING_METHOD", "keyword"),
            
            prediction_horizon=int(os.getenv("PREDICTION_HORIZON", "10"))
        )
    
    def _load_memory_config(self) -> MemoryConfig:
        """加载记忆配置"""
        return MemoryConfig(
            working_memory_capacity=int(os.getenv("WORKING_MEMORY_CAPACITY", "10")),
            long_term_memory_capacity=int(os.getenv("LONG_TERM_MEMORY_CAPACITY", "1000")),
            
            memory_consolidation_threshold=float(os.getenv("MEMORY_CONSOLIDATION_THRESHOLD", "0.6")),
            emotional_memory_bonus=float(os.getenv("EMOTIONAL_MEMORY_BONUS", "0.3")),
            
            memory_decay_rate=float(os.getenv("MEMORY_DECAY_RATE", "0.01")),
            
            persist_to_disk=os.getenv("MEMORY_PERSIST", "true").lower() in ["true", "1", "yes"],
            persist_interval=int(os.getenv("MEMORY_PERSIST_INTERVAL", "50"))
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
    
    def get_analysis_config(self) -> AnalysisConfig:
        """获取分析配置"""
        return self.analysis
    
    def get_memory_config(self) -> MemoryConfig:
        """获取记忆配置"""
        return self.memory
    
    def to_dict(self) -> Dict[str, Any]:
        """转换为字典"""
        return {
            "llm": {
                "provider": self.llm.provider,
                "model": self.llm.model,
                "temperature": self.llm.temperature,
                "max_tokens": self.llm.max_tokens,
                "use_mock": self.llm.use_mock
            },
            "system": {
                "max_agents": self.system.max_agents,
                "simulation_steps": self.system.simulation_steps,
                "log_level": self.system.log_level,
                "debug_mode": self.system.debug_mode
            },
            "analysis": {
                "sentiment_threshold_positive": self.analysis.sentiment_threshold_positive,
                "controversy_threshold": self.analysis.controversy_threshold
            },
            "memory": {
                "working_memory_capacity": self.memory.working_memory_capacity,
                "long_term_memory_capacity": self.memory.long_term_memory_capacity
            }
        }


config = ConfigManager()
