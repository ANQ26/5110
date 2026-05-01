"""
氛围编程模块
通过代码生成具备独立性格的智能体群体
"""

from .generator import (
    AgentGenerator, AtmosphereTemplate, PersonalityArchetype,
    ArchetypeCategory, create_agent_generator
)
from .diversity import DiversityController, PopulationDiversityMetrics

__all__ = [
    "AgentGenerator", "AtmosphereTemplate", "PersonalityArchetype",
    "ArchetypeCategory", "create_agent_generator",
    "DiversityController", "PopulationDiversityMetrics"
]
