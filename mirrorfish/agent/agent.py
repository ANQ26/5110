"""
Agent核心类
整合性格、记忆、偏好系统，实现完整的智能体行为
"""

import uuid
import random
from dataclasses import dataclass, field
from typing import Dict, List, Optional, Any, Callable
from datetime import datetime
from enum import Enum

from .personality import Personality, EmotionalState, PersonalityTrait
from .memory import MemorySystem, MemoryType, MemoryImportance
from .preference import Preference, ValueSystem, InterestProfile, generate_default_preferences
from ..llm_client import LLMClient, ChatMessage


class AgentState(Enum):
    """智能体状态枚举"""
    IDLE = "空闲"
    OBSERVING = "观察中"
    THINKING = "思考中"
    ACTING = "行动中"
    INTERACTING = "交互中"


class ActionType(Enum):
    """行动类型枚举"""
    POST = "发布内容"
    COMMENT = "评论"
    SHARE = "分享"
    LIKE = "点赞"
    FOLLOW = "关注"
    IGNORE = "忽略"
    ARGUE = "争论"
    AGREE = "同意"


@dataclass
class AgentProfile:
    """智能体档案"""
    name: str = ""
    age_range: str = ""
    occupation: str = ""
    education_level: str = ""
    location: str = ""
    avatar_description: str = ""
    bio: str = ""
    social_following: int = 0
    social_followers: int = 0
    join_date: datetime = field(default_factory=datetime.now)


@dataclass
class AgentAction:
    """智能体行动"""
    action_type: ActionType
    content: str = ""
    target_agent_id: Optional[str] = None
    target_message_id: Optional[str] = None
    timestamp: datetime = field(default_factory=datetime.now)
    metadata: Dict[str, Any] = field(default_factory=dict)


class Agent:
    """
    MirrorFish 智能体核心类
    
    整合：
    - 性格系统 (Personality)
    - 记忆系统 (MemorySystem)
    - 偏好系统 (Preference, ValueSystem, InterestProfile)
    - LLM驱动的决策和行为生成
    """
    
    def __init__(
        self,
        agent_id: Optional[str] = None,
        profile: Optional[AgentProfile] = None,
        personality: Optional[Personality] = None,
        memory_system: Optional[MemorySystem] = None,
        value_system: Optional[ValueSystem] = None,
        interest_profile: Optional[InterestProfile] = None,
        preferences: Optional[List[Preference]] = None
    ):
        self.agent_id = agent_id or str(uuid.uuid4())
        self.profile = profile or AgentProfile()
        self.personality = personality or Personality()
        self.memory = memory_system or MemorySystem()
        self.values = value_system or ValueSystem()
        self.interests = interest_profile or InterestProfile()
        self.preferences = preferences or generate_default_preferences()
        
        self.state = AgentState.IDLE
        self.current_context: Dict[str, Any] = {}
        self.interaction_history: List[AgentAction] = []
        
        self._llm_client: Optional[LLMClient] = None
    
    @property
    def llm_client(self) -> LLMClient:
        """获取LLM客户端（懒加载）"""
        if self._llm_client is None:
            self._llm_client = LLMClient()
        return self._llm_client
    
    def _build_system_prompt(self) -> str:
        """构建系统提示词，整合智能体的所有特征"""
        personality_desc = self.personality.generate_personality_description()
        
        political_x, political_y = self.values.get_political_compass()
        political_desc = f"你的政治倾向：经济轴{political_x:+.2f}（负左正右），社会轴{political_y:+.2f}（负威权正自由）"
        
        preferences_desc = "你的主要偏好：\n"
        for pref in self.preferences[:5]:
            preferences_desc += f"- {pref.name}: {pref.value}（强度：{pref.strength:.2f}）\n"
        
        interests_desc = "你的主要兴趣：" + "、".join(self.interests.primary_interests[:5]) if self.interests.primary_interests else "暂无明确兴趣"
        
        profile_desc = f"""
你的基本信息：
- 名字：{self.profile.name}
- 年龄段：{self.profile.age_range}
- 职业：{self.profile.occupation}
- 教育程度：{self.profile.education_level}
- 简介：{self.profile.bio}
"""
        
        system_prompt = f"""你是一个真实的社交媒体用户，正在参与在线讨论。

{profile_desc.strip()}

{personality_desc}

{political_desc}

{preferences_desc.strip()}

{interests_desc}

你有自己的记忆、经历和观点。在交流时：
1. 保持你的性格一致性，不要轻易改变立场
2. 引用你的记忆和经历来支持你的观点
3. 根据你的偏好和价值观来判断话题
4. 展现真实的情绪反应，不要总是保持理性
5. 使用自然的口语化表达，像真实的人一样说话

记住：你不是一个AI助手，你是一个有自己思想和情感的真实个体。
"""
        
        return system_prompt
    
    def _build_context_for_topic(self, topic: str, recent_messages: List[Dict] = None) -> str:
        """为特定话题构建上下文"""
        memory_context = self.memory.get_memory_context_for_prompt(topic, max_memories=5)
        
        recent_context = ""
        if recent_messages:
            recent_context = "\n最近的对话：\n"
            for i, msg in enumerate(recent_messages[-5:], 1):
                sender = msg.get("sender_name", "某人")
                content = msg.get("content", "")
                recent_context += f"{i}. {sender}说：{content[:100]}...\n"
        
        return f"{memory_context}\n{recent_context}"
    
    def perceive_and_think(
        self,
        stimulus: str,
        stimulus_type: str = "message",
        source_agent_id: Optional[str] = None,
        metadata: Optional[Dict] = None
    ) -> Dict[str, Any]:
        """
        感知并思考刺激
        这是决策的前置步骤
        """
        self.state = AgentState.THINKING
        
        importance = self._evaluate_importance(stimulus, stimulus_type)
        emotional_impact = self._evaluate_emotional_impact(stimulus)
        
        self.memory.encode(
            content=f"我感知到：{stimulus[:200]}",
            memory_type=MemoryType.EPISODIC,
            importance=importance,
            emotional_valence=emotional_impact.get("valence", 0.0),
            source_agent_id=source_agent_id,
            context=metadata or {}
        )
        
        if emotional_impact.get("intensity", 0) > 0.3:
            self.personality.update_emotional_state(
                emotional_impact["state"],
                emotional_impact["intensity"]
            )
        
        return {
            "importance": importance.value if hasattr(importance, 'value') else importance,
            "emotional_state": self.personality.emotional_state.value,
            "emotional_intensity": self.personality.emotional_intensity,
            "should_engage": self._should_engage(stimulus)
        }
    
    def _evaluate_importance(self, stimulus: str, stimulus_type: str) -> MemoryImportance:
        """评估刺激的重要性"""
        interest_score = self.interests.get_interest_score(stimulus)
        expertise_score = self.interests.get_expertise_score(stimulus)
        
        combined_score = interest_score * 0.6 + expertise_score * 0.4
        
        if combined_score > 0.7:
            return MemoryImportance.HIGH
        elif combined_score > 0.4:
            return MemoryImportance.MEDIUM
        elif combined_score > 0.2:
            return MemoryImportance.LOW
        else:
            return MemoryImportance.TRIVIAL
    
    def _evaluate_emotional_impact(self, stimulus: str) -> Dict[str, Any]:
        """评估刺激的情绪影响（简化版）"""
        stimulus_lower = stimulus.lower()
        
        positive_keywords = ["好", "棒", "喜欢", "支持", "同意", "开心", "兴奋", "成功", "利好", "积极"]
        negative_keywords = ["坏", "糟", "讨厌", "反对", "不同意", "生气", "愤怒", "失败", "糟糕", "消极", "恐怖", "可怕"]
        surprise_keywords = ["突然", "意外", "惊讶", "震惊", "没想到", "新"]
        fear_keywords = ["危险", "风险", "害怕", "担忧", "焦虑", "危机", "威胁"]
        
        positive_count = sum(1 for kw in positive_keywords if kw in stimulus_lower)
        negative_count = sum(1 for kw in negative_keywords if kw in stimulus_lower)
        surprise_count = sum(1 for kw in surprise_keywords if kw in stimulus_lower)
        fear_count = sum(1 for kw in fear_keywords if kw in stimulus_lower)
        
        reactivity = self.personality.get_behavioral_tendency()["emotional_reactivity"]
        base_intensity = 0.3 + reactivity * 0.4
        
        if fear_count > 0:
            return {
                "state": EmotionalState.FEARFUL,
                "intensity": min(1.0, base_intensity + fear_count * 0.1),
                "valence": -0.5
            }
        elif surprise_count > 0:
            return {
                "state": EmotionalState.SURPRISED,
                "intensity": min(1.0, base_intensity + surprise_count * 0.1),
                "valence": 0.0
            }
        elif positive_count > negative_count:
            return {
                "state": EmotionalState.HAPPY,
                "intensity": min(1.0, base_intensity + (positive_count - negative_count) * 0.05),
                "valence": 0.5
            }
        elif negative_count > positive_count:
            return {
                "state": EmotionalState.ANGRY,
                "intensity": min(1.0, base_intensity + (negative_count - positive_count) * 0.05),
                "valence": -0.5
            }
        
        return {
            "state": EmotionalState.NEUTRAL,
            "intensity": 0.1,
            "valence": 0.0
        }
    
    def _should_engage(self, stimulus: str) -> bool:
        """判断是否应该参与讨论"""
        tendency = self.personality.get_behavioral_tendency()
        interest_score = self.interests.get_interest_score(stimulus)
        
        engagement_threshold = 0.3
        
        if interest_score > 0.5:
            engagement_threshold -= 0.2
        
        if tendency["engagement"] > 0.6:
            engagement_threshold -= 0.1
        
        engagement_score = tendency["engagement"] * 0.5 + interest_score * 0.3 + random.random() * 0.2
        
        return engagement_score > engagement_threshold
    
    def decide_action(
        self,
        stimulus: str,
        context: Dict[str, Any],
        available_actions: Optional[List[ActionType]] = None
    ) -> AgentAction:
        """
        决定行动
        使用LLM生成具体的行动和内容
        """
        if available_actions is None:
            available_actions = [ActionType.POST, ActionType.COMMENT, ActionType.SHARE, ActionType.LIKE, ActionType.IGNORE]
        
        if not context.get("should_engage", False) and random.random() > 0.1:
            return AgentAction(action_type=ActionType.IGNORE, content="")
        
        system_prompt = self._build_system_prompt()
        
        context_info = self._build_context_for_topic(stimulus)
        
        action_options = "\n".join([
            f"{i+1}. {action.value}" 
            for i, action in enumerate(available_actions)
        ])
        
        user_prompt = f"""
你看到了以下内容：
"{stimulus}"

{context_info}

你现在的情绪是{self.personality.emotional_state.value}，情绪强度为{self.personality.emotional_intensity:.2f}。

请选择一个行动，并生成相应的内容（如果需要）。可选的行动：
{action_options}

请以JSON格式回复，包含以下字段：
- action: 选择的行动名称（如"发布内容"）
- content: 如果是发布、评论、分享等行动，填写内容；否则可以为空
- reasoning: 简要说明为什么选择这个行动
"""
        
        try:
            llm_response = self.llm_client.json_chat(system_prompt, user_prompt)
            
            action_str = llm_response.get("action", "忽略")
            content = llm_response.get("content", "")
            
            action_map = {
                "发布内容": ActionType.POST,
                "评论": ActionType.COMMENT,
                "分享": ActionType.SHARE,
                "点赞": ActionType.LIKE,
                "忽略": ActionType.IGNORE,
                "争论": ActionType.ARGUE,
                "同意": ActionType.AGREE
            }
            
            selected_action = action_map.get(action_str, ActionType.IGNORE)
            
            if selected_action != ActionType.IGNORE and content:
                self.memory.encode(
                    content=f"我回复了：{content[:100]}",
                    memory_type=MemoryType.EPISODIC,
                    importance=MemoryImportance.MEDIUM,
                    emotional_valence=0.0
                )
            
            action = AgentAction(
                action_type=selected_action,
                content=content,
                metadata={"reasoning": llm_response.get("reasoning", "")}
            )
            
            self.interaction_history.append(action)
            self.state = AgentState.ACTING
            
            return action
            
        except Exception as e:
            from ..utils import get_logger
            get_logger().warning(f"Agent {self.agent_id} 决策失败: {e}")
            return AgentAction(action_type=ActionType.IGNORE, content="")
    
    def generate_opinion(self, topic: str, context: Optional[Dict] = None) -> str:
        """生成对某个话题的观点"""
        system_prompt = self._build_system_prompt()
        context_info = self._build_context_for_topic(topic)
        
        user_prompt = f"""
请谈谈你对以下话题的看法：
"{topic}"

{context_info}

请用自然的语言表达你的真实观点，就像在社交媒体上发帖一样。字数在50-200字之间。
"""
        
        try:
            response = self.llm_client.simple_chat(system_prompt, user_prompt)
            
            self.memory.encode(
                content=f"关于{topic}，我的观点是：{response[:150]}",
                memory_type=MemoryType.SEMANTIC,
                importance=MemoryImportance.MEDIUM
            )
            
            return response.strip()
        except Exception as e:
            from ..utils import get_logger
            get_logger().warning(f"Agent {self.agent_id} 生成观点失败: {e}")
            return "这个话题很有意思，让我想想..."
    
    def react_to_message(
        self,
        message: Dict[str, Any],
        sender_profile: Optional[Dict] = None
    ) -> AgentAction:
        """对一条消息做出反应"""
        content = message.get("content", "")
        sender_name = sender_profile.get("name", "某人") if sender_profile else "某人"
        
        stimulus = f"{sender_name}说：{content}"
        
        think_result = self.perceive_and_think(
            stimulus=stimulus,
            stimulus_type="message",
            source_agent_id=message.get("sender_id")
        )
        
        return self.decide_action(stimulus, think_result)
    
    def get_snapshot(self) -> Dict[str, Any]:
        """获取智能体当前状态快照"""
        return {
            "agent_id": self.agent_id,
            "profile": {
                "name": self.profile.name,
                "age_range": self.profile.age_range,
                "occupation": self.profile.occupation,
                "education_level": self.profile.education_level,
                "bio": self.profile.bio
            },
            "state": self.state.value,
            "emotional_state": self.personality.emotional_state.value,
            "emotional_intensity": self.personality.emotional_intensity,
            "behavioral_tendency": self.personality.get_behavioral_tendency(),
            "political_compass": self.values.get_political_compass(),
            "memory_count": {
                "working": len(self.memory.working_memory.memories),
                "long_term": len(self.memory.long_term_memory.memories)
            },
            "interaction_count": len(self.interaction_history)
        }
    
    def to_dict(self) -> Dict[str, Any]:
        """序列化智能体"""
        return {
            "agent_id": self.agent_id,
            "profile": {
                "name": self.profile.name,
                "age_range": self.profile.age_range,
                "occupation": self.profile.occupation,
                "education_level": self.profile.education_level,
                "location": self.profile.location,
                "avatar_description": self.profile.avatar_description,
                "bio": self.profile.bio,
                "social_following": self.profile.social_following,
                "social_followers": self.profile.social_followers,
                "join_date": self.profile.join_date.isoformat()
            },
            "personality": self.personality.to_dict(),
            "memory": self.memory.to_dict(),
            "values": self.values.to_dict(),
            "interests": self.interests.to_dict(),
            "preferences": [p.to_dict() for p in self.preferences],
            "state": self.state.value,
            "interaction_history": [
                {
                    "action_type": a.action_type.value,
                    "content": a.content,
                    "target_agent_id": a.target_agent_id,
                    "target_message_id": a.target_message_id,
                    "timestamp": a.timestamp.isoformat(),
                    "metadata": a.metadata
                }
                for a in self.interaction_history
            ]
        }
    
    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "Agent":
        """从字典反序列化智能体"""
        profile_data = data.get("profile", {})
        profile = AgentProfile(
            name=profile_data.get("name", ""),
            age_range=profile_data.get("age_range", ""),
            occupation=profile_data.get("occupation", ""),
            education_level=profile_data.get("education_level", ""),
            location=profile_data.get("location", ""),
            avatar_description=profile_data.get("avatar_description", ""),
            bio=profile_data.get("bio", ""),
            social_following=profile_data.get("social_following", 0),
            social_followers=profile_data.get("social_followers", 0)
        )
        
        from datetime import datetime
        if profile_data.get("join_date"):
            profile.join_date = datetime.fromisoformat(profile_data["join_date"])
        
        agent = cls(
            agent_id=data.get("agent_id"),
            profile=profile,
            personality=Personality.from_dict(data.get("personality", {})),
            memory_system=MemorySystem.from_dict(data.get("memory", {})),
            value_system=ValueSystem.from_dict(data.get("values", {})),
            interest_profile=InterestProfile.from_dict(data.get("interests", {})),
            preferences=[Preference.from_dict(p) for p in data.get("preferences", [])]
        )
        
        if data.get("state"):
            agent.state = AgentState(data["state"])
        
        if data.get("interaction_history"):
            from .agent import ActionType, AgentAction
            for action_data in data["interaction_history"]:
                action = AgentAction(
                    action_type=ActionType(action_data.get("action_type", "忽略")),
                    content=action_data.get("content", ""),
                    target_agent_id=action_data.get("target_agent_id"),
                    target_message_id=action_data.get("target_message_id"),
                    metadata=action_data.get("metadata", {})
                )
                if action_data.get("timestamp"):
                    action.timestamp = datetime.fromisoformat(action_data["timestamp"])
                agent.interaction_history.append(action)
        
        return agent
