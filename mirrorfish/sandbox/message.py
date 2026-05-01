"""
消息系统模块
定义消息结构、消息类型和消息线程
"""

import uuid
from dataclasses import dataclass, field
from typing import Dict, List, Optional, Any
from datetime import datetime
from enum import Enum


class MessageType(Enum):
    """消息类型枚举"""
    POST = "帖子"
    COMMENT = "评论"
    SHARE = "分享"
    REPLY = "回复"
    MENTION = "提及"
    DIRECT_MESSAGE = "私信"
    NEWS_FEED = "新闻推送"
    SEED = "种子信息"


class SentimentLabel(Enum):
    """情绪标签枚举"""
    VERY_POSITIVE = "非常正面"
    POSITIVE = "正面"
    NEUTRAL = "中性"
    NEGATIVE = "负面"
    VERY_NEGATIVE = "非常负面"


@dataclass
class Message:
    """
    消息类
    表示沙盒中的一条消息（帖子、评论等）
    """
    message_id: str = field(default_factory=lambda: str(uuid.uuid4()))
    message_type: MessageType = MessageType.POST
    sender_id: str = ""
    sender_name: str = ""
    
    content: str = ""
    raw_content: str = ""
    
    parent_message_id: Optional[str] = None
    thread_id: Optional[str] = None
    root_message_id: Optional[str] = None
    
    created_at: datetime = field(default_factory=datetime.now)
    updated_at: datetime = field(default_factory=datetime.now)
    
    sentiment: SentimentLabel = SentimentLabel.NEUTRAL
    sentiment_score: float = 0.0
    controversy_score: float = 0.0
    
    engagement: Dict[str, int] = field(default_factory=lambda: {
        "likes": 0,
        "shares": 0,
        "comments": 0,
        "mentions": 0
    })
    
    hashtags: List[str] = field(default_factory=list)
    mentions: List[str] = field(default_factory=list)
    topics: List[str] = field(default_factory=list)
    
    visibility: str = "public"
    metadata: Dict[str, Any] = field(default_factory=dict)
    
    reach_estimate: int = 0
    viral_potential: float = 0.0
    
    def add_engagement(self, engagement_type: str, count: int = 1):
        """添加互动数据"""
        if engagement_type in self.engagement:
            self.engagement[engagement_type] += count
        self.updated_at = datetime.now()
    
    def get_total_engagement(self) -> int:
        """获取总互动数"""
        return sum(self.engagement.values())
    
    def calculate_viral_potential(self, network_density: float = 0.5) -> float:
        """计算病毒式传播潜力"""
        total_engagement = self.get_total_engagement()
        
        engagement_factor = min(1.0, total_engagement / 100)
        
        if self.sentiment in [SentimentLabel.VERY_POSITIVE, SentimentLabel.VERY_NEGATIVE]:
            sentiment_factor = 1.2
        elif self.sentiment in [SentimentLabel.POSITIVE, SentimentLabel.NEGATIVE]:
            sentiment_factor = 1.0
        else:
            sentiment_factor = 0.7
        
        controversy_factor = 0.5 + self.controversy_score * 0.5
        
        viral_score = (
            engagement_factor * 0.4 +
            sentiment_factor * 0.3 +
            controversy_factor * 0.2 +
            network_density * 0.1
        )
        
        self.viral_potential = min(1.0, viral_score)
        return self.viral_potential
    
    def to_dict(self) -> Dict[str, Any]:
        """转换为字典格式"""
        return {
            "message_id": self.message_id,
            "message_type": self.message_type.value,
            "sender_id": self.sender_id,
            "sender_name": self.sender_name,
            "content": self.content,
            "raw_content": self.raw_content,
            "parent_message_id": self.parent_message_id,
            "thread_id": self.thread_id,
            "root_message_id": self.root_message_id,
            "created_at": self.created_at.isoformat(),
            "updated_at": self.updated_at.isoformat(),
            "sentiment": self.sentiment.value,
            "sentiment_score": self.sentiment_score,
            "controversy_score": self.controversy_score,
            "engagement": self.engagement.copy(),
            "hashtags": self.hashtags.copy(),
            "mentions": self.mentions.copy(),
            "topics": self.topics.copy(),
            "visibility": self.visibility,
            "metadata": self.metadata.copy(),
            "reach_estimate": self.reach_estimate,
            "viral_potential": self.viral_potential
        }
    
    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "Message":
        """从字典创建实例"""
        msg = cls(
            message_id=data.get("message_id", str(uuid.uuid4())),
            message_type=MessageType(data.get("message_type", "帖子")),
            sender_id=data.get("sender_id", ""),
            sender_name=data.get("sender_name", ""),
            content=data.get("content", ""),
            raw_content=data.get("raw_content", ""),
            parent_message_id=data.get("parent_message_id"),
            thread_id=data.get("thread_id"),
            root_message_id=data.get("root_message_id"),
            sentiment=SentimentLabel(data.get("sentiment", "中性")),
            sentiment_score=data.get("sentiment_score", 0.0),
            controversy_score=data.get("controversy_score", 0.0),
            visibility=data.get("visibility", "public"),
            reach_estimate=data.get("reach_estimate", 0),
            viral_potential=data.get("viral_potential", 0.0)
        )
        
        msg.engagement = data.get("engagement", msg.engagement.copy())
        msg.hashtags = data.get("hashtags", msg.hashtags.copy())
        msg.mentions = data.get("mentions", msg.mentions.copy())
        msg.topics = data.get("topics", msg.topics.copy())
        msg.metadata = data.get("metadata", msg.metadata.copy())
        
        from datetime import datetime
        if data.get("created_at"):
            msg.created_at = datetime.fromisoformat(data["created_at"])
        if data.get("updated_at"):
            msg.updated_at = datetime.fromisoformat(data["updated_at"])
        
        return msg


@dataclass
class MessageThread:
    """
    消息线程
    表示一个讨论线程（如帖子及其所有评论）
    """
    thread_id: str = field(default_factory=lambda: str(uuid.uuid4()))
    root_message_id: str = ""
    topic: str = ""
    
    messages: Dict[str, Message] = field(default_factory=dict)
    message_order: List[str] = field(default_factory=list)
    
    created_at: datetime = field(default_factory=datetime.now)
    last_activity_at: datetime = field(default_factory=datetime.now)
    
    sentiment_distribution: Dict[SentimentLabel, int] = field(default_factory=lambda: {
        SentimentLabel.VERY_POSITIVE: 0,
        SentimentLabel.POSITIVE: 0,
        SentimentLabel.NEUTRAL: 0,
        SentimentLabel.NEGATIVE: 0,
        SentimentLabel.VERY_NEGATIVE: 0
    })
    
    engagement_summary: Dict[str, int] = field(default_factory=lambda: {
        "total_messages": 0,
        "unique_participants": 0,
        "total_likes": 0,
        "total_shares": 0
    })
    
    controversy_level: float = 0.0
    polarization_score: float = 0.0
    
    def add_message(self, message: Message):
        """添加消息到线程"""
        if message.message_id in self.messages:
            return
        
        self.messages[message.message_id] = message
        self.message_order.append(message.message_id)
        self.last_activity_at = message.created_at
        
        self.sentiment_distribution[message.sentiment] += 1
        self.engagement_summary["total_messages"] += 1
        
        for key in ["likes", "shares", "comments"]:
            self.engagement_summary[f"total_{key}"] += message.engagement.get(key, 0)
        
        participants = set(m.sender_id for m in self.messages.values())
        self.engagement_summary["unique_participants"] = len(participants)
        
        self._calculate_controversy()
        self._calculate_polarization()
    
    def _calculate_controversy(self):
        """计算争议程度"""
        positive = (self.sentiment_distribution[SentimentLabel.VERY_POSITIVE] + 
                   self.sentiment_distribution[SentimentLabel.POSITIVE])
        negative = (self.sentiment_distribution[SentimentLabel.VERY_NEGATIVE] + 
                   self.sentiment_distribution[SentimentLabel.NEGATIVE])
        neutral = self.sentiment_distribution[SentimentLabel.NEUTRAL]
        total = positive + negative + neutral
        
        if total == 0:
            self.controversy_level = 0.0
            return
        
        if positive == 0 or negative == 0:
            self.controversy_level = 0.0
        else:
            balance = 1.0 - abs(positive - negative) / max(positive, negative)
            non_neutral_ratio = (positive + negative) / total
            self.controversy_level = balance * non_neutral_ratio
    
    def _calculate_polarization(self):
        """计算两极分化程度"""
        very_pos = self.sentiment_distribution[SentimentLabel.VERY_POSITIVE]
        very_neg = self.sentiment_distribution[SentimentLabel.VERY_NEGATIVE]
        total = sum(self.sentiment_distribution.values())
        
        if total == 0:
            self.polarization_score = 0.0
            return
        
        extreme_ratio = (very_pos + very_neg) / total
        
        if very_pos + very_neg == 0:
            balance = 0.0
        else:
            balance = 1.0 - abs(very_pos - very_neg) / max(very_pos, very_neg)
        
        self.polarization_score = extreme_ratio * balance
    
    def get_messages_in_order(self) -> List[Message]:
        """按顺序获取所有消息"""
        return [self.messages[mid] for mid in self.message_order if mid in self.messages]
    
    def get_replies_to(self, message_id: str) -> List[Message]:
        """获取对某条消息的回复"""
        return [
            msg for msg in self.messages.values()
            if msg.parent_message_id == message_id
        ]
    
    def to_dict(self) -> Dict[str, Any]:
        """转换为字典格式"""
        return {
            "thread_id": self.thread_id,
            "root_message_id": self.root_message_id,
            "topic": self.topic,
            "messages": {k: v.to_dict() for k, v in self.messages.items()},
            "message_order": self.message_order.copy(),
            "created_at": self.created_at.isoformat(),
            "last_activity_at": self.last_activity_at.isoformat(),
            "sentiment_distribution": {k.value: v for k, v in self.sentiment_distribution.items()},
            "engagement_summary": self.engagement_summary.copy(),
            "controversy_level": self.controversy_level,
            "polarization_score": self.polarization_score
        }
    
    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "MessageThread":
        """从字典创建实例"""
        thread = cls(
            thread_id=data.get("thread_id", str(uuid.uuid4())),
            root_message_id=data.get("root_message_id", ""),
            topic=data.get("topic", ""),
            controversy_level=data.get("controversy_level", 0.0),
            polarization_score=data.get("polarization_score", 0.0)
        )
        
        thread.messages = {
            k: Message.from_dict(v) 
            for k, v in data.get("messages", {}).items()
        }
        thread.message_order = data.get("message_order", [])
        thread.engagement_summary = data.get("engagement_summary", thread.engagement_summary.copy())
        
        if data.get("sentiment_distribution"):
            thread.sentiment_distribution = {
                SentimentLabel(k): v 
                for k, v in data["sentiment_distribution"].items()
            }
        
        from datetime import datetime
        if data.get("created_at"):
            thread.created_at = datetime.fromisoformat(data["created_at"])
        if data.get("last_activity_at"):
            thread.last_activity_at = datetime.fromisoformat(data["last_activity_at"])
        
        return thread
