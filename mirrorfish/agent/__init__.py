"""
智能体模块
包含Agent核心类、性格系统、记忆系统、偏好系统
"""

from .personality import Personality, PersonalityTrait, EmotionalState
from .memory import (
    Memory, MemoryType, MemoryImportance,
    MemorySystem, WorkingMemory, LongTermMemory
)
from .preference import Preference, PreferenceType, ValueSystem, InterestProfile
from .agent import Agent, AgentState, AgentProfile, ActionType, AgentAction

__all__ = [
    "Personality", "PersonalityTrait", "EmotionalState",
    "Memory", "MemoryType", "MemoryImportance",
    "MemorySystem", "WorkingMemory", "LongTermMemory",
    "Preference", "PreferenceType", "ValueSystem", "InterestProfile",
    "Agent", "AgentState", "AgentProfile", "ActionType", "AgentAction"
]
