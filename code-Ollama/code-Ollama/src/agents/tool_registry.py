from typing import Callable, Dict, List, Optional, Any
from dataclasses import dataclass, field
import inspect


@dataclass
class ToolParameter:
    name: str
    type: str = "string"
    description: str = ""
    required: bool = True
    default: Optional[Any] = None
    enum: Optional[List[str]] = None


@dataclass
class AgentTool:
    name: str
    func: Callable
    description: str = ""
    parameters: List[ToolParameter] = field(default_factory=list)
    return_type: str = "string"
    enabled: bool = True

    def to_openai_format(self) -> Dict:
        properties = {}
        required = []
        for p in self.parameters:
            prop = {"type": p.type, "description": p.description}
            if p.default is not None:
                prop["default"] = p.default
            if p.enum:
                prop["enum"] = p.enum
            properties[p.name] = prop
            if p.required:
                required.append(p.name)
        return {
            "type": "function",
            "function": {
                "name": self.name,
                "description": self.description,
                "parameters": {
                    "type": "object",
                    "properties": properties,
                    "required": required,
                },
            },
        }

    def execute(self, **kwargs) -> Any:
        sig = inspect.signature(self.func)
        bound = sig.bind_partial(**kwargs)
        for p_name, param in sig.parameters.items():
            if p_name not in bound.arguments and param.default is not inspect.Parameter.empty:
                bound.arguments[p_name] = param.default
        return self.func(**bound.arguments)


class ToolRegistry:
    """工具注册表 - 管理 Agent 可用的所有函数工具"""

    def __init__(self):
        self._tools: Dict[str, AgentTool] = {}

    def register(self, name: str, func: Callable,
                 description: str = "",
                 parameters: Optional[List[ToolParameter]] = None,
                 return_type: str = "string") -> AgentTool:
        tool = AgentTool(
            name=name, func=func, description=description,
            parameters=parameters or [], return_type=return_type,
        )
        self._tools[name] = tool
        return tool

    def get(self, name: str) -> Optional[AgentTool]:
        return self._tools.get(name)

    def execute(self, name: str, **kwargs) -> Any:
        tool = self.get(name)
        if tool is None:
            raise KeyError(f"工具 '{name}' 未注册")
        return tool.execute(**kwargs)

    def list_tools(self, enabled_only: bool = True) -> List[AgentTool]:
        tools = list(self._tools.values())
        if enabled_only:
            tools = [t for t in tools if t.enabled]
        return tools

    def to_openai_tools(self) -> List[Dict]:
        return [t.to_openai_format() for t in self.list_tools()]

    def enable(self, name: str):
        if name in self._tools:
            self._tools[name].enabled = True

    def disable(self, name: str):
        if name in self._tools:
            self._tools[name].enabled = False

    def remove(self, name: str):
        if name in self._tools:
            del self._tools[name]

    def __len__(self) -> int:
        return len(self._tools)

    def __contains__(self, name: str) -> bool:
        return name in self._tools


def build_default_registry(
    nutrition_service=None,
    allergy_checker=None,
    meal_planner=None,
    budget_service=None,
    recommender=None,
    health_calculator=None,
) -> ToolRegistry:
    registry = ToolRegistry()

    if nutrition_service:
        registry.register(
            name="query_food_calories",
            func=nutrition_service.query_food_calories,
            description="查询指定食物的热量和营养信息",
            parameters=[
                ToolParameter("food_name", "string", "食物名称", True),
            ],
            return_type="string",
        )
        registry.register(
            name="search_foods",
            func=nutrition_service.search_foods,
            description="按关键词模糊搜索食物",
            parameters=[
                ToolParameter("keyword", "string", "搜索关键词", True),
                ToolParameter("top_k", "integer", "返回结果数量", False, 5),
            ],
            return_type="string",
        )

    if allergy_checker:
        registry.register(
            name="check_allergy",
            func=allergy_checker.check_food_safety,
            description="检查指定食物是否对用户过敏原安全",
            parameters=[
                ToolParameter("food_name", "string", "食物名称", True),
                ToolParameter("user_allergens", "array", "用户的过敏原列表", True),
            ],
            return_type="string",
        )

    if meal_planner:
        registry.register(
            name="generate_meal_plan",
            func=meal_planner.generate_daily_plan,
            description="生成一日三餐饮食计划",
            parameters=[
                ToolParameter("target_calories", "integer", "目标热量", True),
                ToolParameter("exclude_allergens", "array", "排除过敏原", False),
                ToolParameter("goal", "string", "饮食目标", False, "维持",
                               enum=["减脂", "维持", "增肌"]),
            ],
            return_type="string",
        )

    if budget_service:
        registry.register(
            name="estimate_meal_cost",
            func=budget_service.estimate_cost,
            description="估算餐饮费用",
            parameters=[
                ToolParameter("meal_items", "array", "食物清单", True),
                ToolParameter("budget_limit", "number", "预算上限", False),
            ],
            return_type="string",
        )

    if recommender:
        registry.register(
            name="recommend_healthy_foods",
            func=recommender.recommend_healthy_top,
            description="推荐健康食物 Top 榜单",
            parameters=[
                ToolParameter("top_k", "integer", "推荐数量", False, 10),
            ],
            return_type="string",
        )

    if health_calculator:
        registry.register(
            name="calculate_bmi",
            func=health_calculator.calculate_bmi,
            description="计算 BMI 指数",
            parameters=[
                ToolParameter("height_cm", "number", "身高（cm）", True),
                ToolParameter("weight_kg", "number", "体重（kg）", True),
            ],
            return_type="number",
        )
        registry.register(
            name="daily_calorie_target",
            func=health_calculator.daily_calorie_target,
            description="计算每日热量摄入目标",
            parameters=[
                ToolParameter("height_cm", "number", "身高（cm）", True),
                ToolParameter("weight_kg", "number", "体重（kg）", True),
                ToolParameter("age", "integer", "年龄", True),
                ToolParameter("gender", "string", "性别", True, enum=["男", "女"]),
                ToolParameter("activity_level", "string", "活动水平", False, "中等"),
                ToolParameter("goal", "string", "目标", False, "维持",
                               enum=["减脂", "维持", "增肌"]),
            ],
            return_type="object",
        )

    return registry