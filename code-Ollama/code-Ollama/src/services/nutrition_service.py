import re
from typing import List, Dict, Optional, Tuple
from ..data.nutrition_db import NutritionDatabase, FoodItem
from ..utils.exceptions import NutritionDataError
from ..utils.logger import ChatLogger


class NutritionService:
    """热量营养查询服务 - 解析用户菜品描述，查询营养数据并汇总"""

    def __init__(self, db: Optional[NutritionDatabase] = None, logger: Optional[ChatLogger] = None):
        self.db = db or NutritionDatabase()
        self.logger = logger
        self._total_calls = 0
        self._total_items_queried = 0

    def query_food(self, food_name: str) -> List[FoodItem]:
        self._total_calls += 1
        if not food_name or not food_name.strip():
            return []
        food_name = food_name.strip()
        item = self.db.exact_match(food_name)
        if item:
            self._total_items_queried += 1
            if self.logger: self.logger.log_user_input(f"查询菜品: {food_name}")
            return [item]
        items = self.db.fuzzy_search(food_name, top_k=3)
        if items:
            self._total_items_queried += 1
            if self.logger: self.logger.log_user_input(f"模糊查询菜品: {food_name}")
            return items
        items = self.db.search_by_name(food_name)
        self._total_items_queried += 1
        if self.logger: self.logger.log_user_input(f"关键词查询菜品: {food_name}")
        return items[:3] if items else []

    def query_multiple(self, food_names: List[str]) -> List[Dict]:
        results = []
        for name in food_names:
            items = self.query_food(name)
            for item in items:
                results.append({
                    "queried_name": name,
                    "matched_item": item.name,
                    "category": item.category,
                    "serving_size": item.serving_size,
                    "calories": item.calories,
                    "protein": item.protein,
                    "fat": item.fat,
                    "carbs": item.carbs,
                    "fiber": item.fiber,
                    "sodium": item.sodium,
                    "allergens": item.allergens,
                    "risk_tags": item.risk_tags,
                    "health_score": item.health_score(),
                })
        return results

    def parse_meal_description(self, description: str) -> List[str]:
        if not description:
            return []
        patterns = [
            r"[一-龥]+(?:饭|面|粥|汤|菜|肉|鱼|鸡|蛋|饺|包|花卷|馒头|饼|堡|卷)",
            r"[一-龥]{2,8}",
        ]
        found = []
        for pat in patterns:
            matches = re.findall(pat, description)
            found.extend(matches)
        return list(dict.fromkeys(found))[:10]

    def analyze_meal(self, description: str) -> Dict:
        food_names = self.parse_meal_description(description)
        if not food_names:
            food_names = [description]
        results = self.query_multiple(food_names)
        if not results:
            raise NutritionDataError(description)
        total_calories = sum(r["calories"] for r in results)
        total_protein = round(sum(r["protein"] for r in results), 1)
        total_fat = round(sum(r["fat"] for r in results), 1)
        total_carbs = round(sum(r["carbs"] for r in results), 1)
        all_risks = list(set(tag for r in results for tag in r["risk_tags"]))
        all_allergens = list(set(a for r in results for a in r["allergens"]))
        avg_score = round(sum(r["health_score"] for r in results) / len(results), 1)
        return {
            "items": results,
            "total_calories": total_calories,
            "total_protein": total_protein,
            "total_fat": total_fat,
            "total_carbs": total_carbs,
            "risk_tags": all_risks,
            "allergens": all_allergens,
            "health_score": avg_score,
            "meal_summary": self._generate_summary(results, total_calories, all_risks),
        }

    def _generate_summary(self, items: List[Dict], total_cal: int, risks: List[str]) -> str:
        food_list = "、".join(r["matched_item"] for r in items)
        risk_text = ""
        if risks:
            risk_text = f"存在{'、'.join(risks)}风险，"
        health_tip = ""
        if total_cal > 800:
            health_tip = "建议搭配一份清淡蔬菜或减少主食量。"
        elif total_cal < 300:
            health_tip = "热量偏低，可加一份水果或坚果补充能量。"
        else:
            health_tip = "热量适中，搭配合理。"
        lines = [
            f"菜品：{food_list}",
            f"合计约 {total_cal} 大卡",
            f"{risk_text}{health_tip}",
        ]
        return "\n".join(lines)

    def get_statistics(self) -> Dict:
        return {
            "total_calls": self._total_calls,
            "total_items_queried": self._total_items_queried,
            "database_size": self.db.get_item_count(),
            "categories": self.db.get_all_categories(),
        }