"""
多样性控制模块
确保智能体群体具有合适的多样性水平
"""

import math
from dataclasses import dataclass, field
from typing import Dict, List, Optional, Any, Tuple
from collections import Counter, defaultdict

from ..agent import Agent, PersonalityTrait
from .generator import PersonalityArchetype, ArchetypeCategory


@dataclass
class PopulationDiversityMetrics:
    """
    群体多样性度量
    """
    total_agents: int = 0
    
    personality_diversity: Dict[str, float] = field(default_factory=dict)
    archetype_distribution: Dict[str, int] = field(default_factory=dict)
    
    age_distribution: Dict[str, int] = field(default_factory=dict)
    occupation_distribution: Dict[str, int] = field(default_factory=dict)
    education_distribution: Dict[str, int] = field(default_factory=dict)
    
    interest_diversity: float = 0.0
    belief_diversity: float = 0.0
    
    political_compass_spread: Dict[str, float] = field(default_factory=dict)
    
    shannon_entropy: Dict[str, float] = field(default_factory=dict)
    simpson_index: Dict[str, float] = field(default_factory=dict)
    
    overall_diversity_score: float = 0.0


class DiversityController:
    """
    多样性控制器
    监控和控制智能体群体的多样性水平
    """
    
    def __init__(
        self,
        target_diversity: float = 0.7,
        min_archetype_representation: float = 0.05
    ):
        self.target_diversity = target_diversity
        self.min_archetype_representation = min_archetype_representation
    
    def calculate_shannon_entropy(self, counts: Dict[str, int]) -> float:
        """
        计算香农熵
        用于度量分布的多样性
        """
        total = sum(counts.values())
        if total == 0:
            return 0.0
        
        entropy = 0.0
        for count in counts.values():
            if count > 0:
                p = count / total
                entropy -= p * math.log(p)
        
        max_entropy = math.log(len(counts)) if counts else 0.0
        normalized_entropy = entropy / max_entropy if max_entropy > 0 else 0.0
        
        return normalized_entropy
    
    def calculate_simpson_index(self, counts: Dict[str, int]) -> float:
        """
        计算辛普森多样性指数
        值越高表示多样性越高
        """
        total = sum(counts.values())
        if total < 2:
            return 1.0
        
        sum_squares = sum((count * (count - 1)) for count in counts.values())
        denominator = total * (total - 1)
        
        if denominator == 0:
            return 1.0
        
        simpson = 1.0 - (sum_squares / denominator)
        return simpson
    
    def calculate_personality_diversity(
        self,
        agents: List[Agent]
    ) -> Dict[PersonalityTrait, float]:
        """
        计算性格特征的多样性
        基于五大人格模型的方差
        """
        if not agents:
            return {}
        
        trait_values: Dict[PersonalityTrait, List[float]] = defaultdict(list)
        
        for agent in agents:
            for trait, value in agent.personality.traits.items():
                trait_values[trait].append(value)
        
        diversity: Dict[PersonalityTrait, float] = {}
        
        for trait, values in trait_values.items():
            if len(values) < 2:
                diversity[trait] = 0.0
                continue
            
            mean = sum(values) / len(values)
            variance = sum((x - mean) ** 2 for x in values) / len(values)
            
            max_variance = 0.25
            normalized_variance = min(1.0, variance / max_variance)
            
            diversity[trait] = normalized_variance
        
        return diversity
    
    def calculate_interest_diversity(self, agents: List[Agent]) -> float:
        """
        计算兴趣多样性
        """
        if not agents:
            return 0.0
        
        all_interests: Counter = Counter()
        
        for agent in agents:
            for interest in agent.interests.primary_interests:
                all_interests[interest] += 1
            for interest in agent.interests.secondary_interests:
                all_interests[interest] += 0.5
        
        if not all_interests:
            return 0.0
        
        interest_counts = {k: int(v * 2) for k, v in all_interests.items()}
        
        entropy = self.calculate_shannon_entropy(interest_counts)
        return entropy
    
    def calculate_belief_diversity(self, agents: List[Agent]) -> float:
        """
        计算信念多样性
        """
        if not agents:
            return 0.0
        
        all_beliefs: Counter = Counter()
        
        for agent in agents:
            for belief in agent.personality.core_beliefs:
                all_beliefs[belief] += 1
        
        if not all_beliefs:
            return 0.0
        
        belief_counts = dict(all_beliefs)
        
        entropy = self.calculate_shannon_entropy(belief_counts)
        return entropy
    
    def calculate_political_spread(self, agents: List[Agent]) -> Dict[str, float]:
        """
        计算政治倾向分布
        """
        if not agents:
            return {"economic_spread": 0.0, "social_spread": 0.0, "centroid": (0.0, 0.0)}
        
        economic_values: List[float] = []
        social_values: List[float] = []
        
        for agent in agents:
            econ, social = agent.values.get_political_compass()
            economic_values.append(econ)
            social_values.append(social)
        
        def calculate_spread(values: List[float]) -> float:
            if len(values) < 2:
                return 0.0
            mean = sum(values) / len(values)
            variance = sum((x - mean) ** 2 for x in values) / len(values)
            max_variance = 1.0
            return min(1.0, math.sqrt(variance) / math.sqrt(max_variance))
        
        economic_spread = calculate_spread(economic_values)
        social_spread = calculate_spread(social_values)
        
        economic_centroid = sum(economic_values) / len(economic_values)
        social_centroid = sum(social_values) / len(social_values)
        
        return {
            "economic_spread": economic_spread,
            "social_spread": social_spread,
            "centroid": (economic_centroid, social_centroid)
        }
    
    def measure_diversity(
        self,
        agents: List[Agent],
        archetypes: Optional[List[PersonalityArchetype]] = None
    ) -> PopulationDiversityMetrics:
        """
        综合度量群体多样性
        """
        metrics = PopulationDiversityMetrics()
        metrics.total_agents = len(agents)
        
        if not agents:
            return metrics
        
        personality_div = self.calculate_personality_diversity(agents)
        metrics.personality_diversity = {
            trait.value: value 
            for trait, value in personality_div.items()
        }
        
        if archetypes:
            archetype_names = {a.name for a in archetypes}
            archetype_counts: Dict[str, int] = defaultdict(int)
            
            for agent in agents:
                matched = False
                if archetypes:
                    for archetype in archetypes:
                        match_score = 0
                        for trait, target_value in archetype.trait_overrides.items():
                            actual_value = agent.personality.traits.get(trait, 0.5)
                            if abs(actual_value - target_value) < 0.2:
                                match_score += 1
                        
                        if match_score >= 3:
                            archetype_counts[archetype.name] += 1
                            matched = True
                            break
                
                if not matched:
                    archetype_counts["其他"] += 1
            
            metrics.archetype_distribution = dict(archetype_counts)
            metrics.shannon_entropy["archetype"] = self.calculate_shannon_entropy(dict(archetype_counts))
            metrics.simpson_index["archetype"] = self.calculate_simpson_index(dict(archetype_counts))
        
        age_counts: Counter = Counter(a.profile.age_range for a in agents)
        metrics.age_distribution = dict(age_counts)
        metrics.shannon_entropy["age"] = self.calculate_shannon_entropy(dict(age_counts))
        metrics.simpson_index["age"] = self.calculate_simpson_index(dict(age_counts))
        
        occupation_counts: Counter = Counter(a.profile.occupation for a in agents)
        metrics.occupation_distribution = dict(occupation_counts)
        metrics.shannon_entropy["occupation"] = self.calculate_shannon_entropy(dict(occupation_counts))
        metrics.simpson_index["occupation"] = self.calculate_simpson_index(dict(occupation_counts))
        
        education_counts: Counter = Counter(a.profile.education_level for a in agents)
        metrics.education_distribution = dict(education_counts)
        metrics.shannon_entropy["education"] = self.calculate_shannon_entropy(dict(education_counts))
        metrics.simpson_index["education"] = self.calculate_simpson_index(dict(education_counts))
        
        metrics.interest_diversity = self.calculate_interest_diversity(agents)
        metrics.belief_diversity = self.calculate_belief_diversity(agents)
        
        political_spread = self.calculate_political_spread(agents)
        metrics.political_compass_spread = political_spread
        
        diversity_components = [
            metrics.shannon_entropy.get("archetype", 0.5),
            metrics.shannon_entropy.get("age", 0.5),
            metrics.shannon_entropy.get("occupation", 0.5),
            metrics.shannon_entropy.get("education", 0.5),
            metrics.interest_diversity,
            metrics.belief_diversity,
            sum(metrics.personality_diversity.values()) / max(1, len(metrics.personality_diversity)),
            (political_spread["economic_spread"] + political_spread["social_spread"]) / 2
        ]
        
        metrics.overall_diversity_score = sum(diversity_components) / len(diversity_components)
        
        return metrics
    
    def check_diversity_issues(
        self,
        metrics: PopulationDiversityMetrics
    ) -> Dict[str, Any]:
        """
        检查多样性问题
        """
        issues = []
        warnings = []
        
        if metrics.overall_diversity_score < 0.3:
            issues.append(f"整体多样性过低: {metrics.overall_diversity_score:.2f}")
        elif metrics.overall_diversity_score < 0.5:
            warnings.append(f"整体多样性偏低: {metrics.overall_diversity_score:.2f}")
        
        for category, entropy in metrics.shannon_entropy.items():
            if entropy < 0.2:
                issues.append(f"{category}多样性极低: 熵={entropy:.2f}")
            elif entropy < 0.4:
                warnings.append(f"{category}多样性较低: 熵={entropy:.2f}")
        
        for archetype, count in metrics.archetype_distribution.items():
            if metrics.total_agents > 0:
                ratio = count / metrics.total_agents
                if ratio < self.min_archetype_representation and archetype != "其他":
                    warnings.append(f"原型 {archetype} 代表性不足: {ratio:.2%}")
        
        return {
            "issues": issues,
            "warnings": warnings,
            "is_acceptable": len(issues) == 0
        }
    
    def suggest_improvements(
        self,
        metrics: PopulationDiversityMetrics
    ) -> List[str]:
        """
        提出改进建议
        """
        suggestions = []
        
        if metrics.overall_diversity_score < 0.5:
            suggestions.append(
                "建议增加整体多样性：可以使用 enforce_diversity=True 参数，"
                "或者手动选择不同的原型进行生成"
            )
        
        if metrics.shannon_entropy.get("archetype", 1.0) < 0.4:
            suggestions.append(
                "原型分布不够均匀：考虑增加使用较少原型的生成数量，"
                "或者使用 get_archetype_stats() 查看可用原型"
            )
        
        if metrics.shannon_entropy.get("occupation", 1.0) < 0.4:
            suggestions.append(
                "职业分布不够多样：可以在 generate_agent() 中手动指定 "
                "不同的 occupation 属性"
            )
        
        if metrics.interest_diversity < 0.4:
            suggestions.append(
                "兴趣多样性较低：考虑修改 AtmosphereTemplate 的 default_interests，"
                "或者在生成时手动设置不同的兴趣"
            )
        
        political_spread = metrics.political_compass_spread
        if political_spread.get("economic_spread", 1.0) < 0.3:
            suggestions.append(
                "经济观点分布较窄：可能需要显式生成更多不同经济倾向的智能体"
            )
        
        if political_spread.get("social_spread", 1.0) < 0.3:
            suggestions.append(
                "社会观点分布较窄：可能需要显式生成更多不同社会倾向的智能体"
            )
        
        return suggestions
