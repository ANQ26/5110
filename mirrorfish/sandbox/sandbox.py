"""
增强版社交媒体沙盒核心模块
实现完整的模拟环境和交互机制
包含检查点保存、进度条、优化传播规则、错误处理等增强功能
"""

import uuid
import random
import signal
import sys
from dataclasses import dataclass, field
from typing import Dict, List, Optional, Any, Set, Callable, Tuple
from datetime import datetime
from enum import Enum
from collections import defaultdict
from pathlib import Path

from .message import Message, MessageType, MessageThread, SentimentLabel
from .social_network import SocialNetwork, ConnectionStrength, RelationshipType
from ..agent import Agent, AgentProfile, ActionType
from ..utils import (
    get_logger, save_to_json, load_from_json,
    SimpleProgressBar, CheckpointManager, ErrorHandler,
    error_handler, performance_monitor, timed_block
)


class SimulationState(Enum):
    """模拟状态枚举"""
    INITIALIZED = "已初始化"
    RUNNING = "运行中"
    PAUSED = "已暂停"
    COMPLETED = "已完成"
    ERROR = "错误"
    CHECKPOINTED = "已检查点"
    RECOVERING = "恢复中"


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
    
    llm_stats: Dict[str, Any] = field(default_factory=dict)
    metadata: Dict[str, Any] = field(default_factory=dict)


@dataclass
class PropagationConfig:
    """
    传播规则配置
    定义消息如何在网络中传播
    """
    base_spread_probability: float = 0.3
    
    max_propagation_depth: int = 5
    
    influence_factor: float = 1.5
    strong_connection_bonus: float = 0.3
    
    emotional_contagion_factor: float = 0.5
    controversial_content_bonus: float = 0.4
    
    interest_match_bonus: float = 0.3
    recency_decay_rate: float = 0.1
    
    share_multiplier: float = 1.5
    comment_multiplier: float = 0.8
    
    viral_threshold: float = 0.7
    
    min_engagement_for_propagation: int = 2


class EnhancedSocialSandbox:
    """
    增强版社交媒体沙盒
    整合所有组件，实现完整的舆论模拟
    
    增强功能：
    - 检查点保存和恢复
    - 进度条支持
    - 优化的多级传播规则
    - 更好的错误处理
    - 性能监控
    - 信号处理（优雅退出）
    """
    
    def __init__(
        self,
        name: str = "MirrorFish_Sandbox",
        max_agents: int = 100,
        max_messages: int = 100000,
        checkpoint_dir: Optional[str] = None,
        auto_save_interval: int = 10,
        propagation_config: Optional[PropagationConfig] = None,
        enable_progress_bar: bool = True,
        skip_agent_errors: bool = True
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
        
        self.propagation_config = propagation_config or PropagationConfig()
        
        self.message_propagation_state: Dict[str, Dict[str, Any]] = {}
        
        self._logger = get_logger()
        self._running = False
        self._paused = False
        
        self._enable_progress_bar = enable_progress_bar
        self._skip_agent_errors = skip_agent_errors
        
        self._checkpoint_manager = None
        self._auto_save_interval = auto_save_interval
        if checkpoint_dir:
            self._checkpoint_manager = CheckpointManager(
                checkpoint_dir=checkpoint_dir,
                max_checkpoints=10
            )
        
        self._signal_handlers_installed = False
        self._interrupted = False
        
        self._agent_errors: List[Dict[str, Any]] = []
        self._max_agent_errors = 100
    
    def _install_signal_handlers(self):
        """安装信号处理器，实现优雅退出"""
        if self._signal_handlers_installed:
            return
        
        def handle_signal(signum, frame):
            self._logger.warning(f"收到信号 {signum}，准备优雅退出...")
            self._interrupted = True
            self._running = False
            self._paused = True
        
        try:
            signal.signal(signal.SIGINT, handle_signal)
            signal.signal(signal.SIGTERM, handle_signal)
            self._signal_handlers_installed = True
        except Exception:
            self._logger.warning("无法安装信号处理器")
    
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
    
    def generate_random_network(
        self,
        avg_connections: int = 5,
        rewire_prob: float = 0.3
    ):
        """
        生成随机社交网络（基于小世界模型）
        
        Args:
            avg_connections: 平均连接数
            rewire_prob: 重连概率
        """
        agent_ids = list(self.agents.keys())
        n = len(agent_ids)
        
        if n < 2:
            self._logger.warning("智能体数量不足，无法生成网络")
            return
        
        for i, agent_id in enumerate(agent_ids):
            for j in range(1, avg_connections // 2 + 1):
                neighbor_idx = (i + j) % n
                if neighbor_idx == i:
                    continue
                
                neighbor_id = agent_ids[neighbor_idx]
                
                strength = ConnectionStrength.WEAK
                if random.random() < 0.2:
                    strength = ConnectionStrength.STRONG
                elif random.random() < 0.5:
                    strength = ConnectionStrength.MEDIUM
                
                self.connect_agents(
                    agent_id, neighbor_id,
                    relationship_type=RelationshipType.MUTUAL,
                    strength=strength
                )
        
        for i, agent_id in enumerate(agent_ids):
            for j in range(1, avg_connections // 2 + 1):
                neighbor_idx = (i + j) % n
                if random.random() < rewire_prob and n > 2:
                    new_neighbor_idx = random.choice([k for k in range(n) if k != i and k != neighbor_idx])
                    new_neighbor_id = agent_ids[new_neighbor_idx]
                    
                    strength = ConnectionStrength.WEAK
                    if random.random() < 0.2:
                        strength = ConnectionStrength.STRONG
                    
                    self.connect_agents(
                        agent_id, new_neighbor_id,
                        relationship_type=RelationshipType.MUTUAL,
                        strength=strength
                    )
        
        self._logger.info(f"生成随机网络完成，平均连接数: {avg_connections}")
    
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
        
        self.message_propagation_state[message.message_id] = {
            "depth": 0,
            "seen_agents": set([source_agent_id]) if source_agent_id != "system" else set(),
            "propagation_path": [message.message_id],
            "viral_score": 0.0
        }
        
        self._logger.info(f"注入种子信息: {content[:50]}...")
        self._logger.info(f"  话题: {topics}")
        
        return message
    
    def get_feed_for_agent(self, agent_id: str, limit: int = 20) -> List[Message]:
        """
        获取智能体的时间线/信息流
        基于社交连接、兴趣、影响力、传播状态等因素
        """
        if agent_id not in self.agents:
            return []
        
        agent = self.agents[agent_id]
        
        following = self.network.get_following(agent_id)
        strong_connections = self.network.get_strong_connections(agent_id)
        
        influence_scores = self.network.calculate_page_rank()
        
        candidate_messages = []
        
        recent_messages = list(self.messages.values())[-500:]
        
        for msg in recent_messages:
            score = 0.0
            
            if msg.sender_id in following:
                score += 1.0
            
            if msg.sender_id in strong_connections:
                score += self.propagation_config.strong_connection_bonus
            
            sender_influence = influence_scores.get(msg.sender_id, 0.0)
            score += sender_influence * 0.5
            
            for topic in msg.topics:
                interest_score = agent.interests.get_interest_score(topic)
                score += interest_score * self.propagation_config.interest_match_bonus
            
            for hashtag in msg.hashtags:
                if hashtag in agent.interests.primary_interests:
                    score += 0.3
            
            engagement_factor = min(1.0, msg.get_total_engagement() / 20)
            score += engagement_factor * 0.4
            
            if msg.message_type == MessageType.SEED:
                score += 1.0
            
            if msg.message_id in self.message_propagation_state:
                prop_state = self.message_propagation_state[msg.message_id]
                if prop_state.get("viral_score", 0) > self.propagation_config.viral_threshold:
                    score += 0.5
            
            if msg.controversy_score > 0.3:
                score += self.propagation_config.controversial_content_bonus
            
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
            
            self.message_propagation_state[message.message_id] = {
                "depth": 0,
                "seen_agents": {agent.agent_id},
                "propagation_path": [message.message_id],
                "viral_score": 0.0
            }
            
            self._logger.debug(f"{agent.profile.name} 发布: {action.content[:30]}...")
            return message
        
        elif action.action_type in [ActionType.COMMENT, ActionType.REPLY, ActionType.ARGUE, ActionType.AGREE]:
            if context_message is None:
                return None
            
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
            
            if context_message.root_message_id in self.message_propagation_state:
                self.message_propagation_state[context_message.root_message_id]["viral_score"] += 0.1
            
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
            
            if context_message.root_message_id in self.message_propagation_state:
                prop_state = self.message_propagation_state[context_message.root_message_id]
                prop_state["viral_score"] += 0.15
                prop_state["propagation_path"].append(message.message_id)
            
            self._logger.debug(f"{agent.profile.name} 分享了 {context_message.sender_name} 的内容")
            return message
        
        elif action.action_type == ActionType.LIKE:
            if context_message:
                context_message.add_engagement("likes")
                self._logger.debug(f"{agent.profile.name} 点赞了 {context_message.sender_name} 的内容")
        
        return None
    
    def _propagate_message(self, message: Message, depth: int = 0) -> List[str]:
        """
        多级传播消息
        基于传播规则，让消息在网络中传播
        """
        if depth > self.propagation_config.max_propagation_depth:
            return []
        
        propagated_to = []
        config = self.propagation_config
        
        if message.sender_id in self.agents:
            followers = self.network.get_followers(message.sender_id)
            following = self.network.get_following(message.sender_id)
            audience = set(followers + following)
        else:
            audience = set(self.agents.keys())
        
        influence_scores = self.network.calculate_page_rank()
        sender_influence = influence_scores.get(message.sender_id, 0.5)
        
        for receiver_id in audience:
            if receiver_id == message.sender_id:
                continue
            
            if message.message_id in self.message_propagation_state:
                prop_state = self.message_propagation_state[message.message_id]
                if receiver_id in prop_state.get("seen_agents", set()):
                    continue
            
            receiver = self.agents.get(receiver_id)
            if not receiver:
                continue
            
            spread_prob = config.base_spread_probability
            
            spread_prob += sender_influence * 0.2
            
            connections = self.network.get_connections(message.sender_id, receiver_id)
            for conn in connections:
                if conn.strength == ConnectionStrength.STRONG:
                    spread_prob += config.strong_connection_bonus
                elif conn.strength == ConnectionStrength.MEDIUM:
                    spread_prob += config.strong_connection_bonus * 0.5
            
            for topic in message.topics:
                interest_score = receiver.interests.get_interest_score(topic)
                spread_prob += interest_score * config.interest_match_bonus
            
            if message.controversy_score > 0.3:
                spread_prob += config.controversial_content_bonus
            
            if message.sentiment in [SentimentLabel.VERY_POSITIVE, SentimentLabel.VERY_NEGATIVE]:
                spread_prob += config.emotional_contagion_factor
            
            engagement = message.get_total_engagement()
            if engagement >= config.min_engagement_for_propagation:
                spread_prob += min(0.3, engagement * 0.01)
            
            if message.message_type == MessageType.SHARE:
                spread_prob *= config.share_multiplier
            elif message.message_type == MessageType.COMMENT:
                spread_prob *= config.comment_multiplier
            
            depth_factor = 1.0 - (depth * 0.15)
            spread_prob *= depth_factor
            
            spread_prob = min(1.0, spread_prob)
            
            if random.random() < spread_prob:
                propagated_to.append(receiver_id)
                
                if message.message_id in self.message_propagation_state:
                    self.message_propagation_state[message.message_id]["seen_agents"].add(receiver_id)
        
        return propagated_to
    
    @timed_block("simulation_step")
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
        
        agent_errors_this_step = 0
        
        for agent_id in agent_ids:
            if self._interrupted or not self._running:
                break
            
            agent = self.agents.get(agent_id)
            if not agent:
                continue
            
            try:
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
                            
                            self.message_propagation_state[message.message_id] = {
                                "depth": 0,
                                "seen_agents": {agent_id},
                                "propagation_path": [message.message_id],
                                "viral_score": 0.0
                            }
                            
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
            
            except Exception as e:
                agent_errors_this_step += 1
                
                error_info = {
                    "step": self.current_step,
                    "agent_id": agent_id,
                    "agent_name": getattr(agent, 'profile', None) and agent.profile.name,
                    "error_type": type(e).__name__,
                    "error_message": str(e),
                    "timestamp": datetime.now().isoformat()
                }
                
                if len(self._agent_errors) < self._max_agent_errors:
                    self._agent_errors.append(error_info)
                
                self._logger.warning(
                    f"智能体 {agent.profile.name if hasattr(agent, 'profile') else agent_id} "
                    f"执行出错: {type(e).__name__}: {str(e)[:100]}"
                )
                
                if not self._skip_agent_errors:
                    raise
        
        if agent_errors_this_step > 0:
            step_data.metadata["agent_errors"] = agent_errors_this_step
        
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
        增强版情绪分析
        """
        content_lower = message.content.lower()
        
        positive_words = [
            "好", "棒", "喜欢", "支持", "同意", "开心", "兴奋", "成功", "利好", "积极",
            "伟大", "优秀", "满意", "高兴", "快乐", "精彩", "出色", "完美", "优秀"
        ]
        negative_words = [
            "坏", "糟", "讨厌", "反对", "不同意", "生气", "愤怒", "失败", "糟糕",
            "消极", "恐怖", "可怕", "危险", "失望", "不满", "愤怒", "沮丧", "绝望"
        ]
        strong_positive = [
            "太棒了", "完美", "极其", "非常好", "超级", "无敌", "最好", "完美无缺"
        ]
        strong_negative = [
            "太糟了", "极差", "极其糟糕", "非常坏", "完全失败", "令人发指", "最坏"
        ]
        
        positive_count = sum(1 for word in positive_words if word in content_lower)
        negative_count = sum(1 for word in negative_words if word in content_lower)
        strong_pos_count = sum(1 for word in strong_positive if word in content_lower)
        strong_neg_count = sum(1 for word in strong_negative if word in content_lower)
        
        positive_count += strong_pos_count * 2
        negative_count += strong_neg_count * 2
        
        if positive_count > negative_count:
            diff = positive_count - negative_count
            if diff >= 3 or strong_pos_count > 0:
                message.sentiment = SentimentLabel.VERY_POSITIVE
                message.sentiment_score = min(1.0, diff * 0.15 + 0.3)
            else:
                message.sentiment = SentimentLabel.POSITIVE
                message.sentiment_score = min(0.5, diff * 0.1)
        elif negative_count > positive_count:
            diff = negative_count - positive_count
            if diff >= 3 or strong_neg_count > 0:
                message.sentiment = SentimentLabel.VERY_NEGATIVE
                message.sentiment_score = max(-1.0, -diff * 0.15 - 0.3)
            else:
                message.sentiment = SentimentLabel.NEGATIVE
                message.sentiment_score = max(-0.5, -diff * 0.1)
        else:
            message.sentiment = SentimentLabel.NEUTRAL
            message.sentiment_score = 0.0
        
        if message.sentiment in [SentimentLabel.VERY_POSITIVE, SentimentLabel.VERY_NEGATIVE]:
            message.controversy_score = 0.4 + random.random() * 0.3
        elif message.sentiment in [SentimentLabel.POSITIVE, SentimentLabel.NEGATIVE]:
            message.controversy_score = 0.2 + random.random() * 0.2
    
    def _save_checkpoint(self):
        """保存检查点"""
        if not self._checkpoint_manager:
            return
        
        try:
            checkpoint_data = {
                "sandbox": self.to_dict(),
                "performance_stats": performance_monitor.get_stats(),
                "agent_errors": self._agent_errors
            }
            
            filepath = self._checkpoint_manager.save_checkpoint(
                checkpoint_data,
                step=self.current_step,
                name="mirrorfish_sandbox"
            )
            
            self._logger.info(f"检查点已保存: {filepath}")
            
        except Exception as e:
            self._logger.error(f"保存检查点失败: {e}")
    
    def load_checkpoint(self, filepath: Optional[str] = None) -> bool:
        """
        从检查点加载
        
        Args:
            filepath: 检查点文件路径（可选，自动加载最新的）
        
        Returns:
            是否成功加载
        """
        if not self._checkpoint_manager:
            self._logger.warning("检查点管理器未初始化")
            return False
        
        try:
            self.state = SimulationState.RECOVERING
            
            checkpoint_data = self._checkpoint_manager.load_checkpoint(filepath, "mirrorfish_sandbox")
            
            if not checkpoint_data:
                self._logger.warning("没有找到检查点数据")
                return False
            
            sandbox_data = checkpoint_data.get("sandbox", {})
            
            if not sandbox_data:
                self._logger.warning("检查点中没有沙盒数据")
                return False
            
            loaded_sandbox = EnhancedSocialSandbox.from_dict(sandbox_data)
            
            self.sandbox_id = loaded_sandbox.sandbox_id
            self.name = loaded_sandbox.name
            self.agents = loaded_sandbox.agents
            self.network = loaded_sandbox.network
            self.messages = loaded_sandbox.messages
            self.threads = loaded_sandbox.threads
            self.current_step = loaded_sandbox.current_step
            self.simulation_steps = loaded_sandbox.simulation_steps
            self.topic_popularity = loaded_sandbox.topic_popularity
            self.seed_messages = loaded_sandbox.seed_messages
            self.message_propagation_state = sandbox_data.get("message_propagation_state", {})
            
            self.state = SimulationState.PAUSED
            
            self._logger.info(f"从检查点恢复成功，当前步骤: {self.current_step}")
            return True
            
        except Exception as e:
            self._logger.error(f"加载检查点失败: {e}")
            self.state = SimulationState.ERROR
            return False
    
    def run_simulation(
        self,
        steps: int = 50,
        callback: Optional[Callable[[SimulationStep], None]] = None,
        progress_callback: Optional[Callable[[int, int], None]] = None,
        auto_save: bool = True
    ) -> List[SimulationStep]:
        """
        运行完整的模拟
        
        Args:
            steps: 模拟步数
            callback: 每步完成后的回调
            progress_callback: 进度回调 (current, total)
            auto_save: 是否自动保存检查点
        """
        self.state = SimulationState.RUNNING
        self._running = True
        self._interrupted = False
        
        self._install_signal_handlers()
        
        self._logger.info(f"开始模拟，共 {steps} 步")
        self._logger.info(f"智能体数量: {len(self.agents)}")
        self._logger.info(f"种子信息数量: {len(self.seed_messages)}")
        
        steps_data = []
        progress_bar = None
        
        if self._enable_progress_bar:
            progress_bar = SimpleProgressBar(
                total=steps,
                description="模拟进度",
                bar_length=40
            )
        
        start_step = self.current_step
        
        try:
            for step_idx in range(steps):
                if self._interrupted:
                    self._logger.info("模拟被中断，准备退出...")
                    break
                
                if not self._running:
                    self._logger.info("模拟被暂停")
                    break
                
                if auto_save and self._checkpoint_manager and self._auto_save_interval > 0:
                    if (self.current_step + 1) % self._auto_save_interval == 0:
                        self._save_checkpoint()
                
                step_data = self.step()
                steps_data.append(step_data)
                
                if callback:
                    callback(step_data)
                
                if progress_callback:
                    progress_callback(self.current_step - start_step, steps)
                
                if progress_bar:
                    progress_bar.update(1)
                
                if self._interrupted:
                    break
        
        except Exception as e:
            self.state = SimulationState.ERROR
            self._logger.error(f"模拟出错: {e}")
            
            if self._checkpoint_manager:
                self._logger.info("尝试保存紧急检查点...")
                self._save_checkpoint()
            
            raise
        
        finally:
            if progress_bar:
                progress_bar.close()
            
            if self._interrupted and self._checkpoint_manager:
                self._save_checkpoint()
        
        if self._interrupted:
            self.state = SimulationState.PAUSED
        else:
            self.state = SimulationState.COMPLETED
        
        self._running = False
        
        self._logger.info(f"模拟完成，共执行 {len(steps_data)} 步")
        
        perf_stats = performance_monitor.get_stats()
        if perf_stats.get("timers"):
            self._logger.info(f"性能统计: {perf_stats['timers']}")
        
        return steps_data
    
    def pause(self):
        """暂停模拟"""
        self._running = False
        self._paused = True
        self.state = SimulationState.PAUSED
        self._logger.info("模拟已暂停")
    
    def resume(self):
        """恢复模拟"""
        self._paused = False
        self.state = SimulationState.RUNNING
        self._logger.info("模拟已恢复")
    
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
        
        viral_messages = []
        for msg_id, prop_state in self.message_propagation_state.items():
            if prop_state.get("viral_score", 0) > self.propagation_config.viral_threshold:
                if msg_id in self.messages:
                    msg = self.messages[msg_id]
                    viral_messages.append({
                        "message_id": msg_id,
                        "content": msg.content[:100] if msg.content else "",
                        "viral_score": prop_state["viral_score"],
                        "propagation_depth": prop_state.get("depth", 0),
                        "seen_agents": len(prop_state.get("seen_agents", set()))
                    })
        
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
        
        error_summary = {
            "total_errors": len(self._agent_errors),
            "recent_errors": self._agent_errors[-10:] if self._agent_errors else []
        }
        
        return {
            "sandbox_id": self.sandbox_id,
            "name": self.name,
            "state": self.state.value,
            "agent_count": len(self.agents),
            "message_count": total_messages,
            "thread_count": total_threads,
            "sentiment_distribution": sentiment_distribution,
            "viral_messages": viral_messages[:5],
            "controversial_threads": controversial_threads[:5],
            "popular_topics": popular_topics,
            "step_summary": step_summary,
            "error_summary": error_summary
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
            "message_propagation_state": {
                k: {
                    "depth": v.get("depth", 0),
                    "viral_score": v.get("viral_score", 0),
                    "seen_agents": list(v.get("seen_agents", set())),
                    "propagation_path": v.get("propagation_path", [])
                }
                for k, v in self.message_propagation_state.items()
            },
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
                    "engagement_stats": s.engagement_stats,
                    "llm_stats": s.llm_stats,
                    "metadata": s.metadata
                }
                for s in self.simulation_steps
            ]
        }
    
    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "EnhancedSocialSandbox":
        """从字典反序列化沙盒"""
        sandbox = cls(
            name=data.get("name", "MirrorFish_Sandbox"),
            max_agents=data.get("max_agents", 100),
            max_messages=data.get("max_messages", 100000)
        )
        
        sandbox.sandbox_id = data.get("sandbox_id", sandbox.sandbox_id)
        sandbox.current_step = data.get("current_step", 0)
        
        try:
            sandbox.state = SimulationState(data.get("state", "已初始化"))
        except Exception:
            sandbox.state = SimulationState.INITIALIZED
        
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
        
        prop_state = data.get("message_propagation_state", {})
        sandbox.message_propagation_state = {
            k: {
                "depth": v.get("depth", 0),
                "viral_score": v.get("viral_score", 0),
                "seen_agents": set(v.get("seen_agents", [])),
                "propagation_path": v.get("propagation_path", [])
            }
            for k, v in prop_state.items()
        }
        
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
                engagement_stats=step_data.get("engagement_stats", {}),
                llm_stats=step_data.get("llm_stats", {}),
                metadata=step_data.get("metadata", {})
            )
            if step_data.get("timestamp"):
                step.timestamp = datetime.fromisoformat(step_data["timestamp"])
            sandbox.simulation_steps.append(step)
        
        return sandbox


SocialSandbox = EnhancedSocialSandbox
