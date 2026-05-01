"""
舆论分析模块
分析舆论集群和观点转变
"""

import math
from dataclasses import dataclass, field
from typing import Dict, List, Optional, Any, Tuple
from collections import defaultdict, Counter
from datetime import datetime

from ..agent import Agent
from ..sandbox.message import Message


@dataclass
class OpinionCluster:
    """舆论集群"""
    cluster_id: str
    name: str
    description: str
    
    center_opinion: str
    member_agent_ids: List[str] = field(default_factory=list)
    message_ids: List[str] = field(default_factory=list)
    
    size: int = 0
    cohesion: float = 0.0
    influence_score: float = 0.0
    
    dominant_sentiment: str = "neutral"
    key_topics: List[str] = field(default_factory=list)
    
    representative_quotes: List[str] = field(default_factory=list)


@dataclass
class OpinionShift:
    """观点转变记录"""
    agent_id: str
    agent_name: str
    
    from_opinion: str
    to_opinion: str
    
    timestamp: datetime
    trigger_message_id: Optional[str] = None
    trigger_agent_id: Optional[str] = None
    
    confidence_change: float = 0.0
    reasoning: str = ""


class OpinionAnalyzer:
    """
    舆论分析器
    分析舆论集群、观点分布和观点转变
    """
    
    def __init__(self):
        self._opinion_keywords = {
            "支持": ["支持", "赞同", "同意", "认可", "赞成", "拥护", "倾向于"],
            "反对": ["反对", "不同意", "拒绝", "抵制", "反对", "不支持"],
            "中立": ["中立", "观望", "待定", "不确定", "还没想好", "无所谓"],
            "怀疑": ["怀疑", "质疑", "不信任", "可疑", "不确定", "有疑问"]
        }
    
    def extract_opinion_indicators(self, message: Message) -> Dict[str, float]:
        """
        从消息中提取观点指标
        """
        content = message.content.lower()
        
        indicators = {
            "support": 0.0,
            "oppose": 0.0,
            "neutral": 0.0,
            "doubt": 0.0
        }
        
        for opinion_type, keywords in self._opinion_keywords.items():
            for keyword in keywords:
                if keyword in content:
                    indicator_key = {
                        "支持": "support",
                        "反对": "oppose",
                        "中立": "neutral",
                        "怀疑": "doubt"
                    }[opinion_type]
                    indicators[indicator_key] += content.count(keyword) * 0.1
        
        return indicators
    
    def cluster_opinions(
        self,
        agents: List[Agent],
        messages: List[Message],
        topic: Optional[str] = None
    ) -> List[OpinionCluster]:
        """
        对舆论进行聚类分析
        """
        if topic:
            filtered_messages = [
                m for m in messages
                if topic.lower() in m.content.lower() or
                any(topic.lower() in t.lower() for t in m.topics)
            ]
        else:
            filtered_messages = messages
        
        if not filtered_messages:
            return []
        
        agent_opinions: Dict[str, Dict[str, float]] = defaultdict(
            lambda: {"support": 0.0, "oppose": 0.0, "neutral": 0.0, "doubt": 0.0, "count": 0}
        )
        
        for msg in filtered_messages:
            if msg.sender_id == "system":
                continue
            
            indicators = self.extract_opinion_indicators(msg)
            
            for key in ["support", "oppose", "neutral", "doubt"]:
                agent_opinions[msg.sender_id][key] += indicators[key]
            agent_opinions[msg.sender_id]["count"] += 1
        
        clusters_data = {
            "支持者": {"agents": [], "messages": [], "keywords": []},
            "反对者": {"agents": [], "messages": [], "keywords": []},
            "中立观望者": {"agents": [], "messages": [], "keywords": []},
            "怀疑质疑者": {"agents": [], "messages": [], "keywords": []}
        }
        
        for agent_id, opinions in agent_opinions.items():
            if opinions["count"] == 0:
                continue
            
            total = opinions["support"] + opinions["oppose"] + opinions["neutral"] + opinions["doubt"]
            if total == 0:
                clusters_data["中立观望者"]["agents"].append(agent_id)
                continue
            
            max_opinion = max(
                [("support", opinions["support"]),
                 ("oppose", opinions["oppose"]),
                 ("neutral", opinions["neutral"]),
                 ("doubt", opinions["doubt"])],
                key=lambda x: x[1]
            )
            
            cluster_map = {
                "support": "支持者",
                "oppose": "反对者",
                "neutral": "中立观望者",
                "doubt": "怀疑质疑者"
            }
            
            clusters_data[cluster_map[max_opinion[0]]]["agents"].append(agent_id)
        
        agent_id_to_name = {a.agent_id: a.profile.name for a in agents}
        
        clusters = []
        for cluster_name, data in clusters_data.items():
            if not data["agents"]:
                continue
            
            cluster_messages = [
                m for m in filtered_messages
                if m.sender_id in data["agents"]
            ]
            
            key_topics = self._extract_key_topics(cluster_messages)
            
            representative_quotes = []
            for msg in sorted(cluster_messages, key=lambda m: len(m.content), reverse=True)[:3]:
                if len(msg.content) > 20:
                    representative_quotes.append(
                        f"{agent_id_to_name.get(msg.sender_id, '未知')}: {msg.content[:100]}..."
                    )
            
            cluster = OpinionCluster(
                cluster_id=f"cluster_{cluster_name}",
                name=cluster_name,
                description=f"持有{cluster_name}观点的群体",
                center_opinion=cluster_name,
                member_agent_ids=data["agents"],
                message_ids=[m.message_id for m in cluster_messages],
                size=len(data["agents"]),
                cohesion=self._calculate_cluster_cohesion(data["agents"], cluster_messages),
                key_topics=key_topics,
                representative_quotes=representative_quotes
            )
            
            clusters.append(cluster)
        
        clusters.sort(key=lambda c: c.size, reverse=True)
        
        return clusters
    
    def _extract_key_topics(self, messages: List[Message]) -> List[str]:
        """提取关键话题"""
        topic_counter = Counter()
        
        for msg in messages:
            for topic in msg.topics:
                topic_counter[topic] += 1
            
            words = msg.content.split()
            for word in words:
                if len(word) >= 2:
                    topic_counter[word] += 0.5
        
        return [topic for topic, count in topic_counter.most_common(5) if count >= 1]
    
    def _calculate_cluster_cohesion(
        self,
        agent_ids: List[str],
        messages: List[Message]
    ) -> float:
        """计算集群内聚力"""
        if len(agent_ids) < 2:
            return 1.0
        
        if not messages:
            return 0.5
        
        total_interactions = 0
        internal_interactions = 0
        
        agent_set = set(agent_ids)
        
        for msg in messages:
            if msg.sender_id in agent_set:
                total_interactions += 1
                
                if msg.parent_message_id:
                    internal_interactions += 1
        
        if total_interactions == 0:
            return 0.3
        
        return min(1.0, internal_interactions / total_interactions + 0.2)
    
    def analyze_opinion_distribution(
        self,
        clusters: List[OpinionCluster]
    ) -> Dict[str, Any]:
        """
        分析舆论分布
        """
        if not clusters:
            return {
                "total_agents": 0,
                "distribution": {},
                "polarization_score": 0.0,
                "dominant_cluster": None
            }
        
        total_agents = sum(c.size for c in clusters)
        
        distribution = {}
        for cluster in clusters:
            distribution[cluster.name] = {
                "count": cluster.size,
                "ratio": cluster.size / total_agents if total_agents > 0 else 0.0,
                "cohesion": cluster.cohesion
            }
        
        support_cluster = next((c for c in clusters if "支持" in c.name), None)
        oppose_cluster = next((c for c in clusters if "反对" in c.name), None)
        
        if support_cluster and oppose_cluster and total_agents > 0:
            support_ratio = support_cluster.size / total_agents
            oppose_ratio = oppose_cluster.size / total_agents
            
            if support_ratio + oppose_ratio > 0:
                balance = 1.0 - abs(support_ratio - oppose_ratio) / max(support_ratio, oppose_ratio)
                non_neutral = support_ratio + oppose_ratio
                polarization = balance * non_neutral
            else:
                polarization = 0.0
        else:
            polarization = 0.0
        
        dominant_cluster = max(clusters, key=lambda c: c.size) if clusters else None
        
        return {
            "total_agents": total_agents,
            "distribution": distribution,
            "polarization_score": polarization,
            "dominant_cluster": dominant_cluster.name if dominant_cluster else None
        }
    
    def detect_opinion_shifts(
        self,
        agents: List[Agent],
        messages: List[Message],
        time_threshold: float = 0.5
    ) -> List[OpinionShift]:
        """
        检测观点转变
        """
        shifts = []
        
        agent_messages = defaultdict(list)
        for msg in messages:
            if msg.sender_id != "system":
                agent_messages[msg.sender_id].append(msg)
        
        for agent_id, msgs in agent_messages.items():
            if len(msgs) < 3:
                continue
            
            sorted_msgs = sorted(msgs, key=lambda m: m.created_at)
            midpoint = len(sorted_msgs) // 2
            
            early_msgs = sorted_msgs[:midpoint]
            late_msgs = sorted_msgs[midpoint:]
            
            early_opinion = self._aggregate_opinion(early_msgs)
            late_opinion = self._aggregate_opinion(late_msgs)
            
            if early_opinion != late_opinion and early_opinion != "unknown" and late_opinion != "unknown":
                agent = next((a for a in agents if a.agent_id == agent_id), None)
                
                shift = OpinionShift(
                    agent_id=agent_id,
                    agent_name=agent.profile.name if agent else "未知",
                    from_opinion=early_opinion,
                    to_opinion=late_opinion,
                    timestamp=sorted_msgs[midpoint].created_at
                )
                shifts.append(shift)
        
        return shifts
    
    def _aggregate_opinion(self, messages: List[Message]) -> str:
        """聚合一组消息的观点"""
        if not messages:
            return "unknown"
        
        total_support = 0.0
        total_oppose = 0.0
        total_neutral = 0.0
        total_doubt = 0.0
        
        for msg in messages:
            indicators = self.extract_opinion_indicators(msg)
            total_support += indicators["support"]
            total_oppose += indicators["oppose"]
            total_neutral += indicators["neutral"]
            total_doubt += indicators["doubt"]
        
        total = total_support + total_oppose + total_neutral + total_doubt
        if total < 0.1:
            return "neutral"
        
        max_val = max(total_support, total_oppose, total_neutral, total_doubt)
        
        if max_val == total_support:
            return "支持"
        elif max_val == total_oppose:
            return "反对"
        elif max_val == total_doubt:
            return "怀疑"
        else:
            return "中立"
    
    def calculate_opinion_stability(
        self,
        clusters: List[OpinionCluster],
        messages: List[Message]
    ) -> float:
        """
        计算观点稳定性
        高稳定性表示观点难以改变
        """
        if not clusters:
            return 0.5
        
        total_cohesion = sum(c.cohesion for c in clusters)
        avg_cohesion = total_cohesion / len(clusters)
        
        agent_messages = defaultdict(list)
        for msg in messages:
            if msg.sender_id != "system":
                agent_messages[msg.sender_id].append(msg)
        
        agents_with_multiple_msgs = sum(1 for msgs in agent_messages.values() if len(msgs) >= 3)
        total_agents = len(agent_messages)
        
        consistency_ratio = agents_with_multiple_msgs / total_agents if total_agents > 0 else 0.5
        
        stability = avg_cohesion * 0.6 + consistency_ratio * 0.4
        
        return min(1.0, stability)
