"""
报告格式化器
将预测报告导出为不同格式（Markdown、JSON、HTML等）
"""

import json
from datetime import datetime
from typing import Dict, List, Any, Optional
from enum import Enum

from .generator import PredictionReport, ReportSection, ReportPriority
from ..utils import get_logger


class ExportFormat(Enum):
    """导出格式"""
    MARKDOWN = "markdown"
    JSON = "json"
    HTML = "html"
    PLAINTEXT = "plaintext"


class ReportFormatter:
    """
    报告格式化器
    将PredictionReport转换为各种输出格式
    """
    
    def __init__(self):
        self._logger = get_logger()
    
    def format(
        self,
        report: PredictionReport,
        format_type: ExportFormat = ExportFormat.MARKDOWN
    ) -> str:
        """
        将报告格式化为指定格式
        """
        if format_type == ExportFormat.MARKDOWN:
            return self._to_markdown(report)
        elif format_type == ExportFormat.JSON:
            return self._to_json(report)
        elif format_type == ExportFormat.HTML:
            return self._to_html(report)
        elif format_type == ExportFormat.PLAINTEXT:
            return self._to_plaintext(report)
        else:
            return self._to_markdown(report)
    
    def _to_markdown(self, report: PredictionReport) -> str:
        """转换为Markdown格式"""
        lines = []
        
        lines.append(f"# MirrorFish 群体智能预测报告")
        lines.append("")
        lines.append(f"**报告ID**: {report.report_id}")
        lines.append(f"**生成时间**: {report.generated_at.strftime('%Y-%m-%d %H:%M:%S')}")
        lines.append(f"**沙盒名称**: {report.sandbox_name}")
        lines.append(f"**报告优先级**: {report.report_priority.value}")
        lines.append(f"**预测置信度**: {report.prediction_confidence:.1%}")
        lines.append("")
        lines.append("---")
        lines.append("")
        
        lines.append("## 关键发现")
        lines.append("")
        if report.key_findings:
            for finding in report.key_findings:
                lines.append(f"- {finding}")
        else:
            lines.append("*暂无关键发现*")
        lines.append("")
        
        lines.append("## 可操作洞察")
        lines.append("")
        if report.actionable_insights:
            for insight in report.actionable_insights:
                lines.append(f"- {insight}")
        else:
            lines.append("*暂无可操作洞察*")
        lines.append("")
        
        lines.append("## 建议")
        lines.append("")
        if report.recommendations:
            for i, rec in enumerate(report.recommendations, 1):
                lines.append(f"{i}. {rec}")
        else:
            lines.append("*暂无建议*")
        lines.append("")
        
        lines.append("---")
        lines.append("")
        
        lines.append("## 详细分析")
        lines.append("")
        
        for section in report.sections:
            priority_indicator = ""
            if section.priority == ReportPriority.HIGH:
                priority_indicator = " ⚠️ 高优先级"
            elif section.priority == ReportPriority.CRITICAL:
                priority_indicator = " 🚨 危急"
            
            lines.append(f"### {section.title}{priority_indicator}")
            lines.append("")
            lines.append(section.content)
            lines.append("")
            
            if section.recommendations:
                lines.append("**本章节建议：")
                for rec in section.recommendations:
                    lines.append(f"- {rec}")
                lines.append("")
            
            lines.append("---")
            lines.append("")
        
        lines.append("## 模拟摘要")
        lines.append("")
        
        summary = report.simulation_summary
        if summary:
            lines.append(f"- **智能体数量**: {summary.get('agent_count', 0)}")
            lines.append(f"- **消息总数**: {summary.get('message_count', 0)}")
            lines.append(f"- **话题线程**: {summary.get('thread_count', 0)}")
            
            sentiment = summary.get('sentiment_distribution', {})
            if sentiment:
                lines.append("")
                lines.append("**情绪分布**:")
                lines.append(f"- 非常正面: {sentiment.get('very_positive', 0)}")
                lines.append(f"- 正面: {sentiment.get('positive', 0)}")
                lines.append(f"- 中性: {sentiment.get('neutral', 0)}")
                lines.append(f"- 负面: {sentiment.get('negative', 0)}")
                lines.append(f"- 非常负面: {sentiment.get('very_negative', 0)}")
        else:
            lines.append("*暂无模拟摘要数据*")
        
        lines.append("")
        lines.append("---")
        lines.append("")
        lines.append(f"*由 MirrorFish 群体智能预测系统生成*")
        lines.append(f"*版本: 0.1.0*")
        
        return "\n".join(lines)
    
    def _to_json(self, report: PredictionReport) -> str:
        """转换为JSON格式"""
        report_dict = {
            "report_id": report.report_id,
            "generated_at": report.generated_at.isoformat(),
            "sandbox_id": report.sandbox_id,
            "sandbox_name": report.sandbox_name,
            "report_priority": report.report_priority.value,
            "prediction_confidence": report.prediction_confidence,
            
            "key_findings": report.key_findings,
            "actionable_insights": report.actionable_insights,
            "recommendations": report.recommendations,
            
            "simulation_summary": report.simulation_summary,
            "overall_sentiment": report.overall_sentiment,
            "opinion_distribution": report.opinion_distribution,
            "trend_analysis": report.trend_analysis,
            "risk_assessment": report.risk_assessment,
            
            "sections": [
                {
                    "title": s.title,
                    "content": s.content,
                    "section_type": s.section_type,
                    "priority": s.priority.value,
                    "recommendations": s.recommendations,
                    "data": s.data
                }
                for s in report.sections
            ],
            
            "metadata": report.metadata
        }
        
        return json.dumps(report_dict, ensure_ascii=False, indent=2, default=str)
    
    def _to_html(self, report: PredictionReport) -> str:
        """转换为HTML格式"""
        priority_colors = {
            ReportPriority.LOW: "success",
            ReportPriority.MEDIUM: "info",
            ReportPriority.HIGH: "warning",
            ReportPriority.CRITICAL: "danger"
        }
        
        html_parts = []
        
        html_parts.append("""<!DOCTYPE html>
<html lang="zh-CN">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>MirrorFish 群体智能预测报告</title>
    <style>
        * { box-sizing: border-box; margin: 0; padding: 0; }
        body {
            font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, "Helvetica Neue", Arial, sans-serif;
            line-height: 1.6;
            color: #333;
            max-width: 900px;
            margin: 0 auto;
            padding: 20px;
            background: #f5f5f5;
        }
        .container {
            background: white;
            border-radius: 8px;
            box-shadow: 0 2px 10px rgba(0,0,0,0.1);
            padding: 40px;
        }
        h1 { color: #2c3e50; border-bottom: 3px solid #3498db; padding-bottom: 10px; margin-bottom: 20px; }
        h2 { color: #34495e; margin-top: 30px; margin-bottom: 15px; border-left: 4px solid #3498db; padding-left: 10px; }
        h3 { color: #555; margin-top: 20px; margin-bottom: 10px; }
        .meta { color: #7f8c8d; font-size: 0.9em; margin-bottom: 20px; }
        .meta span { margin-right: 20px; }
        .priority-badge {
            display: inline-block;
            padding: 4px 12px;
            border-radius: 4px;
            font-size: 0.85em;
            font-weight: bold;
        }
        .priority-low { background: #d4edda; color: #155724; }
        .priority-medium { background: #d1ecf1; color: #0c5460; }
        .priority-high { background: #fff3cd; color: #856404; }
        .priority-critical { background: #f8d7da; color: #721c24; }
        ul, ol { margin-left: 25px; margin-bottom: 15px; }
        li { margin-bottom: 5px; }
        .section {
            background: #fafafa;
            border-radius: 6px;
            padding: 20px;
            margin-bottom: 20px;
            border: 1px solid #eaecef;
        }
        .recommendations {
            background: #e8f4fd;
            border-left: 4px solid #3498db;
            padding: 15px;
            margin-top: 15px;
            border-radius: 0 4px 4px 0;
        }
        .summary-grid {
            display: grid;
            grid-template-columns: repeat(auto-fit, minmax(200px, 1fr));
            gap: 15px;
            margin-bottom: 20px;
        }
        .summary-card {
            background: #f8f9fa;
            border-radius: 6px;
            padding: 15px;
            text-align: center;
        }
        .summary-card .value {
            font-size: 2em;
            font-weight: bold;
            color: #3498db;
        }
        .summary-card .label {
            color: #666;
            font-size: 0.9em;
        }
        hr { border: none; border-top: 1px solid #eaecef; margin: 30px 0; }
        pre {
            background: #f6f8fa;
            border-radius: 6px;
            padding: 15px;
            overflow-x: auto;
            white-space: pre-wrap;
        }
        .footer {
            text-align: center;
            color: #7f8c8d;
            font-size: 0.85em;
            margin-top: 40px;
            padding-top: 20px;
            border-top: 1px solid #eaecef;
        }
    </style>
</head>
<body>
<div class="container">
""")
        
        html_parts.append(f"<h1>MirrorFish 群体智能预测报告</h1>")
        
        priority_class = f"priority-{report.report_priority.value.lower()}"
        html_parts.append(f"""
<div class="meta">
    <span><strong>报告ID:</strong> {report.report_id}</span><br>
    <span><strong>生成时间:</strong> {report.generated_at.strftime('%Y-%m-%d %H:%M:%S')}</span><br>
    <span><strong>沙盒:</strong> {report.sandbox_name}</span><br>
    <span><strong>优先级:</strong> <span class="priority-badge {priority_class}">{report.report_priority.value}</span></span><br>
    <span><strong>预测置信度:</strong> {report.prediction_confidence:.1%}</span>
</div>
""")
        
        html_parts.append("<h2>关键发现</h2>")
        if report.key_findings:
            html_parts.append("<ul>")
            for finding in report.key_findings:
                html_parts.append(f"<li>{finding}</li>")
            html_parts.append("</ul>")
        else:
            html_parts.append("<p>暂无关键发现</p>")
        
        html_parts.append("<h2>可操作洞察</h2>")
        if report.actionable_insights:
            html_parts.append("<ul>")
            for insight in report.actionable_insights:
                html_parts.append(f"<li>{insight}</li>")
            html_parts.append("</ul>")
        else:
            html_parts.append("<p>暂无可操作洞察</p>")
        
        html_parts.append("<h2>建议</h2>")
        if report.recommendations:
            html_parts.append("<ol>")
            for rec in report.recommendations:
                html_parts.append(f"<li>{rec}</li>")
            html_parts.append("</ol>")
        else:
            html_parts.append("<p>暂无建议</p>")
        
        html_parts.append("<hr>")
        html_parts.append("<h2>详细分析</h2>")
        
        for section in report.sections:
            sec_priority = section.priority.value.lower()
            sec_priority_class = f"priority-{sec_priority}"
            
            html_parts.append(f"""
<div class="section">
    <h3>{section.title} <span class="priority-badge {sec_priority_class}">{section.priority.value}</span></h3>
    <div>{self._markdown_to_html(section.content)}</div>
""")
            
            if section.recommendations:
                html_parts.append("""
    <div class="recommendations">
        <strong>本章节建议：</strong>
        <ul>
""")
                for rec in section.recommendations:
                    html_parts.append(f"            <li>{rec}</li>")
                html_parts.append("""        </ul>
    </div>
""")
            
            html_parts.append("</div>")
        
        html_parts.append("<h2>模拟摘要</h2>")
        summary = report.simulation_summary
        if summary:
            html_parts.append("""
<div class="summary-grid">
    <div class="summary-card">
        <div class="value">{}</div>
        <div class="label">智能体数量</div>
    </div>
    <div class="summary-card">
        <div class="value">{}</div>
        <div class="label">消息总数</div>
    </div>
    <div class="summary-card">
        <div class="value">{}</div>
        <div class="label">话题线程</div>
    </div>
</div>
""".format(
                summary.get('agent_count', 0),
                summary.get('message_count', 0),
                summary.get('thread_count', 0)
            ))
        
        html_parts.append("""
<div class="footer">
    <p>由 MirrorFish 群体智能预测系统生成 | 版本 0.1.0</p>
</div>
</div>
</body>
</html>
""")
        
        return "".join(html_parts)
    
    def _to_plaintext(self, report: PredictionReport) -> str:
        """转换为纯文本格式"""
        lines = []
        
        lines.append("=" * 70)
        lines.append("                    MirrorFish 群体智能预测报告")
        lines.append("=" * 70)
        lines.append("")
        
        lines.append(f"报告ID: {report.report_id}")
        lines.append(f"生成时间: {report.generated_at.strftime('%Y-%m-%d %H:%M:%S')}")
        lines.append(f"沙盒名称: {report.sandbox_name}")
        lines.append(f"报告优先级: {report.report_priority.value}")
        lines.append(f"预测置信度: {report.prediction_confidence:.1%}")
        lines.append("")
        lines.append("-" * 70)
        lines.append("")
        
        lines.append("【关键发现】")
        lines.append("")
        if report.key_findings:
            for finding in report.key_findings:
                lines.append(f"  * {finding}")
        else:
            lines.append("  暂无关键发现")
        lines.append("")
        
        lines.append("【可操作洞察】")
        lines.append("")
        if report.actionable_insights:
            for insight in report.actionable_insights:
                lines.append(f"  * {insight}")
        else:
            lines.append("  暂无可操作洞察")
        lines.append("")
        
        lines.append("【建议】")
        lines.append("")
        if report.recommendations:
            for i, rec in enumerate(report.recommendations, 1):
                lines.append(f"  {i}. {rec}")
        else:
            lines.append("  暂无建议")
        lines.append("")
        lines.append("-" * 70)
        lines.append("")
        
        lines.append("【详细分析】")
        lines.append("")
        
        for section in report.sections:
            priority_str = f" [{section.priority.value}]"
            lines.append(f"  >> {section.title}{priority_str}")
            lines.append("")
            
            for line in section.content.split('\n'):
                lines.append(f"  {line}")
            lines.append("")
            
            if section.recommendations:
                lines.append("  建议:")
                for rec in section.recommendations:
                    lines.append(f"    - {rec}")
            lines.append("")
            lines.append("  " + "-" * 65)
            lines.append("")
        
        lines.append("【模拟摘要】")
        lines.append("")
        summary = report.simulation_summary
        if summary:
            lines.append(f"  智能体数量: {summary.get('agent_count', 0)}")
            lines.append(f"  消息总数: {summary.get('message_count', 0)}")
            lines.append(f"  话题线程: {summary.get('thread_count', 0)}")
        
        lines.append("")
        lines.append("=" * 70)
        lines.append("            由 MirrorFish 群体智能预测系统生成")
        lines.append("=" * 70)
        
        return "\n".join(lines)
    
    def _markdown_to_html(self, markdown: str) -> str:
        """简单的Markdown到HTML转换"""
        lines = markdown.split('\n')
        html_lines = []
        
        in_list = False
        list_items = []
        
        for line in lines:
            if line.startswith('### '):
                if in_list:
                    html_lines.append(f"<ul>{''.join(list_items)}</ul>")
                    in_list = False
                    list_items = []
                html_lines.append(f"<h4>{line[4:]}</h4>")
            elif line.startswith('## '):
                if in_list:
                    html_lines.append(f"<ul>{''.join(list_items)}</ul>")
                    in_list = False
                    list_items = []
                html_lines.append(f"<h3>{line[3:]}</h3>")
            elif line.startswith('# '):
                if in_list:
                    html_lines.append(f"<ul>{''.join(list_items)}</ul>")
                    in_list = False
                    list_items = []
                html_lines.append(f"<h2>{line[2:]}</h2>")
            elif line.startswith('- ') or line.startswith('* '):
                in_list = True
                list_items.append(f"<li>{line[2:]}</li>")
            elif line.strip() == '':
                if in_list:
                    html_lines.append(f"<ul>{''.join(list_items)}</ul>")
                    in_list = False
                    list_items = []
                html_lines.append("<br>")
            elif line.startswith('**') and line.endswith('**'):
                html_lines.append(f"<strong>{line[2:-2]}</strong>")
            else:
                if in_list and line.strip():
                    list_items.append(f"<li>{line}</li>")
                else:
                    html_lines.append(f"<p>{line}</p>")
        
        if in_list:
            html_lines.append(f"<ul>{''.join(list_items)}</ul>")
        
        return "".join(html_lines)
    
    def save_report(
        self,
        report: PredictionReport,
        filepath: str,
        format_type: ExportFormat = ExportFormat.MARKDOWN
    ) -> str:
        """
        保存报告到文件
        返回保存的文件路径
        """
        from pathlib import Path
        
        content = self.format(report, format_type)
        
        path = Path(filepath)
        path.parent.mkdir(parents=True, exist_ok=True)
        
        with open(path, 'w', encoding='utf-8') as f:
            f.write(content)
        
        self._logger.info(f"报告已保存到: {filepath}")
        
        return str(path)
