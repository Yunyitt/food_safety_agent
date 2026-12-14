from typing import List, Dict
from dataclasses import dataclass, field


@dataclass
class MealTemplate:
    name: str
    meal_type: str
    target_calories: int
    staple_options: List[str] = field(default_factory=list)
    protein_options: List[str] = field(default_factory=list)
    vegetable_options: List[str] = field(default_factory=list)
    drink_options: List[str] = field(default_factory=list)
    tags: List[str] = field(default_factory=list)


BREAKFAST_TEMPLATES: List[MealTemplate] = [
    MealTemplate(
        name="经典能量型",
        meal_type="早餐",
        target_calories=500,
        staple_options=["全麦面包", "馒头", "花卷"],
        protein_options=["鸡蛋", "豆浆（无糖）", "酱牛肉"],
        drink_options=["豆浆（无糖）", "瓶装水"],
        tags=["能量充足", "粗粮推荐"],
    ),
    MealTemplate(
        name="清淡养造型",
        meal_type="早餐",
        target_calories=380,
        staple_options=["杂粮饭", "小米粥", "八宝粥"],
        protein_options=["鸡蛋"],
        drink_options=["小米粥", "瓶装水"],
        tags=["低脂低糖", "易消化"],
    ),
    MealTemplate(
        name="快速便捷型",
        meal_type="早餐",
        target_calories=450,
        staple_options=["包子（鲜肉）", "三明治", "煎饼果子"],
        drink_options=["豆浆（无糖）", "瓶装水"],
        tags=["省时", "赶课专用"],
    ),
]

LUNCH_TEMPLATES: List[MealTemplate] = [
    MealTemplate(
        name="均衡营养型",
        meal_type="午餐",
        target_calories=700,
        staple_options=["白米饭", "杂粮饭"],
        protein_options=["青椒肉丝", "番茄炒蛋", "清蒸鱼", "白切鸡"],
        vegetable_options=["清炒时蔬", "蒜蓉西兰花", "香菇青菜", "白灼生菜"],
        drink_options=["紫菜蛋花汤", "冬瓜排骨汤"],
        tags=["营养均衡", "推荐搭配"],
    ),
    MealTemplate(
        name="高性价比型",
        meal_type="午餐",
        target_calories=650,
        staple_options=["白米饭"],
        protein_options=["番茄炒蛋", "麻婆豆腐"],
        vegetable_options=["凉拌黄瓜", "酸辣土豆丝"],
        drink_options=["西红柿蛋汤"],
        tags=["省钱", "学生党必备"],
    ),
    MealTemplate(
        name="高蛋白健身型",
        meal_type="午餐",
        target_calories=800,
        staple_options=["杂粮饭"],
        protein_options=["清蒸鱼", "白切鸡", "酱牛肉", "烤鸡腿"],
        vegetable_options=["清炒时蔬", "蒜蓉西兰花"],
        drink_options=["冬瓜排骨汤"],
        tags=["高蛋白", "健身推荐"],
    ),
]

DINNER_TEMPLATES: List[MealTemplate] = [
    MealTemplate(
        name="清淡少油型",
        meal_type="晚餐",
        target_calories=450,
        staple_options=["白米饭", "小米粥"],
        protein_options=["番茄炒蛋", "清蒸鱼"],
        vegetable_options=["清炒时蔬", "白灼生菜", "香菇青菜"],
        drink_options=["小米粥", "冬瓜排骨汤"],
        tags=["低脂", "适合减脂"],
    ),
    MealTemplate(
        name="健康杂粮型",
        meal_type="晚餐",
        target_calories=500,
        staple_options=["杂粮饭", "八宝粥"],
        protein_options=["酱牛肉", "白切鸡"],
        vegetable_options=["凉拌黄瓜", "蒜蓉西兰花"],
        drink_options=["八宝粥"],
        tags=["粗粮", "易消化"],
    ),
    MealTemplate(
        name="晚餐加餐型",
        meal_type="晚餐",
        target_calories=550,
        staple_options=["白米饭", "花卷"],
        protein_options=["青椒肉丝", "番茄炒蛋"],
        vegetable_options=["酸辣土豆丝", "地三鲜"],
        drink_options=["紫菜蛋花汤"],
        tags=["适量加餐", "学习晚推荐"],
    ),
]


def get_all_templates() -> List[MealTemplate]:
    return BREAKFAST_TEMPLATES + LUNCH_TEMPLATES + DINNER_TEMPLATES


def get_templates_by_meal(meal_type: str) -> List[MealTemplate]:
    mapping = {
        "早餐": BREAKFAST_TEMPLATES,
        "午餐": LUNCH_TEMPLATES,
        "晚餐": DINNER_TEMPLATES,
    }
    return mapping.get(meal_type, [])


def get_template_names() -> Dict[str, List[str]]:
    return {
        "早餐": [t.name for t in BREAKFAST_TEMPLATES],
        "午餐": [t.name for t in LUNCH_TEMPLATES],
        "晚餐": [t.name for t in DINNER_TEMPLATES],
    }
