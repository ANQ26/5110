#!/usr/bin/env python
"""
MirrorFish 模块导入测试
"""

import sys

def test_imports():
    """测试所有模块的导入"""
    print("=" * 60)
    print("MirrorFish 模块导入测试")
    print("=" * 60)
    print("")
    
    errors = []
    
    try:
        from mirrorfish import (
            SocialSandbox, AgentGenerator, create_agent_generator,
            ReportGenerator, ReportFormatter, ExportFormat,
            get_logger, save_to_json, load_from_json
        )
        print("[OK] 核心模块导入成功")
    except Exception as e:
        print(f"[FAIL] 核心模块导入失败: {e}")
        errors.append(("核心模块", e))
    
    try:
        from mirrorfish.sandbox import (
            Message, MessageType, MessageThread, SentimentLabel,
            SocialNetwork, ConnectionStrength, RelationshipType,
            SimulationState, SimulationStep
        )
        print("[OK] 沙盒模块导入成功")
    except Exception as e:
        print(f"[FAIL] 沙盒模块导入失败: {e}")
        errors.append(("沙盒模块", e))
    
    try:
        from mirrorfish.agent import (
            Agent, AgentState, AgentProfile, ActionType, AgentAction,
            Personality, PersonalityTrait, EmotionalState,
            Memory, MemoryType, MemoryImportance, MemorySystem,
            Preference, PreferenceType, ValueSystem, InterestProfile
        )
        print("[OK] 智能体模块导入成功")
    except Exception as e:
        print(f"[FAIL] 智能体模块导入失败: {e}")
        errors.append(("智能体模块", e))
    
    try:
        from mirrorfish.atmosphere import (
            AgentGenerator, AtmosphereTemplate, PersonalityArchetype,
            ArchetypeCategory, DiversityController, create_agent_generator
        )
        print("[OK] 氛围编程模块导入成功")
    except Exception as e:
        print(f"[FAIL] 氛围编程模块导入失败: {e}")
        errors.append(("氛围编程模块", e))
    
    try:
        from mirrorfish.analysis import (
            SentimentAnalyzer, SentimentTrend,
            OpinionAnalyzer, OpinionCluster,
            PredictionEngine, ViralPredictor, ControversyPredictor,
            TrendAnalyzer, TrendDetector
        )
        print("[OK] 分析模块导入成功")
    except Exception as e:
        print(f"[FAIL] 分析模块导入失败: {e}")
        errors.append(("分析模块", e))
    
    try:
        from mirrorfish.report import (
            ReportGenerator, PredictionReport, ReportSection, ReportPriority,
            ReportFormatter, ExportFormat
        )
        print("[OK] 报告模块导入成功")
    except Exception as e:
        print(f"[FAIL] 报告模块导入失败: {e}")
        errors.append(("报告模块", e))
    
    print("")
    print("=" * 60)
    
    if errors:
        print(f"测试完成，发现 {len(errors)} 个错误:")
        for name, e in errors:
            print(f"  - {name}: {e}")
        import traceback
        for name, e in errors:
            print(f"\n--- {name} 详细错误 ---")
            traceback.print_exc()
        return False
    else:
        print("所有模块导入测试通过!")
        print("=" * 60)
        return True


if __name__ == "__main__":
    success = test_imports()
    sys.exit(0 if success else 1)
