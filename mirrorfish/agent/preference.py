"""
偏好系统模块
定义智能体的价值观、兴趣偏好和决策倾向
"""

import random
from dataclasses import dataclass, field
from typing import Dict, List, Optional, Any, Tuple
from enum import Enum


class PreferenceType(Enum):
    """偏好类型枚举"""
    POLITICAL = "政治偏好"
    ECONOMIC = "经济偏好"
    SOCIAL = "社会偏好"
    TECHNOLOGICAL = "技术偏好"
    ENVIRONMENTAL = "环境偏好"
    CULTURAL = "文化偏好"
    LIFESTYLE = "生活方式偏好"


class ValueAxis(Enum):
    """价值观轴枚举 - 基于政治罗盘模型"""
    ECONOMIC_LEFT_RIGHT = "经济左右"
    SOCIAL_AUTHORITARIAN_LIBERTARIAN = "社会威权-自由"


@dataclass
class Preference:
    """
    单个偏好条目
    """
    name: str
    preference_type: PreferenceType
    strength: float = 0.5
    value: str = "中立"
    related_topics: List[str] = field(default_factory=list)
    source: str = "固有偏好"
    
    def get_alignment_score(self, topic: str) -> float:
        """计算对某个话题的偏好对齐分数"""
        topic_lower = topic.lower()
        for related in self.related_topics:
            if related.lower() in topic_lower or topic_lower in related.lower():
                return self.strength
        return 0.0
    
    def to_dict(self) -> Dict[str, Any]:
        """转换为字典格式"""
        return {
            "name": self.name,
            "preference_type": self.preference_type.value,
            "strength": self.strength,
            "value": self.value,
            "related_topics": self.related_topics,
            "source": self.source
        }
    
    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "Preference":
        """从字典创建实例"""
        return cls(
            name=data["name"],
            preference_type=PreferenceType(data.get("preference_type", "政治偏好")),
            strength=data.get("strength", 0.5),
            value=data.get("value", "中立"),
            related_topics=data.get("related_topics", []),
            source=data.get("source", "固有偏好")
        )


@dataclass
class ValueSystem:
    """
    价值观系统
    定义智能体的核心价值观和道德框架
    """
    core_values: List[str] = field(default_factory=list)
    value_axes: Dict[ValueAxis, float] = field(default_factory=dict)
    moral_foundations: Dict[str, float] = field(default_factory=dict)
    
    def __post_init__(self):
        """初始化默认价值观"""
        if not self.value_axes:
            self.value_axes = {
                ValueAxis.ECONOMIC_LEFT_RIGHT: random.uniform(-1.0, 1.0),
                ValueAxis.SOCIAL_AUTHORITARIAN_LIBERTARIAN: random.uniform(-1.0, 1.0)
            }
        
        if not self.moral_foundations:
            self.moral_foundations = {
                "关怀": random.uniform(0.0, 1.0),
                "公平": random.uniform(0.0, 1.0),
                "忠诚": random.uniform(0.0, 1.0),
                "权威": random.uniform(0.0, 1.0),
                "纯洁": random.uniform(0.0, 1.0)
            }
    
    def get_political_compass(self) -> Tuple[float, float]:
        """获取政治罗盘坐标"""
        economic = self.value_axes.get(ValueAxis.ECONOMIC_LEFT_RIGHT, 0.0)
        social = self.value_axes.get(ValueAxis.SOCIAL_AUTHORITARIAN_LIBERTARIAN, 0.0)
        return (economic, social)
    
    def get_moral_orientation_description(self) -> str:
        """获取道德取向描述"""
        dominant = max(self.moral_foundations.items(), key=lambda x: x[1])
        return f"你的道德观主要受{dominant[0]}价值观驱动（强度：{dominant[1]:.2f}）"
    
    def evaluate_morality(self, action_description: str) -> float:
        """评估某个行为的道德程度（简化版）"""
        keywords = {
            "伤害": -0.8, "帮助": 0.8,
            "欺骗": -0.7, "诚实": 0.7,
            "背叛": -0.9, "忠诚": 0.9,
            "服从": 0.5, "反抗": -0.5,
            "污染": -0.6, "净化": 0.6
        }
        
        score = 0.0
        action_lower = action_description.lower()
        
        for keyword, weight in keywords.items():
            if keyword in action_lower:
                score += weight
        
        return max(-1.0, min(1.0, score))
    
    def to_dict(self) -> Dict[str, Any]:
        """转换为字典格式"""
        return {
            "core_values": self.core_values,
            "value_axes": {k.value: v for k, v in self.value_axes.items()},
            "moral_foundations": self.moral_foundations
        }
    
    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "ValueSystem":
        """从字典创建实例"""
        vs = cls()
        vs.core_values = data.get("core_values", [])
        vs.value_axes = {
            ValueAxis(k): v 
            for k, v in data.get("value_axes", {}).items()
        }
        vs.moral_foundations = data.get("moral_foundations", {})
        return vs


@dataclass
class InterestProfile:
    """
    兴趣档案
    定义智能体的兴趣领域和关注话题
    """
    primary_interests: List[str] = field(default_factory=list)
    secondary_interests: List[str] = field(default_factory=list)
    disliked_topics: List[str] = field(default_factory=list)
    expertise_areas: Dict[str, float] = field(default_factory=dict)
    media_consumption_habits: Dict[str, float] = field(default_factory=dict)
    
    def __post_init__(self):
        """初始化默认兴趣"""
        if not self.media_consumption_habits:
            self.media_consumption_habits = {
                "社交媒体": random.uniform(0.2, 0.9),
                "新闻网站": random.uniform(0.1, 0.8),
                "视频平台": random.uniform(0.3, 0.95),
                "论坛社区": random.uniform(0.1, 0.7),
                "博客文章": random.uniform(0.1, 0.6)
            }
    
    def get_interest_score(self, topic: str) -> float:
        """计算对某个话题的兴趣分数"""
        topic_lower = topic.lower()
        
        for interest in self.primary_interests:
            if interest.lower() in topic_lower or topic_lower in interest.lower():
                return 0.9
        
        for interest in self.secondary_interests:
            if interest.lower() in topic_lower or topic_lower in interest.lower():
                return 0.5
        
        for disliked in self.disliked_topics:
            if disliked.lower() in topic_lower:
                return -0.3
        
        return 0.2
    
    def get_expertise_score(self, topic: str) -> float:
        """获取对某个话题的专业程度"""
        topic_lower = topic.lower()
        max_score = 0.0
        
        for area, score in self.expertise_areas.items():
            if area.lower() in topic_lower:
                max_score = max(max_score, score)
        
        return max_score
    
    def should_engage(self, topic: str) -> bool:
        """判断是否应该参与某个话题"""
        interest_score = self.get_interest_score(topic)
        return interest_score > 0.1 or random.random() < 0.1
    
    def to_dict(self) -> Dict[str, Any]:
        """转换为字典格式"""
        return {
            "primary_interests": self.primary_interests,
            "secondary_interests": self.secondary_interests,
            "disliked_topics": self.disliked_topics,
            "expertise_areas": self.expertise_areas,
            "media_consumption_habits": self.media_consumption_habits
        }
    
    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "InterestProfile":
        """从字典创建实例"""
        ip = cls()
        ip.primary_interests = data.get("primary_interests", [])
        ip.secondary_interests = data.get("secondary_interests", [])
        ip.disliked_topics = data.get("disliked_topics", [])
        ip.expertise_areas = data.get("expertise_areas", {})
        ip.media_consumption_habits = data.get("media_consumption_habits", {})
        return ip


def generate_default_preferences() -> List[Preference]:
    """生成默认偏好列表"""
    preferences_data = [
        {
            "name": "政府监管态度",
            "type": PreferenceType.POLITICAL,
            "values": ["支持强监管", "支持有限监管", "支持自由放任"],
            "topics": ["监管", "政府", "干预", "市场", "自由"]
        },
        {
            "name": "经济分配偏好",
            "type": PreferenceType.ECONOMIC,
            "values": ["支持再分配", "支持机会平等", "支持自由市场"],
            "topics": ["税收", "福利", "贫富差距", "分配", "公平"]
        },
        {
            "name": "技术态度",
            "type": PreferenceType.TECHNOLOGICAL,
            "values": ["技术乐观主义", "技术谨慎", "技术悲观主义"],
            "topics": ["AI", "人工智能", "技术", "创新", "自动化"]
        },
        {
            "name": "环境保护态度",
            "type": PreferenceType.ENVIRONMENTAL,
            "values": ["环保优先", "平衡发展", "发展优先"],
            "topics": ["环境", "气候", "绿色", "低碳", "排放"]
        },
        {
            "name": "社会议题态度",
            "type": PreferenceType.SOCIAL,
            "values": ["进步主义", "保守主义", "自由主义"],
            "topics": ["社会", "平等", "传统", "变革", "自由"]
        }
    ]
    
    preferences = []
    for data in preferences_data:
        value = random.choice(data["values"])
        strength = random.uniform(0.3, 0.9)
        
        preferences.append(Preference(
            name=data["name"],
            preference_type=data["type"],
            strength=strength,
            value=value,
            related_topics=data["topics"]
        ))
    
    return preferences
