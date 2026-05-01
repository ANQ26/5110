"""
社交网络模块
定义智能体之间的社交连接和影响力关系
"""

import random
from dataclasses import dataclass, field
from typing import Dict, List, Optional, Any, Set
from datetime import datetime
from enum import Enum


class ConnectionStrength(Enum):
    """连接强度枚举"""
    STRONG = "强连接"
    MEDIUM = "中连接"
    WEAK = "弱连接"
    NONE = "无连接"


class RelationshipType(Enum):
    """关系类型枚举"""
    FRIEND = "朋友"
    FOLLOWER = "关注者"
    FOLLOWING = "关注中"
    FAMILY = "家人"
    COLLEAGUE = "同事"
    MUTUAL = "互关"
    BLOCKED = "屏蔽"


@dataclass
class SocialConnection:
    """
    社交连接
    表示两个智能体之间的关系
    """
    from_agent_id: str
    to_agent_id: str
    relationship_type: RelationshipType = RelationshipType.FOLLOWER
    strength: ConnectionStrength = ConnectionStrength.WEAK
    weight: float = 0.3
    
    influence_score: float = 0.0
    trust_level: float = 0.5
    
    interaction_count: int = 0
    positive_interactions: int = 0
    negative_interactions: int = 0
    
    created_at: datetime = field(default_factory=datetime.now)
    last_interaction_at: Optional[datetime] = None
    
    metadata: Dict[str, Any] = field(default_factory=dict)
    
    def record_interaction(self, sentiment: float = 0.0):
        """记录一次互动"""
        self.interaction_count += 1
        
        if sentiment > 0.2:
            self.positive_interactions += 1
        elif sentiment < -0.2:
            self.negative_interactions += 1
        
        self.last_interaction_at = datetime.now()
        
        self._update_weight()
        self._update_influence()
    
    def _update_weight(self):
        """更新连接权重"""
        if self.interaction_count == 0:
            return
        
        recency_factor = 1.0
        
        total = self.positive_interactions + self.negative_interactions
        if total > 0:
            balance = (self.positive_interactions - self.negative_interactions) / total
        else:
            balance = 0.0
        
        frequency_factor = min(1.0, self.interaction_count / 20)
        
        base_weight = {
            ConnectionStrength.STRONG: 0.8,
            ConnectionStrength.MEDIUM: 0.5,
            ConnectionStrength.WEAK: 0.2,
            ConnectionStrength.NONE: 0.0
        }.get(self.strength, 0.3)
        
        self.weight = base_weight * (0.6 + balance * 0.2 + frequency_factor * 0.2)
        self.weight = max(0.0, min(1.0, self.weight))
    
    def _update_influence(self):
        """更新影响力分数"""
        self.influence_score = self.weight * self.trust_level
    
    def to_dict(self) -> Dict[str, Any]:
        """转换为字典格式"""
        return {
            "from_agent_id": self.from_agent_id,
            "to_agent_id": self.to_agent_id,
            "relationship_type": self.relationship_type.value,
            "strength": self.strength.value,
            "weight": self.weight,
            "influence_score": self.influence_score,
            "trust_level": self.trust_level,
            "interaction_count": self.interaction_count,
            "positive_interactions": self.positive_interactions,
            "negative_interactions": self.negative_interactions,
            "created_at": self.created_at.isoformat(),
            "last_interaction_at": self.last_interaction_at.isoformat() if self.last_interaction_at else None,
            "metadata": self.metadata.copy()
        }
    
    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "SocialConnection":
        """从字典创建实例"""
        conn = cls(
            from_agent_id=data["from_agent_id"],
            to_agent_id=data["to_agent_id"],
            relationship_type=RelationshipType(data.get("relationship_type", "关注者")),
            strength=ConnectionStrength(data.get("strength", "弱连接")),
            weight=data.get("weight", 0.3),
            influence_score=data.get("influence_score", 0.0),
            trust_level=data.get("trust_level", 0.5),
            interaction_count=data.get("interaction_count", 0),
            positive_interactions=data.get("positive_interactions", 0),
            negative_interactions=data.get("negative_interactions", 0),
            metadata=data.get("metadata", {})
        )
        
        from datetime import datetime
        if data.get("created_at"):
            conn.created_at = datetime.fromisoformat(data["created_at"])
        if data.get("last_interaction_at"):
            conn.last_interaction_at = datetime.fromisoformat(data["last_interaction_at"])
        
        return conn


@dataclass
class InfluenceScore:
    """
    影响力分数
    记录智能体在网络中的影响力
    """
    agent_id: str
    
    in_degree: int = 0
    out_degree: int = 0
    betweenness_centrality: float = 0.0
    closeness_centrality: float = 0.0
    page_rank: float = 0.0
    
    topic_influence: Dict[str, float] = field(default_factory=dict)
    overall_influence: float = 0.0
    
    opinion_leader_score: float = 0.0
    early_adopter_score: float = 0.0
    
    def calculate_overall_influence(self) -> float:
        """计算综合影响力"""
        degree_factor = min(1.0, self.in_degree / 50)
        centrality_factor = self.betweenness_centrality * 0.5 + self.closeness_centrality * 0.3
        pagerank_factor = self.page_rank
        
        self.overall_influence = (
            degree_factor * 0.3 +
            centrality_factor * 0.3 +
            pagerank_factor * 0.2 +
            self.opinion_leader_score * 0.1 +
            self.early_adopter_score * 0.1
        )
        
        return self.overall_influence
    
    def to_dict(self) -> Dict[str, Any]:
        """转换为字典格式"""
        return {
            "agent_id": self.agent_id,
            "in_degree": self.in_degree,
            "out_degree": self.out_degree,
            "betweenness_centrality": self.betweenness_centrality,
            "closeness_centrality": self.closeness_centrality,
            "page_rank": self.page_rank,
            "topic_influence": self.topic_influence.copy(),
            "overall_influence": self.overall_influence,
            "opinion_leader_score": self.opinion_leader_score,
            "early_adopter_score": self.early_adopter_score
        }
    
    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "InfluenceScore":
        """从字典创建实例"""
        return cls(
            agent_id=data["agent_id"],
            in_degree=data.get("in_degree", 0),
            out_degree=data.get("out_degree", 0),
            betweenness_centrality=data.get("betweenness_centrality", 0.0),
            closeness_centrality=data.get("closeness_centrality", 0.0),
            page_rank=data.get("page_rank", 0.0),
            topic_influence=data.get("topic_influence", {}),
            overall_influence=data.get("overall_influence", 0.0),
            opinion_leader_score=data.get("opinion_leader_score", 0.0),
            early_adopter_score=data.get("early_adopter_score", 0.0)
        )


class SocialNetwork:
    """
    社交网络
    管理智能体之间的连接和影响力
    """
    
    def __init__(self):
        self.connections: Dict[str, Dict[str, SocialConnection]] = {}
        self.influence_scores: Dict[str, InfluenceScore] = {}
        self.agent_ids: Set[str] = set()
        
        self._adjacency_matrix: Dict[str, Dict[str, float]] = {}
    
    def register_agent(self, agent_id: str):
        """注册智能体"""
        if agent_id not in self.agent_ids:
            self.agent_ids.add(agent_id)
            self.connections[agent_id] = {}
            self.influence_scores[agent_id] = InfluenceScore(agent_id=agent_id)
            self._adjacency_matrix[agent_id] = {}
    
    def connect(
        self,
        from_agent_id: str,
        to_agent_id: str,
        relationship_type: RelationshipType = RelationshipType.FOLLOWER,
        strength: ConnectionStrength = ConnectionStrength.WEAK,
        weight: Optional[float] = None
    ) -> SocialConnection:
        """建立连接"""
        self.register_agent(from_agent_id)
        self.register_agent(to_agent_id)
        
        if weight is None:
            weight = {
                ConnectionStrength.STRONG: 0.8,
                ConnectionStrength.MEDIUM: 0.5,
                ConnectionStrength.WEAK: 0.2,
                ConnectionStrength.NONE: 0.0
            }.get(strength, 0.3)
        
        connection = SocialConnection(
            from_agent_id=from_agent_id,
            to_agent_id=to_agent_id,
            relationship_type=relationship_type,
            strength=strength,
            weight=weight
        )
        
        self.connections[from_agent_id][to_agent_id] = connection
        self._adjacency_matrix[from_agent_id][to_agent_id] = weight
        
        self._update_degrees(from_agent_id, to_agent_id)
        
        return connection
    
    def disconnect(self, from_agent_id: str, to_agent_id: str):
        """断开连接"""
        if from_agent_id in self.connections and to_agent_id in self.connections[from_agent_id]:
            del self.connections[from_agent_id][to_agent_id]
        
        if from_agent_id in self._adjacency_matrix and to_agent_id in self._adjacency_matrix[from_agent_id]:
            del self._adjacency_matrix[from_agent_id][to_agent_id]
        
        self._recalculate_all_degrees()
    
    def get_connection(self, from_agent_id: str, to_agent_id: str) -> Optional[SocialConnection]:
        """获取两个智能体之间的连接"""
        if from_agent_id in self.connections:
            return self.connections[from_agent_id].get(to_agent_id)
        return None
    
    def get_followers(self, agent_id: str) -> List[str]:
        """获取关注者列表"""
        followers = []
        for from_id, connections in self.connections.items():
            if agent_id in connections:
                conn = connections[agent_id]
                if conn.relationship_type in [RelationshipType.FOLLOWER, RelationshipType.MUTUAL]:
                    followers.append(from_id)
        return followers
    
    def get_following(self, agent_id: str) -> List[str]:
        """获取关注列表"""
        if agent_id not in self.connections:
            return []
        return [
            to_id for to_id, conn in self.connections[agent_id].items()
            if conn.relationship_type in [RelationshipType.FOLLOWING, RelationshipType.MUTUAL]
        ]
    
    def get_strong_connections(self, agent_id: str) -> List[str]:
        """获取强连接列表"""
        if agent_id not in self.connections:
            return []
        return [
            to_id for to_id, conn in self.connections[agent_id].items()
            if conn.strength == ConnectionStrength.STRONG
        ]
    
    def _update_degrees(self, from_id: str, to_id: str):
        """更新度数"""
        if from_id in self.influence_scores:
            self.influence_scores[from_id].out_degree += 1
        if to_id in self.influence_scores:
            self.influence_scores[to_id].in_degree += 1
    
    def _recalculate_all_degrees(self):
        """重新计算所有度数"""
        for agent_id in self.agent_ids:
            self.influence_scores[agent_id].in_degree = 0
            self.influence_scores[agent_id].out_degree = 0
        
        for from_id, connections in self.connections.items():
            for to_id in connections:
                if from_id in self.influence_scores:
                    self.influence_scores[from_id].out_degree += 1
                if to_id in self.influence_scores:
                    self.influence_scores[to_id].in_degree += 1
    
    def calculate_page_rank(self, damping: float = 0.85, max_iterations: int = 100, tol: float = 1e-6):
        """计算PageRank"""
        n = len(self.agent_ids)
        if n == 0:
            return
        
        agent_list = list(self.agent_ids)
        agent_to_idx = {aid: i for i, aid in enumerate(agent_list)}
        
        ranks = [1.0 / n] * n
        
        for _ in range(max_iterations):
            new_ranks = [(1 - damping) / n] * n
            
            for i, agent_id in enumerate(agent_list):
                if agent_id not in self._adjacency_matrix:
                    continue
                
                out_links = self._adjacency_matrix[agent_id]
                if not out_links:
                    continue
                
                total_weight = sum(out_links.values())
                if total_weight == 0:
                    continue
                
                for to_id, weight in out_links.items():
                    if to_id in agent_to_idx:
                        j = agent_to_idx[to_id]
                        new_ranks[j] += damping * ranks[i] * (weight / total_weight)
            
            diff = sum(abs(new_ranks[i] - ranks[i]) for i in range(n))
            ranks = new_ranks
            
            if diff < tol:
                break
        
        for i, agent_id in enumerate(agent_list):
            if agent_id in self.influence_scores:
                self.influence_scores[agent_id].page_rank = ranks[i]
                self.influence_scores[agent_id].calculate_overall_influence()
    
    def get_influential_agents(self, top_k: int = 10) -> List[tuple]:
        """获取最有影响力的智能体"""
        scores = []
        for agent_id, score in self.influence_scores.items():
            score.calculate_overall_influence()
            scores.append((agent_id, score.overall_influence))
        
        scores.sort(key=lambda x: x[1], reverse=True)
        return scores[:top_k]
    
    def generate_random_network(
        self,
        agent_ids: List[str],
        avg_out_degree: int = 10,
        rewiring_prob: float = 0.1
    ):
        """
        生成随机社交网络（基于Watts-Strogatz小世界模型）
        """
        for agent_id in agent_ids:
            self.register_agent(agent_id)
        
        n = len(agent_ids)
        if n < 2:
            return
        
        k = min(avg_out_degree, n - 1)
        if k % 2 != 0:
            k -= 1
        
        for i, agent_id in enumerate(agent_ids):
            for j in range(1, k // 2 + 1):
                neighbor_idx = (i + j) % n
                neighbor_id = agent_ids[neighbor_idx]
                
                strength = random.choice([
                    ConnectionStrength.STRONG,
                    ConnectionStrength.MEDIUM,
                    ConnectionStrength.WEAK
                ])
                
                self.connect(agent_id, neighbor_id, RelationshipType.FOLLOWER, strength)
                self.connect(neighbor_id, agent_id, RelationshipType.FOLLOWER, strength)
        
        if rewiring_prob > 0:
            for i, agent_id in enumerate(agent_ids):
                for j in range(1, k // 2 + 1):
                    if random.random() < rewiring_prob:
                        old_neighbor_idx = (i + j) % n
                        old_neighbor_id = agent_ids[old_neighbor_idx]
                        
                        self.disconnect(agent_id, old_neighbor_id)
                        
                        available = [aid for aid in agent_ids if aid != agent_id and aid != old_neighbor_id]
                        if available:
                            new_neighbor_id = random.choice(available)
                            self.connect(agent_id, new_neighbor_id, RelationshipType.FOLLOWER, ConnectionStrength.WEAK)
    
    def to_dict(self) -> Dict[str, Any]:
        """转换为字典格式"""
        return {
            "connections": {
                from_id: {to_id: conn.to_dict() for to_id, conn in connections.items()}
                for from_id, connections in self.connections.items()
            },
            "influence_scores": {
                aid: score.to_dict() 
                for aid, score in self.influence_scores.items()
            },
            "agent_ids": list(self.agent_ids)
        }
    
    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "SocialNetwork":
        """从字典创建实例"""
        network = cls()
        
        network.agent_ids = set(data.get("agent_ids", []))
        
        for from_id, connections in data.get("connections", {}).items():
            network.connections[from_id] = {}
            for to_id, conn_data in connections.items():
                network.connections[from_id][to_id] = SocialConnection.from_dict(conn_data)
        
        for aid, score_data in data.get("influence_scores", {}).items():
            network.influence_scores[aid] = InfluenceScore.from_dict(score_data)
        
        return network
