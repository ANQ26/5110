"""
性格系统模块
定义智能体的性格特征、情绪状态和行为倾向
"""

import random
from dataclasses import dataclass, field
from typing import Dict, List, Optional, Any
from enum import Enum


class PersonalityTrait(Enum):
    """性格特征枚举 - 基于大五人格模型"""
    OPENNESS = "开放性"
    CONSCIENTIOUSNESS = "尽责性"
    EXTRAVERSION = "外向性"
    AGREEABLENESS = "宜人性"
    NEUROTICISM = "神经质"


class EmotionalState(Enum):
    """情绪状态枚举"""
    HAPPY = "开心"
    SAD = "悲伤"
    ANGRY = "愤怒"
    FEARFUL = "恐惧"
    SURPRISED = "惊讶"
    DISGUSTED = "厌恶"
    NEUTRAL = "中性"
    EXCITED = "兴奋"
    ANXIOUS = "焦虑"
    CONFIDENT = "自信"
    DOUBTFUL = "怀疑"
    CURIOUS = "好奇"


@dataclass
class Personality:
    """
    性格类
    定义智能体的核心性格特征和行为倾向
    """
    traits: Dict[PersonalityTrait, float] = field(default_factory=dict)
    emotional_state: EmotionalState = EmotionalState.NEUTRAL
    emotional_intensity: float = 0.5
    core_beliefs: List[str] = field(default_factory=list)
    communication_style: str = "中性"
    decision_style: str = "平衡型"
    risk_tolerance: float = 0.5
    social_influence_susceptibility: float = 0.5
    
    def __post_init__(self):
        """初始化默认性格特征"""
        if not self.traits:
            self.traits = {
                PersonalityTrait.OPENNESS: random.uniform(0.1, 0.9),
                PersonalityTrait.CONSCIENTIOUSNESS: random.uniform(0.1, 0.9),
                PersonalityTrait.EXTRAVERSION: random.uniform(0.1, 0.9),
                PersonalityTrait.AGREEABLENESS: random.uniform(0.1, 0.9),
                PersonalityTrait.NEUROTICISM: random.uniform(0.1, 0.9)
            }
    
    def get_trait_value(self, trait: PersonalityTrait) -> float:
        """获取特定性格特征的值"""
        return self.traits.get(trait, 0.5)
    
    def update_emotional_state(
        self,
        new_state: EmotionalState,
        intensity: float,
        decay_factor: float = 0.8
    ):
        """
        更新情绪状态
        考虑情绪衰减效应
        """
        if intensity > self.emotional_intensity:
            self.emotional_state = new_state
            self.emotional_intensity = intensity
        else:
            self.emotional_intensity = self.emotional_intensity * decay_factor
            if self.emotional_intensity < 0.1:
                self.emotional_state = EmotionalState.NEUTRAL
                self.emotional_intensity = 0.0
    
    def get_behavioral_tendency(self) -> Dict[str, float]:
        """
        根据性格特征计算行为倾向
        返回: 参与度、传播意愿、争论倾向、接受新观点的程度
        """
        openness = self.get_trait_value(PersonalityTrait.OPENNESS)
        extraversion = self.get_trait_value(PersonalityTrait.EXTRAVERSION)
        agreeableness = self.get_trait_value(PersonalityTrait.AGREEABLENESS)
        neuroticism = self.get_trait_value(PersonalityTrait.NEUROTICISM)
        conscientiousness = self.get_trait_value(PersonalityTrait.CONSCIENTIOUSNESS)
        
        return {
            "engagement": extraversion * 0.7 + openness * 0.3,
            "spread_willingness": extraversion * 0.5 + agreeableness * 0.3 + 0.2,
            "argumentative_tendency": (1 - agreeableness) * 0.6 + neuroticism * 0.4,
            "openness_to_change": openness,
            "careful_analysis": conscientiousness,
            "emotional_reactivity": neuroticism,
            "social_influence_susceptibility": self.social_influence_susceptibility,
            "risk_tolerance": self.risk_tolerance
        }
    
    def generate_personality_description(self) -> str:
        """生成性格描述文本，用于LLM提示"""
        trait_descriptions = []
        for trait, value in self.traits.items():
            if value > 0.7:
                if trait == PersonalityTrait.OPENNESS:
                    trait_descriptions.append("你非常开放，乐于接受新观点和新体验")
                elif trait == PersonalityTrait.CONSCIENTIOUSNESS:
                    trait_descriptions.append("你非常尽责，做事有条理，深思熟虑")
                elif trait == PersonalityTrait.EXTRAVERSION:
                    trait_descriptions.append("你非常外向，喜欢社交，善于表达")
                elif trait == PersonalityTrait.AGREEABLENESS:
                    trait_descriptions.append("你非常友善，乐于助人，容易相处")
                elif trait == PersonalityTrait.NEUROTICISM:
                    trait_descriptions.append("你情绪较为敏感，容易焦虑和担忧")
            elif value < 0.3:
                if trait == PersonalityTrait.OPENNESS:
                    trait_descriptions.append("你比较传统，更喜欢熟悉的事物")
                elif trait == PersonalityTrait.CONSCIENTIOUSNESS:
                    trait_descriptions.append("你比较随性，不太拘泥于规则和计划")
                elif trait == PersonalityTrait.EXTRAVERSION:
                    trait_descriptions.append("你比较内向，喜欢独处和深度思考")
                elif trait == PersonalityTrait.AGREEABLENESS:
                    trait_descriptions.append("你比较独立，有自己的主见，不轻易妥协")
                elif trait == PersonalityTrait.NEUROTICISM:
                    trait_descriptions.append("你情绪稳定，不易焦虑")
        
        if not trait_descriptions:
            trait_descriptions.append("你性格平衡，没有特别极端的性格特征")
        
        beliefs_str = "你的核心信念：" + "、".join(self.core_beliefs) if self.core_beliefs else ""
        
        description = f"""
你是一个具有独特性格的人。
{' '.join(trait_descriptions)}
{beliefs_str}
你目前的情绪状态是{self.emotional_state.value}，情绪强度为{self.emotional_intensity:.2f}（0-1）。
你倾向于用{self.communication_style}的方式与人交流，决策风格是{self.decision_style}。
"""
        
        return description.strip()
    
    def to_dict(self) -> Dict[str, Any]:
        """转换为字典格式"""
        return {
            "traits": {t.value: v for t, v in self.traits.items()},
            "emotional_state": self.emotional_state.value,
            "emotional_intensity": self.emotional_intensity,
            "core_beliefs": self.core_beliefs,
            "communication_style": self.communication_style,
            "decision_style": self.decision_style,
            "risk_tolerance": self.risk_tolerance,
            "social_influence_susceptibility": self.social_influence_susceptibility
        }
    
    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "Personality":
        """从字典创建实例"""
        traits = {
            PersonalityTrait(k): v 
            for k, v in data.get("traits", {}).items()
        }
        emotional_state = EmotionalState(data.get("emotional_state", "中性"))
        
        return cls(
            traits=traits,
            emotional_state=emotional_state,
            emotional_intensity=data.get("emotional_intensity", 0.5),
            core_beliefs=data.get("core_beliefs", []),
            communication_style=data.get("communication_style", "中性"),
            decision_style=data.get("decision_style", "平衡型"),
            risk_tolerance=data.get("risk_tolerance", 0.5),
            social_influence_susceptibility=data.get("social_influence_susceptibility", 0.5)
        )
