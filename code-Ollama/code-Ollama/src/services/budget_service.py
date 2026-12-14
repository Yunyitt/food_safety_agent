import re
from typing import List, Dict, Optional, Tuple
from dataclasses import dataclass, field
from ..data.nutrition_db import NutritionDatabase, FoodItem
from ..utils.validators import InputValidator
from ..utils.exceptions import BudgetError, InvalidInputError


@dataclass
class BudgetAllocation:
    period: str
    total_budget: float
    daily_budget: float
    per_meal_budget: float
    meals_per_day: int = 3


@dataclass
class BudgetMealCombo:
    meal_type: str
    items: List[Dict]
    total_calories: int
    total_cost: float
    within_budget: bool = True


@dataclass
class BudgetPlan:
    budget_info: BudgetAllocation
    daily_combos: List[BudgetMealCombo]
    daily_total_cost: float
    weekly_total_cost: float
    remaining_budget: float
    tips: List[str] = field(default_factory=list)


class BudgetService:
    """生活费预算管控服务 - 按日/周/月预算搭配高性价比食堂餐"""

    MEAL_MULTIPLIERS = {"日": 1, "周": 7, "月": 30}
    DAILY_MEALS = 3

    def __init__(self, db: Optional[NutritionDatabase] = None):
        self.db = db or NutritionDatabase()
        self.validator = InputValidator()
        self._plan_count = 0
        self._total_amount_saved = 0.0

    def create_budget_plan(
        self,
        budget: float,
        period: str = "周",
        exclude_allergens: Optional[List[str]] = None,
        min_calories_per_meal: int = 350,
        max_calories_per_meal: int = 700,
    ) -> BudgetPlan:
        self._plan_count += 1
        period = period.strip()
        if period not in self.MEAL_MULTIPLIERS:
            raise BudgetError(f"不支持的预算周期 '{period}'，可选: 日/周/月")
        budget = self.validator.validate_budget(budget, period)
        daily_budget = budget / self.MEAL_MULTIPLIERS[period]
        per_meal_budget = daily_budget / self.DAILY_MEALS
        allocation = BudgetAllocation(
            period=period,
            total_budget=round(budget, 2),
            daily_budget=round(daily_budget, 2),
            per_meal_budget=round(per_meal_budget, 2),
        )
        daily_combos = self._generate_daily_combos(
            per_meal_budget=per_meal_budget,
            exclude_allergens=exclude_allergens,
            min_cal=min_calories_per_meal,
            max_cal=max_calories_per_meal,
        )
        daily_total = round(sum(c.total_cost for c in daily_combos), 2)
        weekly_total = round(daily_total * 7, 2)
        remaining = round(daily_budget - daily_total, 2)
        tips = self._generate_tips(allocation, daily_combos, remaining)
        if remaining > 0:
            self._total_amount_saved += remaining
        return BudgetPlan(
            budget_info=allocation,
            daily_combos=daily_combos,
            daily_total_cost=daily_total,
            weekly_total_cost=weekly_total,
            remaining_budget=remaining,
            tips=tips,
        )

    def _generate_daily_combos(
        self,
        per_meal_budget: float,
        exclude_allergens: List[str],
        min_cal: int,
        max_cal: int,
    ) -> List[BudgetMealCombo]:
        combos = []
        breakfast = self._build_meal_combo(
            meal_type="早餐",
            budget=per_meal_budget,
            calorie_range=(min_cal, max_cal),
            exclude_allergens=exclude_allergens,
        )
        combos.append(breakfast)
        lunch = self._build_meal_combo(
            meal_type="午餐",
            budget=per_meal_budget,
            calorie_range=(min_cal, max_cal),
            exclude_allergens=exclude_allergens,
        )
        combos.append(lunch)
        dinner = self._build_meal_combo(
            meal_type="晚餐",
            budget=per_meal_budget,
            calorie_range=(min_cal, max_cal),
            exclude_allergens=exclude_allergens,
        )
        combos.append(dinner)
        return combos

    def _build_meal_combo(
        self,
        meal_type: str,
        budget: float,
        calorie_range: Tuple[int, int],
        exclude_allergens: List[str],
    ) -> BudgetMealCombo:
        categories = self._get_meal_categories(meal_type)
        selected_items = []
        total_cost = 0.0
        total_cal = 0
        for cat in categories:
            affordable = self._get_affordable_items(cat, budget - total_cost, exclude_allergens)
            if not affordable:
                continue
            affordable.sort(key=lambda x: self._item_value_score(x), reverse=True)
            best = affordable[0]
            price = self._avg_price(best)
            if total_cost + price <= budget * 1.2:
                selected_items.append({
                    "name": best.name,
                    "category": best.category,
                    "calories": best.calories,
                    "protein": best.protein,
                    "fat": best.fat,
                    "carbs": best.carbs,
                    "price_range": best.price_range,
                    "avg_price": price,
                })
                total_cost += price
                total_cal += best.calories
        within = total_cost <= budget * 1.05
        return BudgetMealCombo(
            meal_type=meal_type,
            items=selected_items,
            total_calories=total_cal,
            total_cost=round(total_cost, 2),
            within_budget=within,
        )

    def _get_meal_categories(self, meal_type: str) -> List[str]:
        if meal_type == "早餐":
            return ["主食", "汤品", "饮品"]
        elif meal_type == "午餐":
            return ["主食", "素菜", "荤菜", "汤品"]
        else:
            return ["主食", "素菜", "汤品", "荤菜"]

    def _get_affordable_items(
        self,
        category: str,
        max_price: float,
        exclude_allergens: List[str],
    ) -> List[FoodItem]:
        items = self.db.filter_safe_items(category=category, exclude_allergens=exclude_allergens)
        affordable = []
        for item in items:
            avg_p = self._avg_price(item)
            if avg_p <= max_price:
                affordable.append(item)
        return affordable

    def _avg_price(self, item: FoodItem) -> float:
        try:
            parts = item.price_range.split("-")
            return (float(parts[0]) + float(parts[1])) / 2
        except (ValueError, IndexError):
            return 3.0

    def _item_value_score(self, item: FoodItem) -> float:
        price = self._avg_price(item)
        calorie_per_yuan = item.calories / max(price, 0.5)
        protein_per_yuan = item.protein / max(price, 0.5)
        health_bonus = item.health_score() / 100.0
        return calorie_per_yuan * 0.4 + protein_per_yuan * 0.3 + health_bonus * 5

    def _generate_tips(
        self,
        allocation: BudgetAllocation,
        combos: List[BudgetMealCombo],
        remaining: float,
    ) -> List[str]:
        tips = []
        tips.append(
            f"💰 预算拆解：{allocation.period}预算 {allocation.total_budget} 元 → "
            f"每天 {allocation.daily_budget} 元 → 每餐约 {allocation.per_meal_budget} 元"
        )
        over_budget = [c for c in combos if not c.within_budget]
        if over_budget:
            for c in over_budget:
                tips.append(f"⚠ {c.meal_type} 略微超预算（{c.total_cost} 元），建议更换更便宜的菜品。")
        if remaining > 0:
            tips.append(f"💡 每日可结余 {remaining} 元，可作为每周加餐基金（每周约 {round(remaining * 7, 1)} 元）。")
        else:
            tips.append("⚠ 当前搭配已达预算上限，注意不要超支。")
        tips.append("🎯 省钱小技巧：关注食堂优惠窗口（如「一荤一素」特价）、自带水杯代替购买饮品。")
        return tips

    def compare_plans(self, plan_a: BudgetPlan, plan_b: BudgetPlan) -> Dict:
        return {
            "plan_a_daily_cost": plan_a.daily_total_cost,
            "plan_b_daily_cost": plan_b.daily_total_cost,
            "savings_per_day": round(plan_b.daily_total_cost - plan_a.daily_total_cost, 2),
            "savings_per_week": round((plan_b.daily_total_cost - plan_a.daily_total_cost) * 7, 2),
            "recommendation": "方案 A 更经济" if plan_a.daily_total_cost < plan_b.daily_total_cost else "方案 B 更经济",
        }

    def get_statistics(self) -> Dict:
        return {
            "total_plans_generated": self._plan_count,
            "total_amount_saved": round(self._total_amount_saved, 2),
            "database_size": self.db.get_item_count(),
        }
