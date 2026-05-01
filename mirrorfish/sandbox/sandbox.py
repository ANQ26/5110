"""
社交媒体沙盒核心模块
实现完整的模拟环境和交互机制
"""

import uuid
import random
from dataclasses import dataclass, field
from typing import Dict, List, Optional, Any, Set, Callable
from datetime import datetime
from enum import Enum
from collections import defaultdict

from .message import Message, MessageType, MessageThread, SentimentLabel
from .social_network import SocialNetwork, ConnectionStrength, RelationshipType
from ..agent import Agent, AgentProfile, ActionType
from ..utils import get_logger


class SimulationState(Enum):
    """模拟状态枚举"""
    INITIALIZED = "已初始化"
    RUNNING = "运行中"
    PAUSED = "已暂停"
    COMPLETED = "已完成"
    ERROR = "错误"


@dataclass
class SimulationStep:
    """模拟步骤记录"""
    step_number: int
    timestamp: datetime = field(default_factory=datetime.now)
    
    messages_generated: int = 0
    comments_made: int = 0
    shares_made: int = 0
    agents_active: int = 0
    
    sentiment_summary: Dict[str, float] = field(default_factory=lambda: {
        "positive": 0.0,
        "neutral": 0.0,
        "negative": 0.0
    })
    
    topic_activity: Dict[str, int] = field(default_factory=dict)
    engagement_stats: Dict[str, int] = field(default_factory=dict)
    
    metadata: Dict[str, Any] = field(default_factory=dict)


class SocialSandbox:
    """
    社交媒体沙盒
    整合所有组件，实现完整的舆论模拟
    """
    
    def __init__(
        self,
        name: str = "MirrorFish_Sandbox",
        max_agents: int = 100,
        max_messages: int = 10000
    ):
        self.name = name
        self.sandbox_id = str(uuid.uuid4())
        
        self.max_agents = max_agents
        self.max_messages = max_messages
        
        self.agents: Dict[str, Agent] = {}
        self.network = SocialNetwork()
        
        self.messages: Dict[str, Message] = {}
        self.threads: Dict[str, MessageThread] = {}
        
        self.current_step: int = 0
        self.simulation_steps: List[SimulationStep] = []
        self.state = SimulationState.INITIALIZED
        
        self.topic_popularity: Dict[str, int] = defaultdict(int)
        self.hashtag_popularity: Dict[str, int] = defaultdict(int)
        
        self.seed_messages: List[Message] = []
        
        self._logger = get_logger()
        self._running = False
    
    def add_agent(self, agent: Agent) -> bool:
        """添加智能体到沙盒"""
        if len(self.agents) >= self.max_agents:
            self._logger.warning(f"沙盒已满，无法添加更多智能体（当前：{len(self.agents)}）")
            return False
        
        if agent.agent_id in self.agents:
            self._logger.warning(f"智能体 {agent.agent_id} 已存在")
            return False
        
        self.agents[agent.agent_id] = agent
        self.network.register_agent(agent.agent_id)
        
        self._logger.info(f"添加智能体: {agent.profile.name} ({agent.agent_id})")
        return True
    
    def remove_agent(self, agent_id: str) -> bool:
        """从沙盒移除智能体"""
        if agent_id not in self.agents:
            return False
        
        del self.agents[agent_id]
        return True
    
    def get_agent(self, agent_id: str) -> Optional[Agent]:
        """获取智能体"""
        return self.agents.get(agent_id)
    
    def get_all_agents(self) -> List[Agent]:
        """获取所有智能体"""
        return list(self.agents.values())
    
    def connect_agents(
        self,
        from_agent_id: str,
        to_agent_id: str,
        relationship_type: RelationshipType = RelationshipType.FOLLOWER,
        strength: ConnectionStrength = ConnectionStrength.WEAK
    ) -> bool:
        """建立智能体之间的连接"""
        if from_agent_id not in self.agents or to_agent_id not in self.agents:
            return False
        
        self.network.connect(from_agent_id, to_agent_id, relationship_type, strength)
        
        if relationship_type == RelationshipType.MUTUAL:
            self.network.connect(to_agent_id, from_agent_id, relationship_type, strength)
        
        return True
    
    def inject_seed_message(
        self,
        content: str,
        topics: Optional[List[str]] = None,
        hashtags: Optional[List[str]] = None,
        source_agent_id: Optional[str] = None,
        visibility: str = "public"
    ) -> Message:
        """
        注入种子信息
        这是模拟的起点，代表现实世界的政策、新闻等
        """
        sender_name = "系统"
        if source_agent_id and source_agent_id in self.agents:
            sender_name = self.agents[source_agent_id].profile.name
        else:
            source_agent_id = "system"
        
        message = Message(
            message_type=MessageType.SEED,
            sender_id=source_agent_id,
            sender_name=sender_name,
            content=content,
            raw_content=content,
            topics=topics or [],
            hashtags=hashtags or [],
            visibility=visibility,
            metadata={"is_seed": True}
        )
        
        self.messages[message.message_id] = message
        self.seed_messages.append(message)
        
        thread = MessageThread(
            root_message_id=message.message_id,
            topic=" | ".join(topics) if topics else "种子话题"
        )
        thread.add_message(message)
        self.threads[thread.thread_id] = thread
        
        for topic in topics or []:
            self.topic_popularity[topic] += 1
        
        self._logger.info(f"注入种子信息: {content[:50]}...")
        self._logger.info(f"  话题: {topics}")
        
        return message
    
    def get_feed_for_agent(self, agent_id: str, limit: int = 20) -> List[Message]:
        """
        获取智能体的时间线/信息流
        基于社交连接、兴趣、影响力等因素
        """
        if agent_id not in self.agents:
            return []
        
        agent = self.agents[agent_id]
        
        following = self.network.get_following(agent_id)
        strong_connections = self.network.get_strong_connections(agent_id)
        
        candidate_messages = []
        
        for msg in list(self.messages.values())[-200:]:
            score = 0.0
            
            if msg.sender_id in following:
                score += 1.0
            
            if msg.sender_id in strong_connections:
                score += 0.5
            
            for topic in msg.topics:
                interest_score = agent.interests.get_interest_score(topic)
                score += interest_score * 0.5
            
            for hashtag in msg.hashtags:
                if hashtag in agent.interests.primary_interests:
                    score += 0.3
            
            engagement_factor = min(1.0, msg.get_total_engagement() / 50)
            score += engagement_factor * 0.3
            
            if msg.message_type == MessageType.SEED:
                score += 1.0
            
            candidate_messages.append((score, msg))
        
        candidate_messages.sort(key=lambda x: x[0], reverse=True)
        
        return [msg for score, msg in candidate_messages[:limit]]
    
    def _execute_agent_action(
        self,
        agent: Agent,
        action: Any,
        context_message: Optional[Message] = None
    ) -> Optional[Message]:
        """执行智能体的行动"""
        if action.action_type == ActionType.IGNORE:
            return None
        
        sender_profile = {
            "name": agent.profile.name,
            "agent_id": agent.agent_id
        }
        
        if action.action_type == ActionType.POST:
            message = Message(
                message_type=MessageType.POST,
                sender_id=agent.agent_id,
                sender_name=agent.profile.name,
                content=action.content,
                raw_content=action.content,
                topics=[],
                hashtags=[]
            )
            self.messages[message.message_id] = message
            
            thread = MessageThread(
                root_message_id=message.message_id,
                topic=action.content[:30] + "..." if len(action.content) > 30 else action.content
            )
            thread.add_message(message)
            self.threads[thread.thread_id] = thread
            
            self._logger.debug(f"{agent.profile.name} 发布: {action.content[:30]}...")
            return message
        
        elif action.action_type in [ActionType.COMMENT, ActionType.REPLY, ActionType.ARGUE, ActionType.AGREE]:
            if context_message is None:
                return None
            
            message_type = MessageType.COMMENT
            if action.action_type == ActionType.ARGUE:
                message_type = MessageType.COMMENT
            elif action.action_type == ActionType.AGREE:
                message_type = MessageType.COMMENT
            
            message = Message(
                message_type=message_type,
                sender_id=agent.agent_id,
                sender_name=agent.profile.name,
                content=action.content,
                raw_content=action.content,
                parent_message_id=context_message.message_id,
                thread_id=context_message.thread_id,
                root_message_id=context_message.root_message_id or context_message.message_id,
                topics=context_message.topics,
                hashtags=context_message.hashtags
            )
            self.messages[message.message_id] = message
            
            if message.thread_id and message.thread_id in self.threads:
                self.threads[message.thread_id].add_message(message)
            
            context_message.add_engagement("comments")
            
            self._logger.debug(f"{agent.profile.name} 评论: {action.content[:30]}...")
            return message
        
        elif action.action_type == ActionType.SHARE:
            if context_message is None:
                return None
            
            message = Message(
                message_type=MessageType.SHARE,
                sender_id=agent.agent_id,
                sender_name=agent.profile.name,
                content=action.content or f"分享了 {context_message.sender_name} 的内容",
                raw_content=action.content or "",
                parent_message_id=context_message.message_id,
                thread_id=context_message.thread_id,
                root_message_id=context_message.root_message_id or context_message.message_id,
                topics=context_message.topics,
                hashtags=context_message.hashtags,
                metadata={"shared_from": context_message.sender_id}
            )
            self.messages[message.message_id] = message
            
            context_message.add_engagement("shares")
            
            self._logger.debug(f"{agent.profile.name} 分享了 {context_message.sender_name} 的内容")
            return message
        
        elif action.action_type == ActionType.LIKE:
            if context_message:
                context_message.add_engagement("likes")
                self._logger.debug(f"{agent.profile.name} 点赞了 {context_message.sender_name} 的内容")
        
        return None
    
    def step(self) -> SimulationStep:
        """
        执行一个模拟步骤
        """
        self.current_step += 1
        step_data = SimulationStep(step_number=self.current_step)
        
        active_agents = 0
        messages_generated = 0
        comments_made = 0
        shares_made = 0
        
        sentiment_counts = {"positive": 0, "neutral": 0, "negative": 0}
        total_sentiment = 0.0
        
        agent_ids = list(self.agents.keys())
        random.shuffle(agent_ids)
        
        for agent_id in agent_ids:
            agent = self.agents.get(agent_id)
            if not agent:
                continue
            
            feed = self.get_feed_for_agent(agent_id, limit=5)
            
            if not feed:
                if random.random() < 0.05:
                    topic = random.choice(list(self.topic_popularity.keys())) if self.topic_popularity else "随机话题"
                    opinion = agent.generate_opinion(topic)
                    
                    if opinion and len(opinion) > 10:
                        message = Message(
                            message_type=MessageType.POST,
                            sender_id=agent_id,
                            sender_name=agent.profile.name,
                            content=opinion,
                            raw_content=opinion,
                            topics=[topic]
                        )
                        self.messages[message.message_id] = message
                        
                        thread = MessageThread(root_message_id=message.message_id, topic=topic)
                        thread.add_message(message)
                        self.threads[thread.thread_id] = thread
                        
                        messages_generated += 1
                        active_agents += 1
                        
                        self._analyze_message_sentiment(message)
                        if message.sentiment in [SentimentLabel.VERY_POSITIVE, SentimentLabel.POSITIVE]:
                            sentiment_counts["positive"] += 1
                            total_sentiment += message.sentiment_score
                        elif message.sentiment in [SentimentLabel.VERY_NEGATIVE, SentimentLabel.NEGATIVE]:
                            sentiment_counts["negative"] += 1
                            total_sentiment -= abs(message.sentiment_score)
                        else:
                            sentiment_counts["neutral"] += 1
                continue
            
            target_message = random.choice(feed)
            
            think_result = agent.perceive_and_think(
                stimulus=target_message.content,
                stimulus_type=target_message.message_type.value,
                source_agent_id=target_message.sender_id
            )
            
            if not think_result.get("should_engage", False):
                if random.random() > 0.1:
                    continue
            
            action = agent.decide_action(
                stimulus=f"{target_message.sender_name}说：{target_message.content}",
                context=think_result
            )
            
            result_message = self._execute_agent_action(agent, action, target_message)
            
            if result_message:
                active_agents += 1
                
                if result_message.message_type == MessageType.POST:
                    messages_generated += 1
                elif result_message.message_type == MessageType.COMMENT:
                    comments_made += 1
                elif result_message.message_type == MessageType.SHARE:
                    shares_made += 1
                
                self._analyze_message_sentiment(result_message)
                
                if result_message.sentiment in [SentimentLabel.VERY_POSITIVE, SentimentLabel.POSITIVE]:
                    sentiment_counts["positive"] += 1
                    total_sentiment += result_message.sentiment_score
                elif result_message.sentiment in [SentimentLabel.VERY_NEGATIVE, SentimentLabel.NEGATIVE]:
                    sentiment_counts["negative"] += 1
                    total_sentiment -= abs(result_message.sentiment_score)
                else:
                    sentiment_counts["neutral"] += 1
                
                for topic in result_message.topics:
                    self.topic_popularity[topic] += 1
                    step_data.topic_activity[topic] = step_data.topic_activity.get(topic, 0) + 1
        
        step_data.messages_generated = messages_generated
        step_data.comments_made = comments_made
        step_data.shares_made = shares_made
        step_data.agents_active = active_agents
        
        total = sum(sentiment_counts.values())
        if total > 0:
            step_data.sentiment_summary = {
                "positive": sentiment_counts["positive"] / total,
                "neutral": sentiment_counts["neutral"] / total,
                "negative": sentiment_counts["negative"] / total,
                "average": total_sentiment / total if total > 0 else 0.0
            }
        
        step_data.engagement_stats = {
            "total_actions": messages_generated + comments_made + shares_made,
            "active_ratio": active_agents / len(self.agents) if self.agents else 0.0
        }
        
        self.simulation_steps.append(step_data)
        
        self._logger.info(
            f"步骤 {self.current_step}: "
            f"{active_agents} 个活跃智能体, "
            f"{messages_generated} 帖子, {comments_made} 评论, {shares_made} 分享"
        )
        
        return step_data
    
    def _analyze_message_sentiment(self, message: Message):
        """
        简化的情绪分析
        实际使用时可以替换为更复杂的模型
        """
        content_lower = message.content.lower()
        
        positive_words = ["好", "棒", "喜欢", "支持", "同意", "开心", "兴奋", "成功", "利好", "积极", "伟大", "优秀"]
        negative_words = ["坏", "糟", "讨厌", "反对", "不同意", "生气", "愤怒", "失败", "糟糕", "消极", "恐怖", "可怕", "危险"]
        
        positive_count = sum(1 for word in positive_words if word in content_lower)
        negative_count = sum(1 for word in negative_words if word in content_lower)
        
        if positive_count > negative_count:
            message.sentiment = SentimentLabel.POSITIVE if positive_count - negative_count < 3 else SentimentLabel.VERY_POSITIVE
            message.sentiment_score = min(1.0, (positive_count - negative_count) * 0.2)
        elif negative_count > positive_count:
            message.sentiment = SentimentLabel.NEGATIVE if negative_count - positive_count < 3 else SentimentLabel.VERY_NEGATIVE
            message.sentiment_score = max(-1.0, (positive_count - negative_count) * 0.2)
        else:
            message.sentiment = SentimentLabel.NEUTRAL
            message.sentiment_score = 0.0
        
        if message.sentiment in [SentimentLabel.VERY_POSITIVE, SentimentLabel.VERY_NEGATIVE]:
            message.controversy_score = 0.3 + random.random() * 0.3
    
    def run_simulation(
        self,
        steps: int = 50,
        callback: Optional[Callable[[SimulationStep], None]] = None
    ) -> List[SimulationStep]:
        """
        运行完整的模拟
        """
        self.state = SimulationState.RUNNING
        self._running = True
        
        self._logger.info(f"开始模拟，共 {steps} 步")
        self._logger.info(f"智能体数量: {len(self.agents)}")
        self._logger.info(f"种子信息数量: {len(self.seed_messages)}")
        
        steps_data = []
        
        try:
            for _ in range(steps):
                if not self._running:
                    break
                
                step_data = self.step()
                steps_data.append(step_data)
                
                if callback:
                    callback(step_data)
        
        except Exception as e:
            self.state = SimulationState.ERROR
            self._logger.error(f"模拟出错: {e}")
            raise
        
        self.state = SimulationState.COMPLETED
        self._running = False
        
        self._logger.info(f"模拟完成，共执行 {len(steps_data)} 步")
        
        return steps_data
    
    def pause(self):
        """暂停模拟"""
        self._running = False
        self.state = SimulationState.PAUSED
    
    def get_simulation_summary(self) -> Dict[str, Any]:
        """获取模拟摘要"""
        total_messages = len(self.messages)
        total_threads = len(self.threads)
        
        sentiment_distribution = {
            "very_positive": 0,
            "positive": 0,
            "neutral": 0,
            "negative": 0,
            "very_negative": 0
        }
        
        for msg in self.messages.values():
            if msg.sentiment == SentimentLabel.VERY_POSITIVE:
                sentiment_distribution["very_positive"] += 1
            elif msg.sentiment == SentimentLabel.POSITIVE:
                sentiment_distribution["positive"] += 1
            elif msg.sentiment == SentimentLabel.NEUTRAL:
                sentiment_distribution["neutral"] += 1
            elif msg.sentiment == SentimentLabel.NEGATIVE:
                sentiment_distribution["negative"] += 1
            elif msg.sentiment == SentimentLabel.VERY_NEGATIVE:
                sentiment_distribution["very_negative"] += 1
        
        controversial_threads = []
        for thread in self.threads.values():
            if thread.controversy_level > 0.5:
                controversial_threads.append({
                    "thread_id": thread.thread_id,
                    "topic": thread.topic,
                    "controversy_level": thread.controversy_level,
                    "polarization_score": thread.polarization_score,
                    "message_count": len(thread.messages)
                })
        controversial_threads.sort(key=lambda x: x["controversy_level"], reverse=True)
        
        popular_topics = sorted(
            self.topic_popularity.items(),
            key=lambda x: x[1],
            reverse=True
        )[:10]
        
        step_summary = {
            "total_steps": self.current_step,
            "total_active_agents": sum(s.agents_active for s in self.simulation_steps),
            "total_messages": sum(s.messages_generated for s in self.simulation_steps),
            "total_comments": sum(s.comments_made for s in self.simulation_steps),
            "total_shares": sum(s.shares_made for s in self.simulation_steps)
        }
        
        return {
            "sandbox_id": self.sandbox_id,
            "name": self.name,
            "state": self.state.value,
            "agent_count": len(self.agents),
            "message_count": total_messages,
            "thread_count": total_threads,
            "sentiment_distribution": sentiment_distribution,
            "controversial_threads": controversial_threads[:5],
            "popular_topics": popular_topics,
            "step_summary": step_summary
        }
    
    def to_dict(self) -> Dict[str, Any]:
        """序列化沙盒状态"""
        return {
            "sandbox_id": self.sandbox_id,
            "name": self.name,
            "max_agents": self.max_agents,
            "max_messages": self.max_messages,
            "current_step": self.current_step,
            "state": self.state.value,
            "agents": {aid: agent.to_dict() for aid, agent in self.agents.items()},
            "network": self.network.to_dict(),
            "messages": {mid: msg.to_dict() for mid, msg in self.messages.items()},
            "threads": {tid: thread.to_dict() for tid, thread in self.threads.items()},
            "seed_messages": [msg.to_dict() for msg in self.seed_messages],
            "topic_popularity": dict(self.topic_popularity),
            "simulation_steps": [
                {
                    "step_number": s.step_number,
                    "timestamp": s.timestamp.isoformat(),
                    "messages_generated": s.messages_generated,
                    "comments_made": s.comments_made,
                    "shares_made": s.shares_made,
                    "agents_active": s.agents_active,
                    "sentiment_summary": s.sentiment_summary,
                    "topic_activity": s.topic_activity,
                    "engagement_stats": s.engagement_stats
                }
                for s in self.simulation_steps
            ]
        }
    
    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "SocialSandbox":
        """从字典反序列化沙盒"""
        sandbox = cls(
            name=data.get("name", "MirrorFish_Sandbox"),
            max_agents=data.get("max_agents", 100),
            max_messages=data.get("max_messages", 10000)
        )
        
        sandbox.sandbox_id = data.get("sandbox_id", sandbox.sandbox_id)
        sandbox.current_step = data.get("current_step", 0)
        sandbox.state = SimulationState(data.get("state", "已初始化"))
        
        from ..agent import Agent
        sandbox.agents = {
            aid: Agent.from_dict(agent_data)
            for aid, agent_data in data.get("agents", {}).items()
        }
        
        sandbox.network = SocialNetwork.from_dict(data.get("network", {}))
        
        sandbox.messages = {
            mid: Message.from_dict(msg_data)
            for mid, msg_data in data.get("messages", {}).items()
        }
        
        sandbox.threads = {
            tid: MessageThread.from_dict(thread_data)
            for tid, thread_data in data.get("threads", {}).items()
        }
        
        sandbox.seed_messages = [
            Message.from_dict(msg_data)
            for msg_data in data.get("seed_messages", [])
        ]
        
        sandbox.topic_popularity = defaultdict(int, data.get("topic_popularity", {}))
        
        from datetime import datetime
        for step_data in data.get("simulation_steps", []):
            step = SimulationStep(
                step_number=step_data.get("step_number", 0),
                messages_generated=step_data.get("messages_generated", 0),
                comments_made=step_data.get("comments_made", 0),
                shares_made=step_data.get("shares_made", 0),
                agents_active=step_data.get("agents_active", 0),
                sentiment_summary=step_data.get("sentiment_summary", {}),
                topic_activity=step_data.get("topic_activity", {}),
                engagement_stats=step_data.get("engagement_stats", {})
            )
            if step_data.get("timestamp"):
                step.timestamp = datetime.fromisoformat(step_data["timestamp"])
            sandbox.simulation_steps.append(step)
        
        return sandbox
