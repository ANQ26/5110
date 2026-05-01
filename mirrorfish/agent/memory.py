"""
记忆系统模块
定义智能体的记忆结构和记忆管理机制
"""

import random
from dataclasses import dataclass, field
from typing import Dict, List, Optional, Any
from datetime import datetime
from enum import Enum


class MemoryType(Enum):
    """记忆类型枚举"""
    EPISODIC = "情景记忆"
    SEMANTIC = "语义记忆"
    PROCEDURAL = "程序记忆"
    EMOTIONAL = "情绪记忆"
    SOCIAL = "社交记忆"


class MemoryImportance(Enum):
    """记忆重要性枚举"""
    TRIVIAL = "无关紧要"
    LOW = "不重要"
    MEDIUM = "一般"
    HIGH = "重要"
    CRITICAL = "至关重要"


@dataclass
class Memory:
    """
    单个记忆条目
    """
    content: str
    memory_type: MemoryType
    importance: MemoryImportance = MemoryImportance.MEDIUM
    emotional_valence: float = 0.0
    created_at: datetime = field(default_factory=datetime.now)
    last_accessed: datetime = field(default_factory=datetime.now)
    access_count: int = 0
    decay_rate: float = 0.01
    source_agent_id: Optional[str] = None
    context: Dict[str, Any] = field(default_factory=dict)
    tags: List[str] = field(default_factory=list)
    
    def get_importance_score(self) -> float:
        """计算记忆的重要性分数"""
        importance_map = {
            MemoryImportance.TRIVIAL: 0.1,
            MemoryImportance.LOW: 0.3,
            MemoryImportance.MEDIUM: 0.5,
            MemoryImportance.HIGH: 0.7,
            MemoryImportance.CRITICAL: 0.9
        }
        
        base_score = importance_map.get(self.importance, 0.5)
        
        time_since_access = (datetime.now() - self.last_accessed).total_seconds() / 3600
        decay_factor = 1.0 - (self.decay_rate * time_since_access * 0.01)
        decay_factor = max(0.1, decay_factor)
        
        access_bonus = min(1.0, self.access_count * 0.05)
        
        final_score = base_score * decay_factor + access_bonus
        return min(1.0, final_score)
    
    def access(self):
        """访问记忆，更新访问时间和计数"""
        self.last_accessed = datetime.now()
        self.access_count += 1
    
    def to_dict(self) -> Dict[str, Any]:
        """转换为字典格式"""
        return {
            "content": self.content,
            "memory_type": self.memory_type.value,
            "importance": self.importance.value,
            "emotional_valence": self.emotional_valence,
            "created_at": self.created_at.isoformat(),
            "last_accessed": self.last_accessed.isoformat(),
            "access_count": self.access_count,
            "decay_rate": self.decay_rate,
            "source_agent_id": self.source_agent_id,
            "context": self.context,
            "tags": self.tags
        }
    
    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "Memory":
        """从字典创建实例"""
        return cls(
            content=data["content"],
            memory_type=MemoryType(data.get("memory_type", "情景记忆")),
            importance=MemoryImportance(data.get("importance", "一般")),
            emotional_valence=data.get("emotional_valence", 0.0),
            created_at=datetime.fromisoformat(data["created_at"]) if data.get("created_at") else datetime.now(),
            last_accessed=datetime.fromisoformat(data["last_accessed"]) if data.get("last_accessed") else datetime.now(),
            access_count=data.get("access_count", 0),
            decay_rate=data.get("decay_rate", 0.01),
            source_agent_id=data.get("source_agent_id"),
            context=data.get("context", {}),
            tags=data.get("tags", [])
        )


class WorkingMemory:
    """
    工作记忆（短期记忆）
    容量有限，存储当前活跃的信息
    """
    
    def __init__(self, capacity: int = 10):
        self.capacity = capacity
        self.memories: List[Memory] = []
    
    def add(self, memory: Memory) -> Optional[Memory]:
        """添加记忆，如果超出容量则移除最不重要的"""
        self.memories.append(memory)
        
        if len(self.memories) > self.capacity:
            self.memories.sort(key=lambda m: m.get_importance_score())
            removed = self.memories.pop(0)
            return removed
        
        return None
    
    def get_relevant(self, query: str, limit: int = 5) -> List[Memory]:
        """获取相关的工作记忆（基于关键词匹配）"""
        query_keywords = set(query.lower().split())
        
        scored_memories = []
        for memory in self.memories:
            memory_keywords = set(memory.content.lower().split())
            memory_keywords.update(tag.lower() for tag in memory.tags)
            overlap = len(query_keywords & memory_keywords)
            
            if overlap > 0:
                score = overlap * memory.get_importance_score()
                scored_memories.append((score, memory))
        
        scored_memories.sort(key=lambda x: x[0], reverse=True)
        return [m for _, m in scored_memories[:limit]]
    
    def clear(self):
        """清空工作记忆"""
        self.memories = []
    
    def to_dict(self) -> Dict[str, Any]:
        """转换为字典格式"""
        return {
            "capacity": self.capacity,
            "memories": [m.to_dict() for m in self.memories]
        }
    
    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "WorkingMemory":
        """从字典创建实例"""
        wm = cls(capacity=data.get("capacity", 10))
        wm.memories = [Memory.from_dict(m) for m in data.get("memories", [])]
        return wm


class LongTermMemory:
    """
    长期记忆
    容量较大，存储重要的经历和知识
    """
    
    def __init__(self, capacity: int = 1000):
        self.capacity = capacity
        self.memories: List[Memory] = []
        self.index: Dict[str, List[int]] = {}
    
    def add(self, memory: Memory):
        """添加长期记忆"""
        if len(self.memories) >= self.capacity:
            self._prune()
        
        self.memories.append(memory)
        self._index_memory(len(self.memories) - 1, memory)
    
    def _index_memory(self, idx: int, memory: Memory):
        """为记忆建立索引"""
        keywords = set(memory.content.lower().split())
        keywords.update(tag.lower() for tag in memory.tags)
        
        for keyword in keywords:
            if keyword not in self.index:
                self.index[keyword] = []
            if idx not in self.index[keyword]:
                self.index[keyword].append(idx)
    
    def _prune(self, ratio: float = 0.1):
        """清理最不重要的记忆"""
        if not self.memories:
            return
        
        self.memories.sort(key=lambda m: m.get_importance_score())
        prune_count = max(1, int(len(self.memories) * ratio))
        self.memories = self.memories[prune_count:]
        
        self.index = {}
        for idx, memory in enumerate(self.memories):
            self._index_memory(idx, memory)
    
    def retrieve(
        self,
        query: str,
        limit: int = 10,
        memory_types: Optional[List[MemoryType]] = None
    ) -> List[Memory]:
        """检索相关记忆"""
        query_keywords = set(query.lower().split())
        
        candidate_indices = set()
        for keyword in query_keywords:
            if keyword in self.index:
                candidate_indices.update(self.index[keyword])
        
        candidates = [self.memories[i] for i in candidate_indices if i < len(self.memories)]
        
        if memory_types:
            candidates = [m for m in candidates if m.memory_type in memory_types]
        
        candidates = [m for m in candidates if m.get_importance_score() > 0.1]
        
        scored = []
        for memory in candidates:
            memory_keywords = set(memory.content.lower().split())
            overlap = len(query_keywords & memory_keywords)
            score = overlap * memory.get_importance_score()
            scored.append((score, memory))
        
        scored.sort(key=lambda x: x[0], reverse=True)
        result = [m for s, m in scored[:limit]]
        
        for m in result:
            m.access()
        
        return result
    
    def get_memories_by_type(self, memory_type: MemoryType, limit: int = 20) -> List[Memory]:
        """按类型获取记忆"""
        memories = [m for m in self.memories if m.memory_type == memory_type]
        memories.sort(key=lambda m: m.get_importance_score(), reverse=True)
        return memories[:limit]
    
    def to_dict(self) -> Dict[str, Any]:
        """转换为字典格式"""
        return {
            "capacity": self.capacity,
            "memories": [m.to_dict() for m in self.memories],
            "index": {k: list(v) for k, v in self.index.items()}
        }
    
    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "LongTermMemory":
        """从字典创建实例"""
        ltm = cls(capacity=data.get("capacity", 1000))
        ltm.memories = [Memory.from_dict(m) for m in data.get("memories", [])]
        ltm.index = {k: set(v) for k, v in data.get("index", {}).items()}
        return ltm


class MemorySystem:
    """
    完整的记忆系统
    整合工作记忆和长期记忆
    """
    
    def __init__(
        self,
        working_memory_capacity: int = 10,
        long_term_memory_capacity: int = 1000
    ):
        self.working_memory = WorkingMemory(capacity=working_memory_capacity)
        self.long_term_memory = LongTermMemory(capacity=long_term_memory_capacity)
    
    def encode(
        self,
        content: str,
        memory_type: MemoryType = MemoryType.EPISODIC,
        importance: MemoryImportance = MemoryImportance.MEDIUM,
        emotional_valence: float = 0.0,
        source_agent_id: Optional[str] = None,
        context: Optional[Dict[str, Any]] = None,
        tags: Optional[List[str]] = None
    ) -> Memory:
        """
        编码新记忆
        先存入工作记忆，重要的记忆可能会被转移到长期记忆
        """
        memory = Memory(
            content=content,
            memory_type=memory_type,
            importance=importance,
            emotional_valence=emotional_valence,
            source_agent_id=source_agent_id,
            context=context or {},
            tags=tags or []
        )
        
        removed = self.working_memory.add(memory)
        
        if importance in [MemoryImportance.HIGH, MemoryImportance.CRITICAL]:
            self.long_term_memory.add(memory)
        
        if removed and removed.get_importance_score() > 0.5:
            self.long_term_memory.add(removed)
        
        return memory
    
    def retrieve(
        self,
        query: str,
        limit: int = 10,
        include_working: bool = True
    ) -> List[Memory]:
        """
        检索记忆
        优先从工作记忆获取，然后从长期记忆补充
        """
        results = []
        
        if include_working:
            working_results = self.working_memory.get_relevant(query, limit=min(3, limit))
            results.extend(working_results)
        
        remaining_limit = limit - len(results)
        if remaining_limit > 0:
            ltm_results = self.long_term_memory.retrieve(query, limit=remaining_limit)
            results.extend(ltm_results)
        
        return results[:limit]
    
    def consolidate(self):
        """
        记忆巩固
        将工作记忆中重要的内容转移到长期记忆
        """
        for memory in self.working_memory.memories:
            score = memory.get_importance_score()
            if score > 0.6 or memory.emotional_valence > 0.5:
                self.long_term_memory.add(memory)
    
    def get_memory_context_for_prompt(self, query: str, max_memories: int = 5) -> str:
        """
        获取用于LLM提示的记忆上下文
        """
        memories = self.retrieve(query, limit=max_memories)
        
        if not memories:
            return "你没有关于这个话题的相关记忆。"
        
        context_parts = ["你记得以下相关的信息：\n"]
        
        for i, memory in enumerate(memories, 1):
            type_str = memory.memory_type.value
            importance_str = memory.importance.value
            source_str = f"（来自{memory.source_agent_id}）" if memory.source_agent_id else ""
            
            context_parts.append(
                f"{i}. [{type_str}][{importance_str}] {memory.content}{source_str}"
            )
        
        return "\n".join(context_parts)
    
    def to_dict(self) -> Dict[str, Any]:
        """转换为字典格式"""
        return {
            "working_memory": self.working_memory.to_dict(),
            "long_term_memory": self.long_term_memory.to_dict()
        }
    
    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "MemorySystem":
        """从字典创建实例"""
        ms = cls()
        ms.working_memory = WorkingMemory.from_dict(data.get("working_memory", {}))
        ms.long_term_memory = LongTermMemory.from_dict(data.get("long_term_memory", {}))
        return ms
