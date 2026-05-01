"""
趋势分析模块
实现趋势检测、预测和分析功能
"""

import math
from dataclasses import dataclass, field
from typing import Dict, List, Optional, Any, Tuple
from collections import defaultdict, Counter
from datetime import datetime, timedelta
from enum import Enum

from ..sandbox.message import Message


class TrendStrength(Enum):
    """趋势强度枚举"""
    EMERGING = "新兴"
    GROWING = "增长中"
    PEAKING = "顶峰"
    DECLINING = "下降中"
    SUSTAINED = "持续"


@dataclass
class TrendForecast:
    """趋势预测结果"""
    topic: str
    current_strength: TrendStrength
    trend_direction: str
    
    predicted_peak_time: Optional[datetime] = None
    predicted_duration: Optional[timedelta] = None
    
    growth_rate: float = 0.0
    volatility: float = 0.0
    
    confidence: float = 0.0
    supporting_factors: List[str] = field(default_factory=list)


class TrendDetector:
    """
    趋势检测器
    检测消息流中的新兴趋势和热门话题
    """
    
    def __init__(
        self,
        time_window_hours: float = 24.0,
        min_occurrences: int = 3
    ):
        self.time_window_hours = time_window_hours
        self.min_occurrences = min_occurrences
        
        self.stopwords = {
            "的", "了", "是", "在", "有", "和", "就", "不",
            "人", "都", "一", "一个", "上", "也", "很", "到",
            "说", "要", "去", "你", "会", "着", "没有", "看",
            "好", "自己", "这", "那", "他", "她", "它", "什么"
        }
    
    def detect_trends(
        self,
        messages: List[Message],
        time_buckets: int = 6
    ) -> Dict[str, Dict[str, Any]]:
        """
        检测消息中的趋势话题
        """
        if not messages:
            return {}
        
        sorted_messages = sorted(messages, key=lambda m: m.created_at)
        start_time = sorted_messages[0].created_at
        end_time = sorted_messages[-1].created_at
        
        bucket_duration = (end_time - start_time) / time_buckets if time_buckets > 0 else timedelta(hours=1)
        
        topic_time_series: Dict[str, List[int]] = defaultdict(lambda: [0] * time_buckets)
        
        for msg in sorted_messages:
            msg_time = msg.created_at
            
            bucket_idx = min(
                time_buckets - 1,
                int((msg_time - start_time).total_seconds() / bucket_duration.total_seconds())
            ) if bucket_duration.total_seconds() > 0 else 0
            
            for topic in msg.topics:
                if len(topic) >= 2 and topic.lower() not in self.stopwords:
                    topic_time_series[topic][bucket_idx] += 1
            
            keywords = self._extract_keywords(msg.content)
            for keyword in keywords:
                topic_time_series[keyword][bucket_idx] += 1
        
        trends = {}
        for topic, time_series in topic_time_series.items():
            total_occurrences = sum(time_series)
            
            if total_occurrences < self.min_occurrences:
                continue
            
            trend_analysis = self._analyze_trend_pattern(time_series, topic)
            
            trends[topic] = {
                "topic": topic,
                "total_occurrences": total_occurrences,
                "time_series": time_series,
                "trend_strength": trend_analysis["strength"],
                "trend_direction": trend_analysis["direction"],
                "growth_rate": trend_analysis["growth_rate"],
                "peak_bucket": trend_analysis["peak_bucket"],
                "volatility": trend_analysis["volatility"],
                "momentum": trend_analysis["momentum"]
            }
        
        return trends
    
    def _extract_keywords(self, content: str) -> List[str]:
        """
        从内容中提取关键词（简化版）
        """
        if not content:
            return []
        
        words = []
        i = 0
        n = len(content)
        
        while i < n:
            if '\u4e00' <= content[i] <= '\u9fff':
                j = i + 1
                while j < n and '\u4e00' <= content[j] <= '\u9fff':
                    j += 1
                
                if j - i >= 2:
                    word = content[i:j]
                    if word.lower() not in self.stopwords:
                        words.append(word)
                i = j
            else:
                i += 1
        
        return words
    
    def _analyze_trend_pattern(
        self,
        time_series: List[int],
        topic: str
    ) -> Dict[str, Any]:
        """
        分析趋势模式
        """
        n = len(time_series)
        if n == 0:
            return {
                "strength": TrendStrength.EMERGING,
                "direction": "unknown",
                "growth_rate": 0.0,
                "peak_bucket": 0,
                "volatility": 0.0,
                "momentum": 0.0
            }
        
        if n >= 2:
            first_half = sum(time_series[:n//2])
            second_half = sum(time_series[n//2:])
            
            if first_half > 0:
                growth_rate = (second_half - first_half) / first_half
            else:
                growth_rate = float('inf') if second_half > 0 else 0.0
        else:
            growth_rate = 0.0
        
        peak_value = max(time_series)
        peak_bucket = time_series.index(peak_value)
        
        if n > 1:
            mean = sum(time_series) / n
            variance = sum((x - mean) ** 2 for x in time_series) / n
            volatility = math.sqrt(variance) / (mean if mean > 0 else 1.0)
        else:
            volatility = 0.0
        
        if n >= 3:
            recent = time_series[-3:]
            momentum = 0.0
            for i in range(1, len(recent)):
                if recent[i-1] > 0:
                    momentum += (recent[i] - recent[i-1]) / recent[i-1]
            momentum /= max(1, len(recent) - 1)
        else:
            momentum = 0.0
        
        if n < 3:
            strength = TrendStrength.EMERGING
        elif growth_rate > 0.3 and peak_bucket >= n - 2:
            strength = TrendStrength.GROWING
        elif growth_rate > 0.1 and peak_bucket == n - 1:
            strength = TrendStrength.PEAKING
        elif growth_rate < -0.2:
            strength = TrendStrength.DECLINING
        elif abs(growth_rate) < 0.2 and volatility < 0.5:
            strength = TrendStrength.SUSTAINED
        else:
            strength = TrendStrength.EMERGING
        
        if growth_rate > 0.2:
            direction = "上升"
        elif growth_rate < -0.2:
            direction = "下降"
        else:
            direction = "平稳"
        
        return {
            "strength": strength,
            "direction": direction,
            "growth_rate": growth_rate,
            "peak_bucket": peak_bucket,
            "volatility": volatility,
            "momentum": momentum
        }
    
    def get_emerging_topics(
        self,
        trends: Dict[str, Dict[str, Any]],
        min_growth_rate: float = 0.3
    ) -> List[Dict[str, Any]]:
        """
        获取新兴话题
        """
        emerging = []
        
        for topic, data in trends.items():
            if (data["growth_rate"] > min_growth_rate and
                data["trend_strength"] in [TrendStrength.EMERGING, TrendStrength.GROWING]):
                emerging.append(data)
        
        emerging.sort(key=lambda x: x["growth_rate"], reverse=True)
        return emerging
    
    def get_declining_topics(
        self,
        trends: Dict[str, Dict[str, Any]]
    ) -> List[Dict[str, Any]]:
        """
        获取下降话题
        """
        declining = [
            data for data in trends.values()
            if data["trend_strength"] == TrendStrength.DECLINING
        ]
        declining.sort(key=lambda x: x["growth_rate"])
        return declining


class TrendAnalyzer:
    """
    趋势分析器
    分析趋势特征和预测发展
    """
    
    def __init__(self):
        self.detector = TrendDetector()
    
    def analyze_trend_evolution(
        self,
        messages: List[Message],
        topic: str
    ) -> Dict[str, Any]:
        """
        分析特定话题的演变
        """
        topic_messages = [
            m for m in messages
            if topic.lower() in m.content.lower() or
            any(topic.lower() in t.lower() for t in m.topics)
        ]
        
        if not topic_messages:
            return {
                "topic": topic,
                "message_count": 0,
                "evolution": "不存在"
            }
        
        sorted_messages = sorted(topic_messages, key=lambda m: m.created_at)
        
        time_analysis = self._analyze_time_pattern(sorted_messages)
        
        sentiment_evolution = self._analyze_sentiment_evolution(sorted_messages)
        
        engagement_evolution = self._analyze_engagement_evolution(sorted_messages)
        
        return {
            "topic": topic,
            "message_count": len(topic_messages),
            "time_analysis": time_analysis,
            "sentiment_evolution": sentiment_evolution,
            "engagement_evolution": engagement_evolution,
            "first_appearance": sorted_messages[0].created_at,
            "last_activity": sorted_messages[-1].created_at
        }
    
    def _analyze_time_pattern(
        self,
        messages: List[Message]
    ) -> Dict[str, Any]:
        """
        分析时间模式
        """
        if len(messages) < 2:
            return {
                "duration_hours": 0,
                "peak_activity": None,
                "activity_rate": 0,
                "inter_message_gap": 0
            }
        
        start = messages[0].created_at
        end = messages[-1].created_at
        duration = (end - start).total_seconds() / 3600
        
        activity_counts = defaultdict(int)
        gaps = []
        
        for i in range(1, len(messages)):
            gap = (messages[i].created_at - messages[i-1].created_at).total_seconds()
            gaps.append(gap)
            
            hour = messages[i].created_at.replace(minute=0, second=0, microsecond=0)
            activity_counts[hour] += 1
        
        avg_gap = sum(gaps) / len(gaps) if gaps else 0
        
        peak_hour = max(activity_counts.items(), key=lambda x: x[1])[0] if activity_counts else None
        
        activity_rate = len(messages) / max(duration, 1)
        
        return {
            "duration_hours": duration,
            "peak_activity_hour": peak_hour,
            "messages_per_hour": activity_rate,
            "average_gap_seconds": avg_gap
        }
    
    def _analyze_sentiment_evolution(
        self,
        messages: List[Message]
    ) -> Dict[str, Any]:
        """
        分析情绪演变
        """
        if not messages:
            return {"evolution": []}
        
        n = len(messages)
        window_size = max(1, n // 5)
        
        windows = []
        for i in range(0, n, window_size):
            window = messages[i:i+window_size]
            
            scores = []
            for msg in window:
                if msg.sentiment_score is not None:
                    scores.append(msg.sentiment_score)
            
            if scores:
                avg_score = sum(scores) / len(scores)
            else:
                avg_score = 0.0
            
            windows.append({
                "window_start_idx": i,
                "window_end_idx": min(i+window_size-1, n-1),
                "message_count": len(window),
                "average_sentiment": avg_score
            })
        
        return {
            "windows": windows,
            "overall_sentiment": sum(w["average_sentiment"] for w in windows) / len(windows) if windows else 0.0
        }
    
    def _analyze_engagement_evolution(
        self,
        messages: List[Message]
    ) -> Dict[str, Any]:
        """
        分析互动演变
        """
        if not messages:
            return {"evolution": []}
        
        n = len(messages)
        window_size = max(1, n // 5)
        
        windows = []
        for i in range(0, n, window_size):
            window = messages[i:i+window_size]
            
            total_engagement = sum(m.get_total_engagement() for m in window)
            avg_engagement = total_engagement / len(window) if window else 0
            
            engagement_types = defaultdict(int)
            for msg in window:
                for etype, count in msg.engagement.items():
                    engagement_types[etype] += count
            
            windows.append({
                "window_start_idx": i,
                "total_engagement": total_engagement,
                "average_engagement_per_message": avg_engagement,
                "engagement_breakdown": dict(engagement_types)
            })
        
        return {
            "windows": windows,
            "total_engagement": sum(m.get_total_engagement() for m in messages)
        }
    
    def forecast_trend(
        self,
        trends: Dict[str, Dict[str, Any]],
        topic: str
    ) -> Optional[TrendForecast]:
        """
        预测单个话题的发展趋势
        """
        if topic not in trends:
            return None
        
        data = trends[topic]
        
        strength = data["trend_strength"]
        direction = data["direction"]
        growth_rate = data["growth_rate"]
        volatility = data["volatility"]
        momentum = data["momentum"]
        
        confidence = self._calculate_forecast_confidence(data)
        
        supporting_factors = self._identify_supporting_factors(data)
        
        predicted_peak_time = None
        predicted_duration = None
        
        if strength == TrendStrength.GROWING:
            if momentum > 0.2:
                predicted_duration = timedelta(hours=24)
            elif momentum > 0:
                predicted_duration = timedelta(hours=12)
        
        return TrendForecast(
            topic=topic,
            current_strength=strength,
            trend_direction=direction,
            predicted_peak_time=predicted_peak_time,
            predicted_duration=predicted_duration,
            growth_rate=growth_rate,
            volatility=volatility,
            confidence=confidence,
            supporting_factors=supporting_factors
        )
    
    def _calculate_forecast_confidence(
        self,
        trend_data: Dict[str, Any]
    ) -> float:
        """
        计算预测置信度
        """
        confidence = 0.5
        
        total_occurrences = trend_data.get("total_occurrences", 0)
        if total_occurrences >= 10:
            confidence += 0.2
        elif total_occurrences >= 5:
            confidence += 0.1
        
        volatility = trend_data.get("volatility", 0.5)
        if volatility < 0.3:
            confidence += 0.15
        elif volatility < 0.5:
            confidence += 0.05
        
        return min(1.0, confidence)
    
    def _identify_supporting_factors(
        self,
        trend_data: Dict[str, Any]
    ) -> List[str]:
        """
        识别支持预测的因素
        """
        factors = []
        
        if trend_data.get("momentum", 0) > 0.1:
            factors.append("具有正向动量")
        
        if trend_data.get("volatility", 0.5) < 0.3:
            factors.append("模式相对稳定")
        
        if trend_data.get("total_occurrences", 0) >= 5:
            factors.append("有足够的数据点")
        
        if trend_data.get("trend_strength") == TrendStrength.GROWING:
            factors.append("处于增长阶段")
        elif trend_data.get("trend_strength") == TrendStrength.DECLINING:
            factors.append("处于下降阶段")
        
        return factors
    
    def generate_trend_report(
        self,
        trends: Dict[str, Dict[str, Any]],
        messages: List[Message]
    ) -> Dict[str, Any]:
        """
        生成趋势分析报告
        """
        if not trends:
            return {
                "total_trends": 0,
                "summary": "未检测到趋势"
            }
        
        sorted_trends = sorted(
            trends.values(),
            key=lambda x: x.get("total_occurrences", 0),
            reverse=True
        )
        
        top_trends = sorted_trends[:10]
        
        emerging = self.detector.get_emerging_topics(trends)
        declining = self.detector.get_declining_topics(trends)
        
        strength_distribution = defaultdict(int)
        direction_distribution = defaultdict(int)
        
        for data in trends.values():
            strength_distribution[str(data["trend_strength"].value)] += 1
            direction_distribution[data["trend_direction"]] += 1
        
        return {
            "total_trends": len(trends),
            "top_trends": [
                {
                    "topic": t["topic"],
                    "occurrences": t["total_occurrences"],
                    "strength": t["trend_strength"].value,
                    "direction": t["trend_direction"],
                    "growth_rate": t["growth_rate"]
                }
                for t in top_trends
            ],
            "emerging_topics": [
                {"topic": t["topic"], "growth_rate": t["growth_rate"]}
                for t in emerging[:5]
            ],
            "declining_topics": [
                {"topic": t["topic"], "growth_rate": t["growth_rate"]}
                for t in declining[:5]
            ],
            "distribution": {
                "by_strength": dict(strength_distribution),
                "by_direction": dict(direction_distribution)
            }
        }
