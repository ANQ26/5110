"""
分析算法模块
实现情绪分析、舆论预测、爆发点检测等功能
"""

from .sentiment import SentimentAnalyzer, SentimentTrend
from .opinion import OpinionAnalyzer, OpinionCluster, OpinionShift
from .prediction import PredictionEngine, ViralPredictor, ControversyPredictor
from .trend import TrendAnalyzer, TrendDetector, TrendForecast, TrendStrength

__all__ = [
    "SentimentAnalyzer", "SentimentTrend",
    "OpinionAnalyzer", "OpinionCluster", "OpinionShift",
    "PredictionEngine", "ViralPredictor", "ControversyPredictor",
    "TrendAnalyzer", "TrendDetector", "TrendForecast", "TrendStrength"
]
