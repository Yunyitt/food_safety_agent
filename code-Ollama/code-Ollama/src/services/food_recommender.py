from typing import List, Dict, Optional, Tuple
from ..data.nutrition_db import NutritionDatabase, FoodItem


class FoodRecommender:
    """食物推荐引擎 - 基于用户画像、营养需求和偏好进行智能推荐"""

    def __init__(self, db: Optional[NutritionDatabase] = None):
        self.db = db or NutritionDatabase()

    def recommend_by_calorie_range(self, min_kcal: int, max_kcal: int,
                                    category: Optional[str] = None,
                                    top_k: int = 10) -> List[FoodItem]:
        items = self.db.get_by_category(category) if category else self.db._food_items
        scored = []
        for item in items:
            if min_kcal <= item.calories <= max_kcal:
                diff = abs(item.calories - (min_kcal + max_kcal) / 2)
                scored.append((diff, item))
        scored.sort(key=lambda x: x[0])
        return [item for _, item in scored[:top_k]]

    def recommend_high_protein(self, min_protein: float = 15.0,
                                category: Optional[str] = None,
                                top_k: int = 10) -> List[FoodItem]:
        items = self.db.get_by_category(category) if category else self.db._food_items
        filtered = [i for i in items if i.protein >= min_protein]
        filtered.sort(key=lambda x: x.protein, reverse=True)
        return filtered[:top_k]

    def recommend_low_fat(self, max_fat: float = 10.0,
                           category: Optional[str] = None,
                           top_k: int = 10) -> List[FoodItem]:
        items = self.db.get_by_category(category) if category else self.db._food_items
        filtered = [i for i in items if i.fat <= max_fat]
        filtered.sort(key=lambda x: x.fat)
        return filtered[:top_k]

    def recommend_high_fiber(self, min_fiber: float = 3.0,
                              category: Optional[str] = None,
                              top_k: int = 10) -> List[FoodItem]:
        items = self.db.get_by_category(category) if category else self.db._food_items
        filtered = [i for i in items if i.fiber >= min_fiber]
        filtered.sort(key=lambda x: x.fiber, reverse=True)
        return filtered[:top_k]

    def recommend_low_sodium(self, max_sodium: int = 300,
                              category: Optional[str] = None,
                              top_k: int = 10) -> List[FoodItem]:
        items = self.db.get_by_category(category) if category else self.db._food_items
        filtered = [i for i in items if i.sodium <= max_sodium]
        filtered.sort(key=lambda x: x.sodium)
        return filtered[:top_k]

    def recommend_safe(self, exclude_allergens: List[str],
                        exclude_risks: Optional[List[str]] = None,
                        category: Optional[str] = None,
                        top_k: int = 10) -> List[FoodItem]:
        return self.db.filter_safe_items(
            category=category,
            exclude_allergens=exclude_allergens,
            exclude_risks=exclude_risks or [],
        )[:top_k]

    def recommend_healthy_top(self, top_k: int = 10) -> List[FoodItem]:
        healthy = [i for i in self.db._food_items
                   if "推荐" in i.tags and not i.risk_tags]
        healthy.sort(key=lambda x: x.health_score(), reverse=True)
        return healthy[:top_k]

    def recommend_weight_loss(self, calorie_limit: int = 500,
                               top_k: int = 10) -> List[FoodItem]:
        results = []
        for item in self.db._food_items:
            score = 0
            if item.calories <= calorie_limit: score += 30
            if item.protein >= 15: score += 20
            if item.fat <= 10: score += 15
            if item.fiber >= 3: score += 15
            if not item.risk_tags: score += 20
            if "减脂" in item.tags: score += 10
            if score >= 50:
                results.append((score, item))
        results.sort(key=lambda x: x[0], reverse=True)
        return [item for _, item in results[:top_k]]

    def recommend_muscle_gain(self, min_protein: float = 20.0,
                               top_k: int = 10) -> List[FoodItem]:
        results = []
        for item in self.db._food_items:
            score = 0
            if item.protein >= min_protein: score += 40
            if item.fat <= 25: score += 20
            if item.carbs >= 30: score += 15
            if not item.risk_tags: score += 15
            if score >= 50:
                results.append((score, item))
        results.sort(key=lambda x: x[0], reverse=True)
        return [item for _, item in results[:top_k]]

    def recommend_by_meal(self, meal_type: str, target_calories: int,
                           exclude_allergens: Optional[List[str]] = None,
                           top_k: int = 15) -> List[FoodItem]:
        meal_categories = {
            "早餐": ["主食", "汤品", "饮品"],
            "午餐": ["主食", "荤菜", "素菜", "汤品"],
            "晚餐": ["主食", "荤菜", "素菜", "汤品"],
            "加餐": ["水果", "饮品", "小吃"],
        }
        categories = meal_categories.get(meal_type, [])
        exclude_allergens = exclude_allergens or []
        candidates = []
        for cat in categories:
            cat_items = self.db.get_by_category(cat)
            for item in cat_items:
                if any(a in item.allergens for a in exclude_allergens):
                    continue
                calorie_diff = abs(item.calories - target_calories)
                health_penalty = len(item.risk_tags) * 30
                candidates.append((calorie_diff + health_penalty, item))
        candidates.sort(key=lambda x: x[0])
        return [item for _, item in candidates[:top_k]]

    def daily_meal_plan(self, daily_target: int,
                         exclude_allergens: Optional[List[str]] = None,
                         goal: str = "维持") -> Dict[str, List[Dict]]:
        breakfast_target = int(daily_target * 0.25)
        lunch_target = int(daily_target * 0.40)
        dinner_target = int(daily_target * 0.35)
        plan = {
            "早餐": [], "午餐": [], "晚餐": [],
            "早餐总热量": 0, "午餐总热量": 0, "晚餐总热量": 0,
            "总计热量": 0,
        }
        for meal, target in [("早餐", breakfast_target),
                              ("午餐", lunch_target),
                              ("晚餐", dinner_target)]:
            items = self.recommend_by_meal(meal, target, exclude_allergens, top_k=8)
            selected = items[:3] if len(items) >= 3 else items
            for item in selected:
                plan[meal].append(item.to_dict())
            total_kcal = sum(i.calories for i in selected)
            plan[f"{meal}总热量"] = total_kcal
            plan["总计热量"] += total_kcal
        plan["目标热量"] = daily_target
        plan["目标达成率"] = round(plan["总计热量"] / daily_target * 100, 1)
        return plan