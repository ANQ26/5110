"""
社交媒体沙盒模块
包含沙盒环境、消息系统、传播机制
"""

from .message import Message, MessageType, MessageThread, SentimentLabel
from .social_network import (
    SocialNetwork, SocialConnection, InfluenceScore,
    ConnectionStrength, RelationshipType
)
from .sandbox import SocialSandbox, SimulationState, SimulationStep

__all__ = [
    "Message", "MessageType", "MessageThread", "SentimentLabel",
    "SocialNetwork", "SocialConnection", "InfluenceScore",
    "ConnectionStrength", "RelationshipType",
    "SocialSandbox", "SimulationState", "SimulationStep"
]
