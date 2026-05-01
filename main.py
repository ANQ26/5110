"""
MirrorFish - 群体智能预测系统
主程序入口
"""

import argparse
import sys
import random
from pathlib import Path
from datetime import datetime
from typing import Optional, List

from mirrorfish import (
    SocialSandbox, AgentGenerator, create_agent_generator,
    ReportGenerator, ReportFormatter, ExportFormat,
    ConnectionStrength, SimulationState,
    LLMConfig, ConfigManager,
    get_logger, save_to_json, load_from_json
)


def run_simulation(
    agent_count: int = 50,
    simulation_steps: int = 20,
    seed_content: Optional[str] = None,
    seed_topics: Optional[List[str]] = None,
    atmosphere_type: str = "default",
    output_dir: str = "./output",
    save_reports: bool = True,
    checkpoint_dir: Optional[str] = None,
    auto_save_interval: int = 10,
    enable_progress_bar: bool = True,
    use_mock_llm: bool = True,
    resume_from: Optional[str] = None
):
    """
    运行完整的模拟流程
    
    Args:
        agent_count: 智能体数量
        simulation_steps: 模拟步骤数
        seed_content: 种子信息内容
        seed_topics: 种子话题列表
        atmosphere_type: 氛围类型 (default, political, tech, financial)
        output_dir: 输出目录
        save_reports: 是否保存报告
        checkpoint_dir: 检查点保存目录
        auto_save_interval: 自动保存间隔（步数）
        enable_progress_bar: 是否启用进度条
        use_mock_llm: 是否使用 Mock LLM（无需真实 API）
        resume_from: 从指定检查点恢复
    """
    logger = get_logger()
    
    if use_mock_llm:
        logger.info("=" * 60)
        logger.info("       MirrorFish 群体智能预测系统 (Mock 模式)")
        logger.info("=" * 60)
        logger.info("提示: Mock 模式无需真实 LLM API，适合开发测试")
    else:
        logger.info("=" * 60)
        logger.info("       MirrorFish 群体智能预测系统")
        logger.info("=" * 60)
    
    logger.info(f"")
    logger.info(f"配置参数:")
    logger.info(f"  - 智能体数量: {agent_count}")
    logger.info(f"  - 模拟步骤: {simulation_steps}")
    logger.info(f"  - 氛围类型: {atmosphere_type}")
    logger.info(f"  - 输出目录: {output_dir}")
    logger.info(f"  - Mock 模式: {'是' if use_mock_llm else '否'}")
    logger.info(f"  - 进度条: {'启用' if enable_progress_bar else '禁用'}")
    if checkpoint_dir:
        logger.info(f"  - 检查点目录: {checkpoint_dir}")
        logger.info(f"  - 自动保存间隔: {auto_save_interval} 步")
    if resume_from:
        logger.info(f"  - 从检查点恢复: {resume_from}")
    logger.info(f"")
    
    sandbox = None
    
    if resume_from:
        logger.info(f"从检查点恢复模拟: {resume_from}")
        try:
            sandbox_data = load_from_json(resume_from)
            sandbox = SocialSandbox.from_dict(sandbox_data)
            logger.info(f"  检查点加载成功")
            logger.info(f"  当前步数: {sandbox.current_step}")
            logger.info(f"  智能体数量: {len(sandbox.agents)}")
        except Exception as e:
            logger.error(f"无法加载检查点: {e}")
            logger.info("将创建新的沙盒...")
            sandbox = None
    
    if sandbox is None:
        logger.info("步骤 1/5: 创建社交媒体沙盒...")
        sandbox = SocialSandbox(
            name="MirrorFish_Simulation",
            max_agents=agent_count * 2,
            max_messages=100000,
            checkpoint_dir=checkpoint_dir,
            auto_save_interval=auto_save_interval,
            enable_progress_bar=enable_progress_bar
        )
        logger.info(f"  沙盒创建完成: {sandbox.sandbox_id}")
        
        logger.info(f"步骤 2/5: 生成智能体群体 (氛围类型: {atmosphere_type})...")
        generator = create_agent_generator(atmosphere_type)
        agents = generator.generate_agents(count=agent_count, enforce_diversity=True)
        
        for agent in agents:
            sandbox.add_agent(agent)
        
        logger.info(f"  成功添加 {len(agents)} 个智能体到沙盒")
        
        logger.info("步骤 3/5: 建立社交网络连接...")
        agent_ids = list(sandbox.agents.keys())
        
        for i, agent_id in enumerate(agent_ids):
            num_connections = random.randint(3, min(15, len(agent_ids) - 1))
            possible_connections = [aid for aid in agent_ids if aid != agent_id]
            random.shuffle(possible_connections)
            
            for target_id in possible_connections[:num_connections]:
                sandbox.connect_agents(
                    from_agent_id=agent_id,
                    to_agent_id=target_id,
                    strength=random.choice([ConnectionStrength.WEAK, ConnectionStrength.MEDIUM, ConnectionStrength.STRONG])
                )
        
        logger.info(f"  社交网络建立完成")
        
        if seed_content:
            logger.info("步骤 4/5: 注入种子信息...")
            sandbox.inject_seed_message(
                content=seed_content,
                topics=seed_topics or ["模拟话题"],
                hashtags=[f"#{t.replace(' ', '')}" for t in seed_topics] if seed_topics else []
            )
            logger.info(f"  种子信息已注入: {seed_content[:50]}...")
        else:
            logger.info("步骤 4/5: 未提供种子信息，跳过注入步骤")
    else:
        logger.info("跳过沙盒创建步骤，从检查点恢复")
    
    logger.info(f"步骤 5/5: 运行模拟 ({simulation_steps} 步)...")
    
    def step_callback(step_data):
        logger.info(f"  [步骤 {step_data.step_number}] "
                   f"活跃智能体: {step_data.agents_active}, "
                   f"消息: {step_data.messages_generated}, "
                   f"评论: {step_data.comments_made}, "
                   f"分享: {step_data.shares_made}")
    
    try:
        simulation_results = sandbox.run_simulation(
            steps=simulation_steps,
            callback=step_callback,
            auto_save=checkpoint_dir is not None
        )
    except KeyboardInterrupt:
        logger.warning("\n用户中断，准备保存检查点...")
        if checkpoint_dir and sandbox.current_step > 0:
            sandbox._save_checkpoint()
            logger.info(f"检查点已保存到: {checkpoint_dir}")
        raise
    
    if sandbox.state == SimulationState.INTERRUPTED:
        logger.info("")
        logger.warning("模拟被中断，但状态已保存")
        if checkpoint_dir:
            logger.info(f"可以使用 --resume 选项从检查点继续运行")
    else:
        logger.info(f"")
        logger.info("模拟完成!")
        logger.info(f"")
    
    logger.info("生成分析报告...")
    report_generator = ReportGenerator()
    report = report_generator.generate_report(
        sandbox=sandbox,
        include_risks=True,
        include_trends=True,
        include_predictions=True
    )
    
    logger.info(f"")
    logger.info("=" * 60)
    logger.info("模拟结果摘要")
    logger.info("=" * 60)
    logger.info(f"")
    logger.info(f"报告优先级: {report.report_priority.value}")
    logger.info(f"预测置信度: {report.prediction_confidence:.1%}")
    logger.info(f"")
    
    if report.key_findings:
        logger.info("关键发现:")
        for finding in report.key_findings:
            logger.info(f"  - {finding}")
        logger.info(f"")
    
    if report.recommendations:
        logger.info("建议:")
        for i, rec in enumerate(report.recommendations, 1):
            logger.info(f"  {i}. {rec}")
        logger.info(f"")
    
    if save_reports:
        output_path = Path(output_dir)
        output_path.mkdir(parents=True, exist_ok=True)
        
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        
        formatter = ReportFormatter()
        
        markdown_path = output_path / f"report_{timestamp}.md"
        formatter.save_report(report, str(markdown_path), ExportFormat.MARKDOWN)
        logger.info(f"Markdown报告已保存: {markdown_path}")
        
        json_path = output_path / f"report_{timestamp}.json"
        formatter.save_report(report, str(json_path), ExportFormat.JSON)
        logger.info(f"JSON报告已保存: {json_path}")
        
        html_path = output_path / f"report_{timestamp}.html"
        formatter.save_report(report, str(html_path), ExportFormat.HTML)
        logger.info(f"HTML报告已保存: {html_path}")
        
        sandbox_path = output_path / f"sandbox_{timestamp}.json"
        save_to_json(sandbox.to_dict(), str(sandbox_path))
        logger.info(f"沙盒状态已保存: {sandbox_path}")
        
        logger.info(f"")
        logger.info(f"所有输出已保存到: {output_path}")
    
    logger.info(f"")
    logger.info("=" * 60)
    logger.info("MirrorFish 模拟完成")
    logger.info("=" * 60)
    
    return sandbox, report


def list_archetypes():
    """列出所有可用的智能体原型"""
    generator = AgentGenerator()
    stats = generator.get_archetype_stats()
    
    print("=" * 60)
    print("可用的智能体原型")
    print("=" * 60)
    print(f"")
    print(f"共 {stats['total_archetypes']} 个原型:")
    print(f"")
    
    for archetype in stats['archetypes']:
        print(f"【{archetype['name']}】 ({archetype['category']})")
        print(f"  {archetype['description']}")
        print(f"  典型兴趣: {', '.join(archetype['typical_interests'])}")
        print(f"  生成权重: {archetype['weight']}")
        print(f"")


def main():
    """主函数"""
    parser = argparse.ArgumentParser(
        description="MirrorFish - 群体智能预测系统",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
示例用法:
  # 基础模拟（Mock 模式，无需 API）
  python main.py --agents 50 --steps 20
  
  # 使用真实 LLM API
  python main.py --agents 100 --steps 30 --no-mock
  
  # 启用检查点和自动保存
  python main.py --agents 50 --steps 50 --checkpoint-dir ./checkpoints
  
  # 从检查点恢复
  python main.py --resume ./checkpoints/checkpoint_20250629_123456.json
  
  # 政治氛围模拟
  python main.py --atmosphere political --seed "新政策草案" --topics "政策"
  
  # 列出所有智能体原型
  python main.py --list-archetypes
        """
    )
    
    parser.add_argument(
        "--agents", "-a",
        type=int,
        default=50,
        help="智能体数量 (默认: 50)"
    )
    
    parser.add_argument(
        "--steps", "-s",
        type=int,
        default=20,
        help="模拟步骤数 (默认: 20)"
    )
    
    parser.add_argument(
        "--seed",
        type=str,
        default=None,
        help="种子信息内容 (如政策草案、新闻等)"
    )
    
    parser.add_argument(
        "--topics",
        nargs="+",
        default=["模拟话题"],
        help="种子话题列表 (默认: ['模拟话题'])"
    )
    
    parser.add_argument(
        "--atmosphere",
        type=str,
        default="default",
        choices=["default", "political", "tech", "financial"],
        help="氛围类型 (default, political, tech, financial) (默认: default)"
    )
    
    parser.add_argument(
        "--output", "-o",
        type=str,
        default="./output",
        help="输出目录 (默认: ./output)"
    )
    
    parser.add_argument(
        "--no-save",
        action="store_true",
        help="不保存报告到文件"
    )
    
    parser.add_argument(
        "--list-archetypes",
        action="store_true",
        help="列出所有可用的智能体原型"
    )
    
    parser.add_argument(
        "--checkpoint-dir",
        type=str,
        default=None,
        help="检查点保存目录 (启用后自动保存)"
    )
    
    parser.add_argument(
        "--auto-save-interval",
        type=int,
        default=10,
        help="自动保存间隔（步数）(默认: 10)"
    )
    
    parser.add_argument(
        "--no-progress",
        action="store_true",
        help="禁用进度条"
    )
    
    parser.add_argument(
        "--no-mock",
        action="store_true",
        help="使用真实 LLM API（默认使用 Mock 模式，无需 API）"
    )
    
    parser.add_argument(
        "--resume",
        type=str,
        default=None,
        help="从指定检查点文件恢复模拟"
    )
    
    args = parser.parse_args()
    
    if args.list_archetypes:
        list_archetypes()
        return
    
    try:
        run_simulation(
            agent_count=args.agents,
            simulation_steps=args.steps,
            seed_content=args.seed,
            seed_topics=args.topics,
            atmosphere_type=args.atmosphere,
            output_dir=args.output,
            save_reports=not args.no_save,
            checkpoint_dir=args.checkpoint_dir,
            auto_save_interval=args.auto_save_interval,
            enable_progress_bar=not args.no_progress,
            use_mock_llm=not args.no_mock,
            resume_from=args.resume
        )
    except KeyboardInterrupt:
        print("\n\n用户中断，退出...")
        sys.exit(0)
    except Exception as e:
        logger = get_logger()
        logger.error(f"执行出错: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)


if __name__ == "__main__":
    main()
