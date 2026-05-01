"""
预测引擎模块
实现病毒式传播预测、争议爆发预测等功能
"""

import math
from dataclasses import dataclass, field
from typing import Dict, List, Optional, Any, Tuple
from collections import defaultdict
from datetime import datetime, timedelta

from ..sandbox.message import Message
from ..sandbox.social_network import SocialNetwork


@dataclass
class ViralPrediction:
    """病毒式传播预测结果"""
    message_id: str
    content: str
    
    viral_probability: float
    predicted_reach: int
    expected_peak_time: Optional[datetime] = None
    
    risk_factors: List[str] = field(default_factory=list)
    protective_factors: List[str] = field(default_factory=list)
    
    confidence: float = 0.0


@dataclass
class ControversyPrediction:
    """争议爆发预测结果"""
    topic: str
    
    controversy_probability: float
    predicted_severity: str
    expected_timeline: str
    
    trigger_indicators: List[str] = field(default_factory=list)
    involved_groups: List[str] = field(default_factory=list)
    
    confidence: float = 0.0


class ViralPredictor:
    """
    病毒式传播预测器
    基于消息特征和网络结构预测传播潜力
    """
    
    def __init__(self):
        self.viral_keywords = {
            "震惊", "突发", "刚刚", "紧急", "重大", "最新",
            "太可怕", "太意外", "难以置信", "必须看", "赶紧转"
        }
        
        self.emotional_triggers = {
            "愤怒", "恐惧", "惊讶", "兴奋", "感动", "热血"
        }
    
    def predict_virality(
        self,
        message: Message,
        network: SocialNetwork,
        historical_data: Optional[List[Message]] = None
    ) -> ViralPrediction:
        """
        预测单条消息的病毒式传播潜力
        """
        scores = self._calculate_virality_scores(message, network)
        
        viral_probability = self._aggregate_scores(scores)
        
        predicted_reach = self._estimate_reach(message, network, viral_probability)
        
        risk_factors = self._identify_risk_factors(message, scores)
        protective_factors = self._identify_protective_factors(message, scores)
        
        confidence = self._calculate_confidence(scores)
        
        return ViralPrediction(
            message_id=message.message_id,
            content=message.content[:100] if message.content else "",
            viral_probability=viral_probability,
            predicted_reach=predicted_reach,
            risk_factors=risk_factors,
            protective_factors=protective_factors,
            confidence=confidence
        )
    
    def _calculate_virality_scores(
        self,
        message: Message,
        network: SocialNetwork
    ) -> Dict[str, float]:
        """
        计算病毒式传播各维度分数
        """
        scores = {}
        
        content = message.content.lower()
        
        viral_keyword_count = sum(1 for kw in self.viral_keywords if kw in content)
        scores["content_urgency"] = min(1.0, viral_keyword_count * 0.2)
        
        emotional_count = sum(1 for kw in self.emotional_triggers if kw in content)
        scores["emotional_intensity"] = min(1.0, emotional_count * 0.25)
        
        if message.sentiment_score is not None:
            scores["emotional_extremity"] = abs(message.sentiment_score)
        else:
            scores["emotional_extremity"] = 0.0
        
        if message.sender_id != "system" and message.sender_id in network.influence_scores:
            influence = network.influence_scores[message.sender_id]
            scores["sender_influence"] = min(1.0, influence.in_degree / 100.0)
        else:
            scores["sender_influence"] = 0.5
        
        current_engagement = message.get_total_engagement()
        scores["initial_engagement"] = min(1.0, current_engagement / 10.0)
        
        scores["hashtag_count"] = min(1.0, len(message.hashtags) * 0.2)
        scores["mention_count"] = min(1.0, len(message.mentions) * 0.25)
        
        content_length = len(message.content)
        if content_length < 50:
            scores["length_optimality"] = 0.8
        elif content_length < 150:
            scores["length_optimality"] = 1.0
        elif content_length < 300:
            scores["length_optimality"] = 0.6
        else:
            scores["length_optimality"] = 0.3
        
        if "?" in message.content:
            scores["question_format"] = 0.5
        elif "!" in message.content:
            scores["exclamation_format"] = 0.4
        else:
            scores["format_neutral"] = 0.2
        
        return scores
    
    def _aggregate_scores(self, scores: Dict[str, float]) -> float:
        """
        聚合分数计算病毒式传播概率
        """
        weights = {
            "content_urgency": 0.15,
            "emotional_intensity": 0.20,
            "emotional_extremity": 0.15,
            "sender_influence": 0.15,
            "initial_engagement": 0.15,
            "hashtag_count": 0.05,
            "mention_count": 0.05,
            "length_optimality": 0.05,
            "question_format": 0.025,
            "exclamation_format": 0.025,
            "format_neutral": 0.0
        }
        
        total_score = 0.0
        for key, weight in weights.items():
            total_score += scores.get(key, 0.0) * weight
        
        return min(1.0, total_score)
    
    def _estimate_reach(
        self,
        message: Message,
        network: SocialNetwork,
        viral_probability: float
    ) -> int:
        """
        估计传播范围
        """
        base_reach = 0
        
        if message.sender_id != "system":
            followers = network.get_followers(message.sender_id)
            base_reach = len(followers)
        
        viral_multiplier = 1.0 + viral_probability * 9.0
        
        estimated_reach = int(base_reach * viral_multiplier)
        
        return max(1, estimated_reach)
    
    def _identify_risk_factors(
        self,
        message: Message,
        scores: Dict[str, float]
    ) -> List[str]:
        """
        识别病毒式传播风险因素
        """
        risks = []
        
        if scores.get("content_urgency", 0) > 0.3:
            risks.append("内容包含紧急/突发关键词")
        
        if scores.get("emotional_intensity", 0) > 0.4:
            risks.append("情绪强度较高")
        
        if scores.get("emotional_extremity", 0) > 0.5:
            risks.append("情绪极端化")
        
        if scores.get("sender_influence", 0) > 0.3:
            risks.append("发送者具有一定影响力")
        
        if scores.get("initial_engagement", 0) > 0.3:
            risks.append("初始互动量较高")
        
        return risks
    
    def _identify_protective_factors(
        self,
        message: Message,
        scores: Dict[str, float]
    ) -> List[str]:
        """
        识别抑制病毒式传播的因素
        """
        protections = []
        
        if scores.get("content_urgency", 0) < 0.1:
            protections.append("内容无紧急关键词")
        
        if scores.get("emotional_extremity", 0) < 0.2:
            protections.append("情绪较为中立")
        
        if scores.get("length_optimality", 0) < 0.5:
            protections.append("内容长度不适合快速传播")
        
        return protections
    
    def _calculate_confidence(self, scores: Dict[str, float]) -> float:
        """
        计算预测置信度
        """
        data_quality = min(1.0, len(scores) * 0.1)
        
        score_variance = 0.0
        if scores:
            mean = sum(scores.values()) / len(scores)
            score_variance = sum((s - mean) ** 2 for s in scores.values()) / len(scores)
        
        consistency = 1.0 - min(1.0, score_variance)
        
        confidence = data_quality * 0.5 + consistency * 0.5
        
        return confidence


class ControversyPredictor:
    """
    争议爆发预测器
    预测话题是否会引发争议
    """
    
    def __init__(self):
        self.controversial_topics = {
            "政治", "宗教", "种族", "性别", " abortion", "枪支",
            "战争", "暴力", "歧视", "偏见", "仇恨", "阴谋"
        }
        
        self.polarizing_keywords = {
            "应该", "不应该", "必须", "禁止", "支持", "反对",
            "正确", "错误", "好", "坏", "是", "不是"
        }
    
    def predict_controversy(
        self,
        topic: str,
        messages: List[Message],
        agent_opinions: Optional[Dict[str, str]] = None
    ) -> ControversyPrediction:
        """
        预测特定话题的争议爆发风险
        """
        topic_messages = [
            m for m in messages
            if topic.lower() in m.content.lower() or
            any(topic.lower() in t.lower() for t in m.topics)
        ]
        
        scores = self._calculate_controversy_scores(topic, topic_messages, agent_opinions)
        
        controversy_probability = self._aggregate_controversy_scores(scores)
        
        severity = self._predict_severity(controversy_probability, scores)
        
        timeline = self._predict_timeline(scores)
        
        triggers = self._identify_triggers(topic, topic_messages, scores)
        
        groups = self._identify_involved_groups(agent_opinions) if agent_opinions else []
        
        confidence = self._calculate_controversy_confidence(scores, len(topic_messages))
        
        return ControversyPrediction(
            topic=topic,
            controversy_probability=controversy_probability,
            predicted_severity=severity,
            expected_timeline=timeline,
            trigger_indicators=triggers,
            involved_groups=groups,
            confidence=confidence
        )
    
    def _calculate_controversy_scores(
        self,
        topic: str,
        messages: List[Message],
        agent_opinions: Optional[Dict[str, str]] = None
    ) -> Dict[str, float]:
        """
        计算争议相关分数
        """
        scores = {}
        
        topic_lower = topic.lower()
        controversial_match = any(
            ct.lower() in topic_lower
            for ct in self.controversial_topics
        )
        scores["topic_sensitivity"] = 1.0 if controversial_match else 0.0
        
        if messages:
            positive_count = sum(
                1 for m in messages
                if m.sentiment_score is not None and m.sentiment_score > 0.1
            )
            negative_count = sum(
                1 for m in messages
                if m.sentiment_score is not None and m.sentiment_score < -0.1
            )
            
            total = positive_count + negative_count
            if total > 0:
                balance = 1.0 - abs(positive_count - negative_count) / max(positive_count, negative_count)
                scores["sentiment_balance"] = balance
            else:
                scores["sentiment_balance"] = 0.0
            
            polarizing_count = sum(
                1 for m in messages
                if any(pk in m.content for pk in self.polarizing_keywords)
            )
            scores["polarizing_language"] = min(1.0, polarizing_count / max(1, len(messages)))
            
            scores["message_volume"] = min(1.0, len(messages) / 50.0)
            
            engagement_total = sum(m.get_total_engagement() for m in messages)
            scores["engagement_level"] = min(1.0, engagement_total / 100.0)
        
        else:
            scores["sentiment_balance"] = 0.0
            scores["polarizing_language"] = 0.0
            scores["message_volume"] = 0.0
            scores["engagement_level"] = 0.0
        
        if agent_opinions:
            opinions = list(agent_opinions.values())
            support_count = opinions.count("支持")
            oppose_count = opinions.count("反对")
            
            total_opinions = support_count + oppose_count
            if total_opinions > 0:
                opinion_balance = 1.0 - abs(support_count - oppose_count) / max(support_count, oppose_count)
                scores["opinion_polarization"] = opinion_balance
            else:
                scores["opinion_polarization"] = 0.0
        else:
            scores["opinion_polarization"] = 0.0
        
        return scores
    
    def _aggregate_controversy_scores(self, scores: Dict[str, float]) -> float:
        """
        聚合争议分数
        """
        weights = {
            "topic_sensitivity": 0.25,
            "sentiment_balance": 0.20,
            "polarizing_language": 0.15,
            "message_volume": 0.15,
            "engagement_level": 0.15,
            "opinion_polarization": 0.10
        }
        
        total_score = 0.0
        for key, weight in weights.items():
            total_score += scores.get(key, 0.0) * weight
        
        return min(1.0, total_score)
    
    def _predict_severity(
        self,
        probability: float,
        scores: Dict[str, float]
    ) -> str:
        """
        预测争议严重程度
        """
        if probability > 0.8:
            return "极高"
        elif probability > 0.6:
            return "高"
        elif probability > 0.4:
            return "中等"
        elif probability > 0.2:
            return "低"
        else:
            return "极低"
    
    def _predict_timeline(self, scores: Dict[str, float]) -> str:
        """
        预测争议发展时间线
        """
        volume = scores.get("message_volume", 0)
        engagement = scores.get("engagement_level", 0)
        
        if volume > 0.7 or engagement > 0.7:
            return "快速爆发（数小时内）"
        elif volume > 0.4 or engagement > 0.4:
            return "逐步升级（1-3天）"
        elif volume > 0.1 or engagement > 0.1:
            return "缓慢发酵（3-7天）"
        else:
            return "难以预测"
    
    def _identify_triggers(
        self,
        topic: str,
        messages: List[Message],
        scores: Dict[str, float]
    ) -> List[str]:
        """
        识别争议触发因素
        """
        triggers = []
        
        if scores.get("topic_sensitivity", 0) > 0.5:
            triggers.append("话题本身具有争议性")
        
        if scores.get("sentiment_balance", 0) > 0.5:
            triggers.append("正面和负面情绪并存")
        
        if scores.get("polarizing_language", 0) > 0.3:
            triggers.append("存在极化性语言")
        
        if scores.get("message_volume", 0) > 0.3:
            triggers.append("讨论量较高")
        
        if scores.get("engagement_level", 0) > 0.3:
            triggers.append("互动较为活跃")
        
        if scores.get("opinion_polarization", 0) > 0.5:
            triggers.append("观点分布两极化")
        
        return triggers
    
    def _identify_involved_groups(
        self,
        agent_opinions: Dict[str, str]
    ) -> List[str]:
        """
        识别参与争议的群体
        """
        groups = []
        
        opinions = list(agent_opinions.values())
        support_count = opinions.count("支持")
        oppose_count = opinions.count("反对")
        neutral_count = opinions.count("中立")
        
        if support_count > 0:
            groups.append(f"支持方 ({support_count}人)")
        if oppose_count > 0:
            groups.append(f"反对方 ({oppose_count}人)")
        if neutral_count > 0:
            groups.append(f"中立观望 ({neutral_count}人)")
        
        return groups
    
    def _calculate_controversy_confidence(
        self,
        scores: Dict[str, float],
        message_count: int
    ) -> float:
        """
        计算争议预测置信度
        """
        data_sufficiency = min(1.0, message_count / 20.0)
        
        score_coverage = min(1.0, len([s for s in scores.values() if s > 0]) * 0.2)
        
        confidence = data_sufficiency * 0.6 + score_coverage * 0.4
        
        return confidence


class PredictionEngine:
    """
    综合预测引擎
    整合病毒预测和争议预测
    """
    
    def __init__(self):
        self.viral_predictor = ViralPredictor()
        self.controversy_predictor = ControversyPredictor()
    
    def predict_message_impact(
        self,
        message: Message,
        network: SocialNetwork,
        historical_messages: Optional[List[Message]] = None
    ) -> Dict[str, Any]:
        """
        预测单条消息的综合影响
        """
        viral_pred = self.viral_predictor.predict_virality(
            message, network, historical_messages
        )
        
        result = {
            "message_id": message.message_id,
            "viral_probability": viral_pred.viral_probability,
            "predicted_reach": viral_pred.predicted_reach,
            "risk_factors": viral_pred.risk_factors,
            "protective_factors": viral_pred.protective_factors,
            "confidence": viral_pred.confidence,
            "impact_level": self._calculate_impact_level(viral_pred)
        }
        
        return result
    
    def predict_topic_trajectory(
        self,
        topic: str,
        messages: List[Message],
        network: SocialNetwork,
        agent_opinions: Optional[Dict[str, str]] = None
    ) -> Dict[str, Any]:
        """
        预测话题的发展轨迹
        """
        controversy_pred = self.controversy_predictor.predict_controversy(
            topic, messages, agent_opinions
        )
        
        topic_messages = [
            m for m in messages
            if topic.lower() in m.content.lower() or
            any(topic.lower() in t.lower() for t in m.topics)
        ]
        
        viral_scores = []
        for msg in topic_messages[:10]:
            viral_pred = self.viral_predictor.predict_virality(msg, network)
            viral_scores.append(viral_pred.viral_probability)
        
        avg_viral_potential = sum(viral_scores) / len(viral_scores) if viral_scores else 0.0
        
        trajectory = self._predict_trajectory_type(
            controversy_pred.controversy_probability,
            avg_viral_potential
        )
        
        return {
            "topic": topic,
            "controversy_probability": controversy_pred.controversy_probability,
            "predicted_severity": controversy_pred.predicted_severity,
            "expected_timeline": controversy_pred.expected_timeline,
            "viral_potential": avg_viral_potential,
            "trajectory_type": trajectory,
            "trigger_indicators": controversy_pred.trigger_indicators,
            "involved_groups": controversy_pred.involved_groups,
            "confidence": controversy_pred.confidence
        }
    
    def _calculate_impact_level(self, viral_pred: ViralPrediction) -> str:
        """
        计算影响级别
        """
        prob = viral_pred.viral_probability
        
        if prob > 0.8:
            return "极高影响"
        elif prob > 0.6:
            return "高影响"
        elif prob > 0.4:
            return "中等影响"
        elif prob > 0.2:
            return "低影响"
        else:
            return "极低影响"
    
    def _predict_trajectory_type(
        self,
        controversy_prob: float,
        viral_potential: float
    ) -> str:
        """
        预测轨迹类型
        """
        if controversy_prob > 0.6 and viral_potential > 0.6:
            return "风暴式扩散 - 高争议+高传播"
        elif controversy_prob > 0.6:
            return "持续争论 - 高争议+低传播"
        elif viral_potential > 0.6:
            return "病毒式传播 - 低争议+高传播"
        elif controversy_prob > 0.3 or viral_potential > 0.3:
            return "温和发展"
        else:
            return "逐渐平息"
