"""
智能体生成器模块
通过氛围编程思想生成具备独立性格的智能体群体
"""

import uuid
import random
from dataclasses import dataclass, field
from typing import Dict, List, Optional, Any, Tuple
from datetime import datetime
from enum import Enum

from ..agent import (
    Agent, AgentProfile, Personality, EmotionalState,
    PersonalityTrait, MemorySystem, ValueSystem, InterestProfile,
    Preference, PreferenceType
)
from ..utils import get_logger


class ArchetypeCategory(Enum):
    """性格原型类别"""
    THINKER = "思考者"
    FEELER = "感受者"
    DOER = "行动者"
    OBSERVER = "观察者"
    LEADER = "领导者"
    FOLLOWER = "追随者"
    CREATOR = "创造者"
    CRITIC = "批评者"
    OPTIMIST = "乐观主义者"
    PESSIMIST = "悲观主义者"


@dataclass
class PersonalityArchetype:
    """
    性格原型
    定义典型的性格模板，用于生成多样化的智能体
    """
    name: str
    category: ArchetypeCategory
    description: str
    
    trait_overrides: Dict[PersonalityTrait, float] = field(default_factory=dict)
    communication_style: str = "中性"
    decision_style: str = "平衡型"
    risk_tolerance: float = 0.5
    social_influence_susceptibility: float = 0.5
    
    typical_interests: List[str] = field(default_factory=list)
    typical_beliefs: List[str] = field(default_factory=list)
    
    generation_weight: float = 1.0


@dataclass
class AtmosphereTemplate:
    """
    氛围模板
    定义生成智能体群体的整体氛围/环境
    """
    name: str
    description: str
    
    archetype_distribution: Dict[ArchetypeCategory, float] = field(default_factory=dict)
    
    age_distribution: Dict[str, float] = field(default_factory=lambda: {
        "18-25岁": 0.25,
        "26-35岁": 0.35,
        "36-45岁": 0.2,
        "46-55岁": 0.15,
        "55岁以上": 0.05
    })
    
    occupation_distribution: Dict[str, float] = field(default_factory=lambda: {
        "学生": 0.15,
        "工程师": 0.12,
        "教师": 0.08,
        "医生": 0.05,
        "企业家": 0.08,
        "艺术家": 0.06,
        "公务员": 0.1,
        "媒体从业者": 0.07,
        "金融从业者": 0.08,
        "自由职业者": 0.12,
        "退休人员": 0.05,
        "家庭主妇/主夫": 0.04
    })
    
    education_distribution: Dict[str, float] = field(default_factory=lambda: {
        "高中及以下": 0.15,
        "大专": 0.2,
        "本科": 0.4,
        "硕士": 0.2,
        "博士": 0.05
    })
    
    default_interests: List[str] = field(default_factory=list)
    contextual_beliefs: List[str] = field(default_factory=list)
    
    social_network_density: float = 0.1
    avg_degree: int = 10


DEFAULT_ARCHETYPES: List[PersonalityArchetype] = [
    PersonalityArchetype(
        name="理性分析者",
        category=ArchetypeCategory.THINKER,
        description="喜欢深度思考，注重逻辑和证据",
        trait_overrides={
            PersonalityTrait.OPENNESS: 0.7,
            PersonalityTrait.CONSCIENTIOUSNESS: 0.8,
            PersonalityTrait.EXTRAVERSION: 0.3,
            PersonalityTrait.AGREEABLENESS: 0.5,
            PersonalityTrait.NEUROTICISM: 0.3
        },
        communication_style="理性客观",
        decision_style="分析型",
        risk_tolerance=0.4,
        social_influence_susceptibility=0.3,
        typical_interests=["科技", "政治", "经济", "哲学", "数据分析"],
        typical_beliefs=["数据不会说谎", "凡事都要有证据", "理性优于感性"],
        generation_weight=1.2
    ),
    PersonalityArchetype(
        name="热情表达者",
        category=ArchetypeCategory.FEELER,
        description="重视情感和人际关系，善于表达",
        trait_overrides={
            PersonalityTrait.OPENNESS: 0.6,
            PersonalityTrait.CONSCIENTIOUSNESS: 0.5,
            PersonalityTrait.EXTRAVERSION: 0.8,
            PersonalityTrait.AGREEABLENESS: 0.8,
            PersonalityTrait.NEUROTICISM: 0.5
        },
        communication_style="热情感性",
        decision_style="直觉型",
        risk_tolerance=0.5,
        social_influence_susceptibility=0.7,
        typical_interests=["人际关系", "艺术", "文学", "心理学", "社交活动"],
        typical_beliefs=["人与人之间的连接最重要", "跟随内心", "情感是真实的"],
        generation_weight=1.2
    ),
    PersonalityArchetype(
        name="激进行动派",
        category=ArchetypeCategory.DOER,
        description="行动力强，喜欢推动变革",
        trait_overrides={
            PersonalityTrait.OPENNESS: 0.8,
            PersonalityTrait.CONSCIENTIOUSNESS: 0.6,
            PersonalityTrait.EXTRAVERSION: 0.7,
            PersonalityTrait.AGREEABLENESS: 0.4,
            PersonalityTrait.NEUROTICISM: 0.4
        },
        communication_style="直接有力",
        decision_style="果断型",
        risk_tolerance=0.8,
        social_influence_susceptibility=0.4,
        typical_interests=["社会运动", "创业", "政治活动", "冒险", "变革"],
        typical_beliefs=["行动胜于言语", "不做就永远不会知道", "改变是好事"],
        generation_weight=1.0
    ),
    PersonalityArchetype(
        name="冷静观察者",
        category=ArchetypeCategory.OBSERVER,
        description="喜欢观察和分析，不轻易表态",
        trait_overrides={
            PersonalityTrait.OPENNESS: 0.6,
            PersonalityTrait.CONSCIENTIOUSNESS: 0.7,
            PersonalityTrait.EXTRAVERSION: 0.2,
            PersonalityTrait.AGREEABLENESS: 0.6,
            PersonalityTrait.NEUROTICISM: 0.3
        },
        communication_style="谨慎内敛",
        decision_style="谨慎型",
        risk_tolerance=0.3,
        social_influence_susceptibility=0.5,
        typical_interests=["观察", "分析", "阅读", "研究", "思考"],
        typical_beliefs=["旁观者清", "三思而后行", "沉默是金"],
        generation_weight=1.0
    ),
    PersonalityArchetype(
        name="天生领袖",
        category=ArchetypeCategory.LEADER,
        description="有号召力，善于影响他人",
        trait_overrides={
            PersonalityTrait.OPENNESS: 0.7,
            PersonalityTrait.CONSCIENTIOUSNESS: 0.8,
            PersonalityTrait.EXTRAVERSION: 0.9,
            PersonalityTrait.AGREEABLENESS: 0.6,
            PersonalityTrait.NEUROTICISM: 0.3
        },
        communication_style="权威自信",
        decision_style="领导型",
        risk_tolerance=0.7,
        social_influence_susceptibility=0.2,
        typical_interests=["领导", "管理", "政治", "商业", "组织"],
        typical_beliefs=["众人拾柴火焰高", "以身作则", "责任担当"],
        generation_weight=0.8
    ),
    PersonalityArchetype(
        name="跟随者",
        category=ArchetypeCategory.FOLLOWER,
        description="喜欢跟随群体，寻求认同",
        trait_overrides={
            PersonalityTrait.OPENNESS: 0.5,
            PersonalityTrait.CONSCIENTIOUSNESS: 0.6,
            PersonalityTrait.EXTRAVERSION: 0.5,
            PersonalityTrait.AGREEABLENESS: 0.8,
            PersonalityTrait.NEUROTICISM: 0.5
        },
        communication_style="谦逊随和",
        decision_style="从众型",
        risk_tolerance=0.3,
        social_influence_susceptibility=0.9,
        typical_interests=["流行文化", "社交", "娱乐", "趋势"],
        typical_beliefs=["人多安全", "大家都这么说", "融入群体很重要"],
        generation_weight=1.0
    ),
    PersonalityArchetype(
        name="创意灵魂",
        category=ArchetypeCategory.CREATOR,
        description="富有想象力，喜欢创新表达",
        trait_overrides={
            PersonalityTrait.OPENNESS: 0.9,
            PersonalityTrait.CONSCIENTIOUSNESS: 0.4,
            PersonalityTrait.EXTRAVERSION: 0.6,
            PersonalityTrait.AGREEABLENESS: 0.6,
            PersonalityTrait.NEUROTICISM: 0.6
        },
        communication_style="创意独特",
        decision_style="创意型",
        risk_tolerance=0.7,
        social_influence_susceptibility=0.4,
        typical_interests=["艺术", "设计", "文学", "音乐", "创新"],
        typical_beliefs["想象力比知识更重要", "与众不同是好事", "规则是用来打破的"],
        generation_weight=0.9
    ),
    PersonalityArchetype(
        name="批判思考者",
        category=ArchetypeCategory.CRITIC,
        description="善于质疑，喜欢发现问题",
        trait_overrides={
            PersonalityTrait.OPENNESS: 0.7,
            PersonalityTrait.CONSCIENTIOUSNESS: 0.8,
            PersonalityTrait.EXTRAVERSION: 0.4,
            PersonalityTrait.AGREEABLENESS: 0.3,
            PersonalityTrait.NEUROTICISM: 0.5
        },
        communication_style="尖锐直接",
        decision_style="批判型",
        risk_tolerance=0.5,
        social_influence_susceptibility=0.3,
        typical_interests=["批评", "分析", "辩论", "调查", "质疑"],
        typical_beliefs=["怀疑精神很重要", "凡事都有另一面", "问题比答案更多"],
        generation_weight=0.9
    ),
    PersonalityArchetype(
        name="阳光乐观者",
        category=ArchetypeCategory.OPTIMIST,
        description="总是看到积极面，传播正能量",
        trait_overrides={
            PersonalityTrait.OPENNESS: 0.6,
            PersonalityTrait.CONSCIENTIOUSNESS: 0.5,
            PersonalityTrait.EXTRAVERSION: 0.7,
            PersonalityTrait.AGREEABLENESS: 0.8,
            PersonalityTrait.NEUROTICISM: 0.2
        },
        communication_style="积极向上",
        decision_style="乐观型",
        risk_tolerance=0.6,
        social_influence_susceptibility=0.6,
        typical_interests=["积极心理学", "励志", "社交", "娱乐", "生活方式"],
        typical_beliefs=["一切都会好起来", "看到杯子半满", "每天都是新的开始"],
        generation_weight=1.0
    ),
    PersonalityArchetype(
        name="现实悲观者",
        category=ArchetypeCategory.PESSIMIST,
        description="谨慎悲观，善于预见风险",
        trait_overrides={
            PersonalityTrait.OPENNESS: 0.5,
            PersonalityTrait.CONSCIENTIOUSNESS: 0.7,
            PersonalityTrait.EXTRAVERSION: 0.3,
            PersonalityTrait.AGREEABLENESS: 0.5,
            PersonalityTrait.NEUROTICISM: 0.7
        },
        communication_style="谨慎现实",
        decision_style="悲观型",
        risk_tolerance=0.2,
        social_influence_susceptibility=0.5,
        typical_interests=["风险评估", "预防", "历史", "分析", "警告"],
        typical_beliefs=["做好最坏打算", "生于忧患死于安乐", "谨慎是明智的"],
        generation_weight=0.9
    )
]

DEFAULT_NAMES = [
    "张明", "李华", "王芳", "刘洋", "陈静", "杨帆", "赵敏", "周杰",
    "吴涛", "郑雪", "孙磊", "朱丽", "马超", "胡蝶", "郭靖", "林涛",
    "何欣", "高远", "罗晨", "梁薇", "宋宇", "唐悦", "许阳", "韩冰",
    "冯程", "邓琳", "曹阳", "彭媛", "曾睿", "肖瑶", "田甜", "董浩",
    "袁野", "潘婷", "于洋", "蒋磊", "蔡琳", "魏明", "苏晴", "程曦",
    "卢晨", "丁宁", "陆洋", "范冰", "石婷", "姚远", "龙洋", "孔维",
    "白洁", "崔莹", "康辉", "毛宁", "邱晨", "秦岚", "江涛", "史珍",
    "顾佳", "侯亮", "邵峰", "孟瑶", "万茜", "段奕", "雷佳", "钱枫",
    "汤唯", "尹正", "易峰", "常远", "武磊", "乔欣", "贺军", "赖雅",
    "龚俊", "文淇", "寇振", "景甜", "臧天", "闵浩", "欧阳", "端木",
    "轩辕", "令狐", "钟离", "宇文", "长孙", "慕容", "司徒", "司空"
]

DEFAULT_BIOS = [
    "热爱生活，喜欢分享日常",
    "关注社会热点，有自己的见解",
    "技术爱好者，探索数字世界",
    "文艺青年，读书观影写感悟",
    "职场打拼，记录成长历程",
    "旅行达人，用脚步丈量世界",
    "美食探索者，寻找人间美味",
    "健身爱好者，自律给我自由",
    "铲屎官，家里有只小可爱",
    "摄影发烧友，捕捉美好瞬间",
    "音乐发烧友，耳机里的世界",
    "游戏玩家，在虚拟世界冒险",
    "投资学习者，慢慢变富",
    "育儿分享，和孩子一起成长",
    "环保倡导者，为地球做小事"
]


class AgentGenerator:
    """
    智能体生成器
    基于氛围编程思想，生成多样化的智能体群体
    """
    
    def __init__(
        self,
        archetypes: Optional[List[PersonalityArchetype]] = None,
        template: Optional[AtmosphereTemplate] = None
    ):
        self.archetypes = archetypes or DEFAULT_ARCHETYPES
        self.template = template or self._create_default_template()
        self._logger = get_logger()
        
        self._name_pool = DEFAULT_NAMES.copy()
        random.shuffle(self._name_pool)
        self._name_index = 0
    
    def _create_default_template(self) -> AtmosphereTemplate:
        """创建默认氛围模板"""
        archetype_distribution = {}
        for archetype in self.archetypes:
            if archetype.category not in archetype_distribution:
                archetype_distribution[archetype.category] = 0.0
            archetype_distribution[archetype.category] += archetype.generation_weight
        
        return AtmosphereTemplate(
            name="默认社交媒体氛围",
            description="模拟普通社交媒体平台的用户群体",
            archetype_distribution=archetype_distribution,
            default_interests=["科技", "娱乐", "政治", "经济", "生活", "健康", "教育"]
        )
    
    def _get_random_name(self) -> str:
        """获取随机名字"""
        if self._name_index >= len(self._name_pool):
            random.shuffle(self._name_pool)
            self._name_index = 0
        
        name = self._name_pool[self._name_index]
        self._name_index += 1
        return name
    
    def _sample_from_distribution(self, distribution: Dict[str, float]) -> str:
        """从分布中采样"""
        items = list(distribution.items())
        weights = [w for _, w in items]
        total = sum(weights)
        if total == 0:
            return random.choice([k for k, _ in items])
        
        r = random.random() * total
        cumulative = 0.0
        for item, weight in items:
            cumulative += weight
            if cumulative >= r:
                return item
        
        return items[-1][0]
    
    def _select_archetype(self) -> PersonalityArchetype:
        """选择性格原型"""
        total_weight = sum(a.generation_weight for a in self.archetypes)
        if total_weight == 0:
            return random.choice(self.archetypes)
        
        r = random.random() * total_weight
        cumulative = 0.0
        for archetype in self.archetypes:
            cumulative += archetype.generation_weight
            if cumulative >= r:
                return archetype
        
        return self.archetypes[-1]
    
    def generate_agent(
        self,
        archetype: Optional[PersonalityArchetype] = None,
        custom_name: Optional[str] = None,
        custom_attributes: Optional[Dict[str, Any]] = None
    ) -> Agent:
        """
        生成单个智能体
        """
        if archetype is None:
            archetype = self._select_archetype()
        
        name = custom_name or self._get_random_name()
        
        age_range = self._sample_from_distribution(self.template.age_distribution)
        occupation = self._sample_from_distribution(self.template.occupation_distribution)
        education_level = self._sample_from_distribution(self.template.education_distribution)
        
        bio = random.choice(DEFAULT_BIOS)
        
        profile = AgentProfile(
            name=name,
            age_range=age_range,
            occupation=occupation,
            education_level=education_level,
            bio=bio,
            social_followers=random.randint(0, 1000),
            social_following=random.randint(0, 500)
        )
        
        personality = Personality()
        for trait, value in archetype.trait_overrides.items():
            personality.traits[trait] = value
        
        personality.communication_style = archetype.communication_style
        personality.decision_style = archetype.decision_style
        personality.risk_tolerance = archetype.risk_tolerance
        personality.social_influence_susceptibility = archetype.social_influence_susceptibility
        
        all_interests = archetype.typical_interests + self.template.default_interests
        random.shuffle(all_interests)
        
        interest_profile = InterestProfile()
        interest_profile.primary_interests = all_interests[:3]
        interest_profile.secondary_interests = all_interests[3:6]
        
        if occupation == "学生":
            interest_profile.primary_interests.append("学习")
        elif occupation == "工程师":
            interest_profile.primary_interests.append("编程")
        elif occupation in ["媒体从业者", "记者"]:
            interest_profile.primary_interests.append("新闻")
        
        all_beliefs = archetype.typical_beliefs + self.template.contextual_beliefs
        personality.core_beliefs = all_beliefs[:3]
        
        if custom_attributes:
            if "interests" in custom_attributes:
                interest_profile.primary_interests = custom_attributes["interests"][:3]
            if "beliefs" in custom_attributes:
                personality.core_beliefs = custom_attributes["beliefs"][:3]
            if "age_range" in custom_attributes:
                profile.age_range = custom_attributes["age_range"]
            if "occupation" in custom_attributes:
                profile.occupation = custom_attributes["occupation"]
        
        agent = Agent(
            profile=profile,
            personality=personality,
            interest_profile=interest_profile
        )
        
        agent.memory.encode(
            content=f"我是{name}，一个{age_range}的{occupation}。{bio}",
            memory_type=MemoryType.SEMANTIC,
            importance=MemoryImportance.HIGH
        )
        
        for belief in personality.core_beliefs[:2]:
            agent.memory.encode(
                content=f"我相信：{belief}",
                memory_type=MemoryType.SEMANTIC,
                importance=MemoryImportance.HIGH
            )
        
        self._logger.debug(f"生成智能体: {name} ({archetype.name})")
        
        return agent
    
    def generate_agents(
        self,
        count: int,
        enforce_diversity: bool = True
    ) -> List[Agent]:
        """
        批量生成智能体
        """
        agents = []
        used_archetypes = {}
        
        for _ in range(count):
            if enforce_diversity and self.archetypes:
                min_count = min(used_archetypes.values()) if used_archetypes else 0
                eligible_archetypes = [
                    a for a in self.archetypes
                    if used_archetypes.get(a.name, 0) == min_count
                ]
                archetype = random.choice(eligible_archetypes)
            else:
                archetype = self._select_archetype()
            
            used_archetypes[archetype.name] = used_archetypes.get(archetype.name, 0) + 1
            
            agent = self.generate_agent(archetype=archetype)
            agents.append(agent)
        
        self._logger.info(f"批量生成了 {count} 个智能体")
        self._logger.info(f"原型分布: {used_archetypes}")
        
        return agents
    
    def generate_specific_archetype(
        self,
        archetype_name: str,
        count: int = 1
    ) -> List[Agent]:
        """
        生成特定类型的智能体
        """
        archetype = next(
            (a for a in self.archetypes if a.name == archetype_name),
            None
        )
        
        if not archetype:
            raise ValueError(f"未找到原型: {archetype_name}")
        
        agents = []
        for _ in range(count):
            agent = self.generate_agent(archetype=archetype)
            agents.append(agent)
        
        self._logger.info(f"生成了 {count} 个 {archetype_name} 类型智能体")
        return agents
    
    def get_archetype_stats(self) -> Dict[str, Any]:
        """获取原型统计信息"""
        return {
            "total_archetypes": len(self.archetypes),
            "archetypes": [
                {
                    "name": a.name,
                    "category": a.category.value,
                    "description": a.description,
                    "weight": a.generation_weight,
                    "typical_interests": a.typical_interests[:3]
                }
                for a in self.archetypes
            ]
        }


def create_agent_generator(
    atmosphere_type: str = "default"
) -> AgentGenerator:
    """
    基于氛围类型创建智能体生成器
    """
    if atmosphere_type == "political":
        template = AtmosphereTemplate(
            name="政治讨论氛围",
            description="模拟政治话题讨论的用户群体",
            default_interests=["政治", "政策", "选举", "政府", "民主", "自由"],
            contextual_beliefs=["政治很重要", "公民应该参与政治"]
        )
        return AgentGenerator(template=template)
    
    elif atmosphere_type == "tech":
        template = AtmosphereTemplate(
            name="科技讨论氛围",
            description="模拟科技爱好者群体",
            default_interests=["AI", "人工智能", "编程", "技术", "创新", "创业"],
            contextual_beliefs=["技术改变世界", "创新是好事"]
        )
        return AgentGenerator(template=template)
    
    elif atmosphere_type == "financial":
        template = AtmosphereTemplate(
            name="金融投资氛围",
            description="模拟金融投资者群体",
            default_interests=["股票", "投资", "理财", "经济", "市场", "加密货币"],
            contextual_beliefs=["钱很重要", "投资是必要的"]
        )
        return AgentGenerator(template=template)
    
    else:
        return AgentGenerator()
