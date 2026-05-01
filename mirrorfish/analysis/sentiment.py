"""
情绪分析模块
分析消息情绪和群体情绪走向
"""

import re
from dataclasses import dataclass, field
from typing import Dict, List, Optional, Any, Tuple
from collections import defaultdict
from datetime import datetime

from ..sandbox.message import Message, SentimentLabel


@dataclass
class SentimentTrend:
    """情绪趋势记录"""
    timestamp: datetime
    positive_ratio: float
    neutral_ratio: float
    negative_ratio: float
    average_sentiment: float
    message_count: int
    active_agents: int
    
    metadata: Dict[str, Any] = field(default_factory=dict)


class SentimentAnalyzer:
    """
    情绪分析器
    分析单个消息和整体群体的情绪
    """
    
    def __init__(self):
        self.positive_words = {
            "好", "棒", "优秀", "喜欢", "支持", "同意", "开心", "兴奋",
            "成功", "利好", "积极", "伟大", "完美", "满意", "感激", "希望",
            "乐观", "赞同", "认可", "欣赏", "热爱", "推崇", "向往", "期待"
        }
        
        self.negative_words = {
            "坏", "糟", "差", "讨厌", "反对", "不同意", "生气", "愤怒",
            "失败", "糟糕", "消极", "恐怖", "可怕", "失望", "不满", "担忧",
            "悲观", "拒绝", "批评", "厌恶", "鄙视", "恐惧", "焦虑", "绝望"
        }
        
        self.intensifiers = {
            "非常", "特别", "极其", "相当", "特别", "超级", "太", "真",
            "绝对", "完全", "彻底", "极度", "格外", "尤其", "无比"
        }
        
        self.negations = {
            "不", "没", "没有", "非", "并非", "不是", "未", "未曾", "别"
        }
    
    def analyze_message(self, message: Message) -> Tuple[SentimentLabel, float]:
        """
        分析单条消息的情绪
        返回: (情绪标签, 情绪分数 -1.0 到 1.0)
        """
        content = message.content.lower()
        
        words = self._tokenize(content)
        
        positive_score = 0.0
        negative_score = 0.0
        
        for i, word in enumerate(words):
            multiplier = 1.0
            
            j = i - 1
            while j >= 0 and j >= max(0, i - 3):
                if words[j] in self.intensifiers:
                    multiplier *= 1.5
                elif words[j] in self.negations:
                    multiplier *= -1.0
                j -= 1
            
            if word in self.positive_words:
                positive_score += multiplier
            elif word in self.negative_words:
                negative_score += multiplier
        
        total = positive_score + negative_score
        if total == 0:
            return (SentimentLabel.NEUTRAL, 0.0)
        
        net_score = (positive_score - negative_score) / max(abs(positive_score), abs(negative_score), 1.0)
        net_score = max(-1.0, min(1.0, net_score))
        
        if net_score > 0.5:
            label = SentimentLabel.VERY_POSITIVE
        elif net_score > 0.1:
            label = SentimentLabel.POSITIVE
        elif net_score < -0.5:
            label = SentimentLabel.VERY_NEGATIVE
        elif net_score < -0.1:
            label = SentimentLabel.NEGATIVE
        else:
            label = SentimentLabel.NEUTRAL
        
        return (label, net_score)
    
    def _tokenize(self, text: str) -> List[str]:
        """简单的中文分词"""
        words = []
        i = 0
        n = len(text)
        
        while i < n:
            matched = False
            
            for length in [4, 3, 2]:
                if i + length <= n:
                    word = text[i:i+length]
                    if word in self.positive_words or word in self.negative_words:
                        words.append(word)
                        i += length
                        matched = True
                        break
            
            if not matched:
                if text[i] not in '，。！？；：""''（）【】\s':
                    words.append(text[i])
                i += 1
        
        return words
    
    def analyze_messages(self, messages: List[Message]) -> Dict[str, Any]:
        """
        批量分析消息情绪
        """
        if not messages:
            return {
                "distribution": {
                    "very_positive": 0,
                    "positive": 0,
                    "neutral": 0,
                    "negative": 0,
                    "very_negative": 0
                },
                "ratios": {
                    "positive": 0.0,
                    "neutral": 0.0,
                    "negative": 0.0
                },
                "average_score": 0.0,
                "message_count": 0
            }
        
        distribution = {
            "very_positive": 0,
            "positive": 0,
            "neutral": 0,
            "negative": 0,
            "very_negative": 0
        }
        
        total_score = 0.0
        
        for msg in messages:
            label, score = self.analyze_message(msg)
            total_score += score
            
            if label == SentimentLabel.VERY_POSITIVE:
                distribution["very_positive"] += 1
            elif label == SentimentLabel.POSITIVE:
                distribution["positive"] += 1
            elif label == SentimentLabel.NEUTRAL:
                distribution["neutral"] += 1
            elif label == SentimentLabel.NEGATIVE:
                distribution["negative"] += 1
            elif label == SentimentLabel.VERY_NEGATIVE:
                distribution["very_negative"] += 1
        
        total = len(messages)
        positive_total = distribution["very_positive"] + distribution["positive"]
        negative_total = distribution["very_negative"] + distribution["negative"]
        
        ratios = {
            "positive": positive_total / total,
            "neutral": distribution["neutral"] / total,
            "negative": negative_total / total
        }
        
        return {
            "distribution": distribution,
            "ratios": ratios,
            "average_score": total_score / total,
            "message_count": total
        }
    
    def analyze_sentiment_trend(
        self,
        messages: List[Message],
        time_windows: Optional[List[datetime]] = None
    ) -> List[SentimentTrend]:
        """
        分析情绪趋势
        """
        if not messages:
            return []
        
        sorted_messages = sorted(messages, key=lambda m: m.created_at)
        
        trends = []
        window_size = max(1, len(sorted_messages) // 10)
        
        for i in range(0, len(sorted_messages), window_size):
            window_messages = sorted_messages[i:i+window_size]
            
            analysis = self.analyze_messages(window_messages)
            
            trend = SentimentTrend(
                timestamp=window_messages[0].created_at,
                positive_ratio=analysis["ratios"]["positive"],
                neutral_ratio=analysis["ratios"]["neutral"],
                negative_ratio=analysis["ratios"]["negative"],
                average_sentiment=analysis["average_score"],
                message_count=len(window_messages),
                active_agents=len(set(m.sender_id for m in window_messages))
            )
            trends.append(trend)
        
        return trends
    
    def detect_sentiment_shifts(
        self,
        trends: List[SentimentTrend],
        threshold: float = 0.3
    ) -> List[Dict[str, Any]]:
        """
        检测情绪突变点
        """
        if len(trends) < 2:
            return []
        
        shifts = []
        
        for i in range(1, len(trends)):
            prev = trends[i-1]
            curr = trends[i]
            
            pos_change = curr.positive_ratio - prev.positive_ratio
            neg_change = curr.negative_ratio - prev.negative_ratio
            score_change = curr.average_sentiment - prev.average_sentiment
            
            if abs(pos_change) > threshold or abs(neg_change) > threshold or abs(score_change) > threshold * 0.5:
                shift_type = "positive" if score_change > 0 else "negative"
                
                shifts.append({
                    "index": i,
                    "timestamp": curr.timestamp,
                    "type": shift_type,
                    "positive_change": pos_change,
                    "negative_change": neg_change,
                    "score_change": score_change,
                    "message_count_before": prev.message_count,
                    "message_count_after": curr.message_count
                })
        
        return shifts
    
    def calculate_emotional_volatility(
        self,
        trends: List[SentimentTrend]
    ) -> float:
        """
        计算情绪波动性
        """
        if len(trends) < 2:
            return 0.0
        
        changes = []
        for i in range(1, len(trends)):
            change = abs(trends[i].average_sentiment - trends[i-1].average_sentiment)
            changes.append(change)
        
        if not changes:
            return 0.0
        
        return sum(changes) / len(changes)
