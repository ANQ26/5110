"""
MirrorFish - 群体智能预测系统
基于氛围编程思想的社交媒体舆论模拟与预测平台
"""

__version__ = "0.1.0"
__author__ = "MirrorFish Team"

from .config import ConfigManager, LLMConfig, SystemConfig
from .llm_client import LLMClient, ChatMessage, LLMResponse
from .agent import (
    Agent, AgentProfile, AgentState, ActionType, AgentAction,
    Personality, EmotionalState, PersonalityTrait,
    MemorySystem, MemoryType, MemoryImportance,
    ValueSystem, InterestProfile, Preference, PreferenceType
)
from .sandbox import (
    SocialSandbox, SimulationState, SimulationStep,
    Message, MessageType, MessageThread, SentimentLabel,
    SocialNetwork, ConnectionStrength, RelationshipType
)
from .atmosphere import (
    AgentGenerator, AtmosphereTemplate, PersonalityArchetype,
    ArchetypeCategory, DiversityController, PopulationDiversityMetrics,
    create_agent_generator
)
from .analysis import (
    SentimentAnalyzer, SentimentTrend,
    OpinionAnalyzer, OpinionCluster, OpinionShift,
    PredictionEngine, ViralPredictor, ControversyPredictor,
    TrendAnalyzer, TrendDetector, TrendForecast, TrendStrength
)
from .report import (
    ReportGenerator, PredictionReport, ReportSection, ReportPriority,
    ReportFormatter, ExportFormat
)
from .utils import get_logger, set_log_level, save_to_json, load_from_json, generate_id

__all__ = [
    "__version__",
    "ConfigManager", "LLMConfig", "SystemConfig",
    "LLMClient", "ChatMessage", "LLMResponse",
    "Agent", "AgentProfile", "AgentState", "ActionType", "AgentAction",
    "Personality", "EmotionalState", "PersonalityTrait",
    "MemorySystem", "MemoryType", "MemoryImportance",
    "ValueSystem", "InterestProfile", "Preference", "PreferenceType",
    "SocialSandbox", "SimulationState", "SimulationStep",
    "Message", "MessageType", "MessageThread", "SentimentLabel",
    "SocialNetwork", "ConnectionStrength", "RelationshipType",
    "AgentGenerator", "AtmosphereTemplate", "PersonalityArchetype",
    "ArchetypeCategory", "DiversityController", "PopulationDiversityMetrics",
    "create_agent_generator",
    "SentimentAnalyzer", "SentimentTrend",
    "OpinionAnalyzer", "OpinionCluster", "OpinionShift",
    "PredictionEngine", "ViralPredictor", "ControversyPredictor",
    "TrendAnalyzer", "TrendDetector", "TrendForecast", "TrendStrength",
    "ReportGenerator", "PredictionReport", "ReportSection", "ReportPriority",
    "ReportFormatter", "ExportFormat",
    "get_logger", "set_log_level", "save_to_json", "load_from_json", "generate_id"
]
