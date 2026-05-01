"""
报告生成器
整合所有分析模块，生成完整的预测报告
"""

import uuid
from dataclasses import dataclass, field
from typing import Dict, List, Optional, Any
from datetime import datetime
from enum import Enum
from collections import defaultdict

from ..sandbox import SocialSandbox, Message, SentimentLabel
from ..analysis import (
    SentimentAnalyzer, SentimentTrend,
    OpinionAnalyzer, OpinionCluster,
    PredictionEngine,
    TrendAnalyzer, TrendDetector
)
from ..utils import get_logger


class ReportPriority(Enum):
    """报告优先级"""
    LOW = "低"
    MEDIUM = "中等"
    HIGH = "高"
    CRITICAL = "危急"


@dataclass
class ReportSection:
    """报告章节"""
    title: str
    content: str
    section_type: str = "generic"
    data: Dict[str, Any] = field(default_factory=dict)
    priority: ReportPriority = ReportPriority.MEDIUM
    recommendations: List[str] = field(default_factory=list)


@dataclass
class PredictionReport:
    """完整预测报告"""
    report_id: str = field(default_factory=lambda: str(uuid.uuid4()))
    generated_at: datetime = field(default_factory=datetime.now)
    
    sandbox_id: str = ""
    sandbox_name: str = ""
    
    simulation_summary: Dict[str, Any] = field(default_factory=dict)
    
    sections: List[ReportSection] = field(default_factory=list)
    
    overall_sentiment: Dict[str, Any] = field(default_factory=dict)
    opinion_distribution: Dict[str, Any] = field(default_factory=dict)
    trend_analysis: Dict[str, Any] = field(default_factory=dict)
    risk_assessment: Dict[str, Any] = field(default_factory=dict)
    
    key_findings: List[str] = field(default_factory=list)
    actionable_insights: List[str] = field(default_factory=list)
    recommendations: List[str] = field(default_factory=list)
    
    prediction_confidence: float = 0.0
    report_priority: ReportPriority = ReportPriority.MEDIUM
    
    metadata: Dict[str, Any] = field(default_factory=dict)


class ReportGenerator:
    """
    报告生成器
    整合所有分析结果，生成结构化预测报告
    """
    
    def __init__(self):
        self.sentiment_analyzer = SentimentAnalyzer()
        self.opinion_analyzer = OpinionAnalyzer()
        self.prediction_engine = PredictionEngine()
        self.trend_detector = TrendDetector()
        self.trend_analyzer = TrendAnalyzer()
        
        self._logger = get_logger()
    
    def generate_report(
        self,
        sandbox: SocialSandbox,
        include_risks: bool = True,
        include_trends: bool = True,
        include_predictions: bool = True
    ) -> PredictionReport:
        """
        生成完整的预测报告
        """
        self._logger.info("开始生成预测报告...")
        
        report = PredictionReport(
            sandbox_id=sandbox.sandbox_id,
            sandbox_name=sandbox.name
        )
        
        simulation_summary = sandbox.get_simulation_summary()
        report.simulation_summary = simulation_summary
        
        messages = list(sandbox.messages.values())
        threads = list(sandbox.threads.values())
        agents = list(sandbox.agents.values())
        
        report.sections = []
        
        report.sections.append(self._create_executive_summary(
            simulation_summary, messages, threads
        ))
        
        sentiment_section = self._analyze_sentiment(messages, sandbox.simulation_steps)
        report.sections.append(sentiment_section)
        report.overall_sentiment = sentiment_section.data
        
        opinion_section = self._analyze_opinions(messages, agents)
        report.sections.append(opinion_section)
        report.opinion_distribution = opinion_section.data
        
        if include_trends:
            trend_section = self._analyze_trends(messages, sandbox.topic_popularity)
            report.sections.append(trend_section)
            report.trend_analysis = trend_section.data
        
        if include_predictions:
            prediction_section = self._make_predictions(
                messages, sandbox.network, sandbox.topic_popularity
            )
            report.sections.append(prediction_section)
        
        if include_risks:
            risk_section = self._assess_risks(
                messages, threads, sandbox.simulation_steps
            )
            report.sections.append(risk_section)
            report.risk_assessment = risk_section.data
        
        report.key_findings = self._extract_key_findings(report.sections)
        report.actionable_insights = self._extract_insights(report.sections)
        report.recommendations = self._generate_recommendations(report.sections)
        
        report.report_priority = self._determine_report_priority(report.sections)
        report.prediction_confidence = self._calculate_confidence(report.sections)
        
        self._logger.info(f"报告生成完成，共 {len(report.sections)} 个章节")
        
        return report
    
    def _create_executive_summary(
        self,
        summary: Dict[str, Any],
        messages: List[Message],
        threads: List
    ) -> ReportSection:
        """创建执行摘要"""
        agent_count = summary.get("agent_count", 0)
        message_count = summary.get("message_count", 0)
        thread_count = summary.get("thread_count", 0)
        
        sentiment_dist = summary.get("sentiment_distribution", {})
        total_sentiment = sum(sentiment_dist.values())
        
        if total_sentiment > 0:
            positive_ratio = sentiment_dist.get("very_positive", 0) + sentiment_dist.get("positive", 0)
            negative_ratio = sentiment_dist.get("very_negative", 0) + sentiment_dist.get("negative", 0)
            neutral_ratio = sentiment_dist.get("neutral", 0)
        else:
            positive_ratio = negative_ratio = neutral_ratio = 0
        
        controversial_count = len(summary.get("controversial_threads", []))
        
        content = f"""## 执行摘要

### 模拟概览
- 智能体数量：{agent_count} 个
- 消息总数：{message_count} 条
- 话题线程：{thread_count} 个
- 争议话题：{controversial_count} 个

### 情绪分布
- 正面情绪：{positive_ratio} 条消息
- 中性情绪：{neutral_ratio} 条消息
- 负面情绪：{negative_ratio} 条消息

### 关键观察
模拟已完成所有步骤。详细分析请参见后续章节。
"""
        
        return ReportSection(
            title="执行摘要",
            content=content,
            section_type="summary",
            data=summary,
            priority=ReportPriority.HIGH
        )
    
    def _analyze_sentiment(
        self,
        messages: List[Message],
        steps: List
    ) -> ReportSection:
        """分析情绪"""
        if not messages:
            return ReportSection(
                title="情绪分析",
                content="## 情绪分析\n\n暂无消息数据",
                section_type="sentiment",
                data={},
                priority=ReportPriority.LOW
            )
        
        analysis = self.sentiment_analyzer.analyze_messages(messages)
        
        distribution = analysis.get("distribution", {})
        ratios = analysis.get("ratios", {})
        
        trends = []
        if steps and len(steps) > 0:
            for step in steps:
                if hasattr(step, 'sentiment_summary'):
                    trends.append(step.sentiment_summary)
        
        shifts = []
        if len(trends) > 1:
            for i in range(1, len(trends)):
                prev = trends[i-1]
                curr = trends[i]
                pos_change = curr.get("positive", 0) - prev.get("positive", 0)
                neg_change = curr.get("negative", 0) - prev.get("negative", 0)
                if abs(pos_change) > 0.2 or abs(neg_change) > 0.2:
                    shifts.append({
                        "step": i,
                        "pos_change": pos_change,
                        "neg_change": neg_change
                    })
        
        avg_score = analysis.get("average_score", 0.0)
        
        if avg_score > 0.3:
            overall_tone = "整体偏正面"
        elif avg_score < -0.3:
            overall_tone = "整体偏负面"
        else:
            overall_tone = "整体偏中性"
        
        content = f"""## 情绪分析

### 整体情绪概览
{overall_tone}（平均分：{avg_score:.2f}）

### 情绪分布
- 非常正面：{distribution.get('very_positive', 0)} 条
- 正面：{distribution.get('positive', 0)} 条
- 中性：{distribution.get('neutral', 0)} 条
- 负面：{distribution.get('negative', 0)} 条
- 非常负面：{distribution.get('very_negative', 0)} 条

### 情绪比例
- 正面：{ratios.get('positive', 0):.1%}
- 中性：{ratios.get('neutral', 0):.1%}
- 负面：{ratios.get('negative', 0):.1%}
"""
        
        if shifts:
            content += f"""
### 情绪突变点
检测到 {len(shifts)} 个情绪突变点：
"""
            for s in shifts:
                direction = "正向" if s['pos_change'] > 0 else "负向"
                content += f"- 第 {s['step']} 步：{direction}突变（正面变化：{s['pos_change']:+.1%}，负面变化：{s['neg_change']:+.1%}）\n"
        
        recommendations = []
        if ratios.get('negative', 0) > 0.4:
            recommendations.append("负面情绪占比较高，建议关注潜在不满点")
        if shifts:
            recommendations.append("存在情绪突变，建议追踪触发因素")
        
        return ReportSection(
            title="情绪分析",
            content=content,
            section_type="sentiment",
            data={
                "distribution": distribution,
                "ratios": ratios,
                "average_score": avg_score,
                "shifts": shifts
            },
            priority=ReportPriority.HIGH if ratios.get('negative', 0) > 0.4 else ReportPriority.MEDIUM,
            recommendations=recommendations
        )
    
    def _analyze_opinions(
        self,
        messages: List[Message],
        agents: List
    ) -> ReportSection:
        """分析舆论"""
        clusters = self.opinion_analyzer.cluster_opinions(agents, messages)
        
        distribution = self.opinion_analyzer.analyze_opinion_distribution(messages)
        
        def get_cluster_category(cluster: OpinionCluster) -> str:
            sentiment = cluster.dominant_sentiment.lower()
            if sentiment in ["positive", "very_positive"]:
                return "supporter"
            elif sentiment in ["negative", "very_negative"]:
                return "opponent"
            elif "怀疑" in cluster.name or "质疑" in cluster.name:
                return "skeptic"
            else:
                return "neutral"
        
        cluster_counts = {
            "supporters": len([c for c in clusters if get_cluster_category(c) == "supporter"]),
            "opponents": len([c for c in clusters if get_cluster_category(c) == "opponent"]),
            "neutrals": len([c for c in clusters if get_cluster_category(c) == "neutral"]),
            "skeptics": len([c for c in clusters if get_cluster_category(c) == "skeptic"])
        }
        
        polarization = distribution.get("polarization_score", 0.0)
        
        if polarization > 0.7:
            polarization_desc = "高度两极分化"
        elif polarization > 0.4:
            polarization_desc = "中度两极分化"
        else:
            polarization_desc = "分化程度较低"
        
        content = f"""## 舆论分析

### 舆论分布
- 支持方：{cluster_counts['supporters']} 个群体
- 反对方：{cluster_counts['opponents']} 个群体
- 中立观望：{cluster_counts['neutrals']} 个群体
- 怀疑质疑：{cluster_counts['skeptics']} 个群体

### 两极分化程度
{polarization_desc}（分化指数：{polarization:.2f}）

### 主要观点
"""
        
        for cluster in clusters[:5]:
            representative_text = cluster.center_opinion if cluster.center_opinion else ""
            if not representative_text and cluster.representative_quotes:
                representative_text = cluster.representative_quotes[0] if cluster.representative_quotes else ""
            
            content += f"""
**{cluster.name}**
- 规模：{cluster.size} 个智能体
- 代表性观点：{representative_text[:100] if representative_text else "无"}
"""
        
        recommendations = []
        if polarization > 0.6:
            recommendations.append("舆论高度两极分化，建议关注对立观点")
        if cluster_counts['opponents'] > cluster_counts['supporters']:
            recommendations.append("反对方占优，建议分析反对原因")
        
        return ReportSection(
            title="舆论分析",
            content=content,
            section_type="opinion",
            data={
                "clusters": [c.to_dict() for c in clusters] if clusters and hasattr(clusters[0], 'to_dict') else [],
                "distribution": distribution,
                "polarization": polarization,
                "counts": cluster_counts
            },
            priority=ReportPriority.HIGH if polarization > 0.6 else ReportPriority.MEDIUM,
            recommendations=recommendations
        )
    
    def _analyze_trends(
        self,
        messages: List[Message],
        topic_popularity: Dict[str, int]
    ) -> ReportSection:
        """分析趋势"""
        trends = self.trend_detector.detect_trends(messages)
        
        sorted_topics = sorted(
            topic_popularity.items(),
            key=lambda x: x[1],
            reverse=True
        )[:10]
        
        content = f"""## 趋势分析

### 热门话题
"""
        
        if sorted_topics:
            for topic, count in sorted_topics:
                content += f"- {topic}: {count} 次提及\n"
        else:
            content += "暂无热门话题数据\n"
        
        content += f"""
### 检测到的趋势
"""
        
        if trends:
            for trend in trends[:5]:
                content += f"""
**{trend.keyword}**
- 提及次数：{trend.frequency}
- 趋势强度：{trend.trend_strength.value if hasattr(trend.trend_strength, 'value') else trend.trend_strength}
- 增长率：{trend.growth_rate:.1%}
"""
        else:
            content += "未检测到明显趋势\n"
        
        return ReportSection(
            title="趋势分析",
            content=content,
            section_type="trend",
            data={
                "trends": [
                    {
                        "keyword": t.keyword,
                        "frequency": t.frequency,
                        "growth_rate": t.growth_rate,
                        "trend_strength": t.trend_strength.value if hasattr(t.trend_strength, 'value') else t.trend_strength
                    }
                    for t in trends
                ],
                "popular_topics": dict(sorted_topics)
            },
            priority=ReportPriority.MEDIUM
        )
    
    def _make_predictions(
        self,
        messages: List[Message],
        network,
        topic_popularity: Dict[str, int]
    ) -> ReportSection:
        """生成预测"""
        viral_predictions = []
        for msg in messages[:20]:
            pred = self.prediction_engine.viral_predictor.predict_virality(msg, network)
            viral_predictions.append(pred)
        
        high_viral = [p for p in viral_predictions if p.viral_probability > 0.5]
        
        topic_predictions = []
        for topic, _ in list(topic_popularity.items())[:5]:
            topic_msgs = [
                m for m in messages
                if topic.lower() in m.content.lower()
            ]
            if topic_msgs:
                pred = self.prediction_engine.controversy_predictor.predict_controversy(
                    topic, topic_msgs
                )
                topic_predictions.append(pred)
        
        high_controversy = [p for p in topic_predictions if p.controversy_probability > 0.5]
        
        avg_viral_prob = sum(p.viral_probability for p in viral_predictions) / len(viral_predictions) if viral_predictions else 0.0
        
        content = f"""## 预测分析

### 病毒式传播预测
分析了 {len(viral_predictions)} 条消息的传播潜力

- 高传播潜力消息：{len(high_viral)} 条
- 平均传播概率：{avg_viral_prob:.1%}

"""
        
        if high_viral:
            content += "**高传播潜力消息：\n"
            for pred in high_viral[:3]:
                content += f"""- "{pred.content[:50]}..."
  - 传播概率：{pred.viral_probability:.1%}
  - 预计触达人数：{pred.predicted_reach}
  - 风险因素：{', '.join(pred.risk_factors) if pred.risk_factors else '无'}
"""
        
        content += f"""
### 争议爆发预测
分析了 {len(topic_predictions)} 个话题的争议风险

- 高争议风险话题：{len(high_controversy)} 个
"""
        
        if high_controversy:
            content += "**高争议风险话题：\n"
            for pred in high_controversy:
                content += f"""- {pred.topic}
  - 争议概率：{pred.controversy_probability:.1%}
  - 预计严重程度：{pred.predicted_severity}
  - 预计时间线：{pred.expected_timeline}
  - 触发因素：{', '.join(pred.trigger_indicators) if pred.trigger_indicators else '无'}
"""
        
        recommendations = []
        if len(high_viral) > 0:
            recommendations.append(f"存在 {len(high_viral)} 条消息具有高传播潜力，建议监控传播路径")
        if len(high_controversy) > 0:
            recommendations.append(f"存在 {len(high_controversy)} 个高争议风险话题，建议提前干预")
        
        priority = ReportPriority.HIGH if (len(high_viral) > 2 or len(high_controversy) > 1) else ReportPriority.MEDIUM
        
        return ReportSection(
            title="预测分析",
            content=content,
            section_type="prediction",
            data={
                "viral_predictions": [
                    {
                        "message_id": p.message_id,
                        "content": p.content[:100],
                        "viral_probability": p.viral_probability,
                        "predicted_reach": p.predicted_reach
                    }
                    for p in viral_predictions
                ],
                "controversy_predictions": [
                    {
                        "topic": p.topic,
                        "controversy_probability": p.controversy_probability,
                        "predicted_severity": p.predicted_severity
                    }
                    for p in topic_predictions
                ],
                "high_viral_count": len(high_viral),
                "high_controversy_count": len(high_controversy)
            },
            priority=priority,
            recommendations=recommendations
        )
    
    def _assess_risks(
        self,
        messages: List[Message],
        threads: List,
        steps: List
    ) -> ReportSection:
        """评估风险"""
        negative_messages = [
            m for m in messages
            if m.sentiment in [SentimentLabel.NEGATIVE, SentimentLabel.VERY_NEGATIVE]
        ]
        
        controversial_threads = [
            t for t in threads
            if hasattr(t, 'controversy_level') and t.controversy_level > 0.5
        ]
        
        risk_level = "低"
        risk_factors = []
        
        if messages and len(negative_messages) > len(messages) * 0.4:
            risk_level = "高"
            risk_factors.append("负面情绪占比过高")
        elif messages and len(negative_messages) > len(messages) * 0.25:
            risk_level = "中等"
        
        if len(controversial_threads) > 2:
            if risk_level != "高":
                risk_level = "高"
            risk_factors.append(f"存在 {len(controversial_threads)} 个高争议话题")
        elif len(controversial_threads) > 0:
            if risk_level == "低":
                risk_level = "中等"
        
        escalation_risk = self._assess_escalation_risk(messages, steps)
        
        escalation_desc = "低"
        if escalation_risk > 0.7:
            escalation_desc = "高"
        elif escalation_risk > 0.4:
            escalation_desc = "中等"
        
        content = f"""## 风险评估

### 整体风险等级：{risk_level}

### 风险因素分析
- 负面消息数量：{len(negative_messages)} 条
- 高争议话题数量：{len(controversial_threads)} 个
- 情绪升级风险：{escalation_desc}

### 详细风险分析
"""
        
        if risk_factors:
            content += "**已识别的风险因素：\n"
            for factor in risk_factors:
                content += f"- {factor}\n"
        
        content += f"""
### 升级风险评估
升级风险指数：{escalation_risk:.2f}
"""
        
        recommendations = []
        if risk_level == "高":
            recommendations.append("风险等级较高，建议立即关注并准备应对策略")
        elif risk_level == "中等":
            recommendations.append("存在一定风险，建议持续监控发展态势")
        if len(negative_messages) > 0:
            recommendations.append("建议分析负面情绪的来源和触发点")
        
        priority_map = {
            "低": ReportPriority.LOW,
            "中等": ReportPriority.MEDIUM,
            "高": ReportPriority.HIGH
        }
        
        return ReportSection(
            title="风险评估",
            content=content,
            section_type="risk",
            data={
                "risk_level": risk_level,
                "negative_message_count": len(negative_messages),
                "controversial_thread_count": len(controversial_threads),
                "escalation_risk": escalation_risk,
                "risk_factors": risk_factors
            },
            priority=priority_map.get(risk_level, ReportPriority.MEDIUM),
            recommendations=recommendations
        )
    
    def _assess_escalation_risk(self, messages: List[Message], steps: List) -> float:
        """评估升级风险"""
        if not steps:
            return 0.0
        
        risk_score = 0.0
        
        if messages:
            negative_ratio = len([
                m for m in messages
                if m.sentiment in [SentimentLabel.NEGATIVE, SentimentLabel.VERY_NEGATIVE]
            ]) / max(1, len(messages))
            risk_score += negative_ratio * 0.4
        
        if len(steps) > 1:
            recent_steps = steps[-5:]
            activities = [s.agents_active for s in recent_steps if hasattr(s, 'agents_active')]
            if activities:
                activity_trend = activities[-1] / max(1, activities[0])
                if activity_trend > 1.5:
                    risk_score += 0.3
                elif activity_trend > 1.2:
                    risk_score += 0.15
        
        if messages:
            controversial_count = len([
                m for m in messages
                if hasattr(m, 'controversy_score') and m.controversy_score > 0.5
            ])
            controversial_ratio = controversial_count / max(1, len(messages))
            risk_score += controversial_ratio * 0.3
        
        return min(1.0, risk_score)
    
    def _extract_key_findings(self, sections: List[ReportSection]) -> List[str]:
        """提取关键发现"""
        findings = []
        
        for section in sections:
            if section.section_type == "sentiment":
                ratios = section.data.get("ratios", {})
                if ratios.get("negative", 0) > 0.4:
                    findings.append(f"负面情绪占比较高（{ratios.get('negative', 0):.1%}）")
                elif ratios.get("positive", 0) > 0.6:
                    findings.append(f"整体情绪偏向正面（{ratios.get('positive', 0):.1%}）")
            
            elif section.section_type == "opinion":
                polarization = section.data.get("polarization", 0)
                if polarization > 0.6:
                    findings.append(f"舆论高度两极分化（指数：{polarization:.2f}）")
            
            elif section.section_type == "prediction":
                high_viral = section.data.get("high_viral_count", 0)
                high_controversy = section.data.get("high_controversy_count", 0)
                if high_viral > 0:
                    findings.append(f"检测到 {high_viral} 条高传播潜力消息")
                if high_controversy > 0:
                    findings.append(f"预测 {high_controversy} 个话题存在争议风险")
            
            elif section.section_type == "risk":
                risk_level = section.data.get("risk_level", "低")
                if risk_level in ["高", "中等"]:
                    findings.append(f"整体风险等级：{risk_level}")
        
        return findings
    
    def _extract_insights(self, sections: List[ReportSection]) -> List[str]:
        """提取可操作洞察"""
        insights = []
        
        for section in sections:
            if section.section_type == "sentiment":
                shifts = section.data.get("shifts", [])
                if shifts:
                    insights.append(f"存在 {len(shifts)} 个情绪突变点，建议分析触发因素")
            
            elif section.section_type == "opinion":
                counts = section.data.get("counts", {})
                if counts.get("opponents", 0) > counts.get("supporters", 0):
                    insights.append("反对方占优，建议深入分析反对原因")
            
            elif section.section_type == "trend":
                popular_topics = section.data.get("popular_topics", {})
                if popular_topics:
                    top_topic = list(popular_topics.keys())[0] if popular_topics else ""
                    if top_topic:
                        insights.append(f"热门话题「{top_topic}」关注度最高")
        
        return insights
    
    def _generate_recommendations(self, sections: List[ReportSection]) -> List[str]:
        """生成建议"""
        recommendations = []
        
        for section in sections:
            recommendations.extend(section.recommendations)
        
        return list(set(recommendations))
    
    def _determine_report_priority(self, sections: List[ReportSection]) -> ReportPriority:
        """确定报告优先级"""
        priorities = [s.priority for s in sections]
        
        if ReportPriority.CRITICAL in priorities:
            return ReportPriority.CRITICAL
        elif ReportPriority.HIGH in priorities:
            return ReportPriority.HIGH
        elif ReportPriority.MEDIUM in priorities:
            return ReportPriority.MEDIUM
        
        return ReportPriority.LOW
    
    def _calculate_confidence(self, sections: List[ReportSection]) -> float:
        """计算报告置信度"""
        confidences = []
        
        for section in sections:
            if section.section_type == "sentiment":
                confidences.append(0.8)
            elif section.section_type == "opinion":
                confidences.append(0.7)
            elif section.section_type == "prediction":
                confidences.append(0.6)
            elif section.section_type == "trend":
                confidences.append(0.75)
            elif section.section_type == "risk":
                confidences.append(0.65)
            else:
                confidences.append(0.7)
        
        confidences = [c for c in confidences if c > 0]
        
        return sum(confidences) / len(confidences) if confidences else 0.5
