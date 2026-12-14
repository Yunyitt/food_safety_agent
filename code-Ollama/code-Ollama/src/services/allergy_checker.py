from typing import List, Dict, Optional, Tuple
from dataclasses import dataclass, field
from ..data.nutrition_db import NutritionDatabase, FoodItem
from ..utils.validators import InputValidator
from ..utils.exceptions import AllergyConflictError, InvalidInputError


@dataclass
class RiskItem:
    food_name: str
    allergens: List[str]
    risk_level: str
    suggestion: str


@dataclass
class SafeAlternative:
    original: str
    alternative: str
    category: str
    avg_price: float
    reason: str


@dataclass
class AllergyCheckResult:
    user_allergens: List[str]
    risky_items: List[RiskItem]
    safe_alternatives: List[SafeAlternative]
    safe_suggestions: List[FoodItem]
    general_tips: List[str] = field(default_factory=list)


class AllergyChecker:
    """忌口与过敏原避雷服务 - 识别菜品风险并提供替代选择"""

    COMMON_ALLERGENS = {
        "花生", "坚果", "牛奶", "乳制品", "乳糖", "鸡蛋", "海鲜", "虾", "蟹",
        "贝类", "鱼", "小麦", "面筋", "麸质", "大豆", "芝麻", "芒果", "菠萝",
        "猕猴桃", "花生酱", "杏仁", "核桃", "腰果", "鱿鱼", "章鱼", "三文鱼",
        "金枪鱼", "黄豆", "豆腐", "蛋黄", "鸭蛋", "鹅蛋",
    }

    DIETARY_PREFERENCES = {
        "素食": ["荤菜"],
        "纯素": ["荤菜", "乳制品", "鸡蛋"],
        "清真": ["猪肉", "非清真认证菜品"],
        "低糖": ["高糖"],
        "低脂": ["高油"],
        "低盐": ["高盐"],
    }

    def __init__(self, db: Optional[NutritionDatabase] = None):
        self.db = db or NutritionDatabase()
        self.validator = InputValidator()
        self._check_count = 0

    def check_allergens(
        self,
        user_allergens: List[str],
        dietary_preferences: Optional[List[str]] = None,
        food_items: Optional[List[str]] = None,
    ) -> AllergyCheckResult:
        self._check_count += 1
        user_allergens = self.validator.validate_allergens(user_allergens)
        dietary_preferences = dietary_preferences or []
        food_items = food_items or []
        risky_items = []
        for food_name in food_items:
            risky = self._check_single_food(food_name, user_allergens, dietary_preferences)
            risky_items.extend(risky)
        alternatives = self._find_alternatives(risky_items, user_allergens, dietary_preferences)
        safe_suggestions = self._suggest_safe_foods(user_allergens, dietary_preferences)
        tips = self._generate_tips(user_allergens, dietary_preferences)
        return AllergyCheckResult(
            user_allergens=user_allergens,
            risky_items=risky_items,
            safe_alternatives=alternatives,
            safe_suggestions=safe_suggestions,
            general_tips=tips,
        )

    def _check_single_food(
        self,
        food_name: str,
        allergens: List[str],
        preferences: List[str],
    ) -> List[RiskItem]:
        results = []
        items = self.db.fuzzy_search(food_name, top_k=3)
        if not items:
            return results
        for item in items:
            matched_allergens = [a for a in allergens if a in item.allergens or item.name]
            if not matched_allergens:
                matched_allergens = self._fuzzy_match_allergens(allergens, item)
            risk_level = "高" if matched_allergens else "低"
            violates_pref = []
            for pref in preferences:
                restricted = self.DIETARY_PREFERENCES.get(pref, [])
                if item.category in restricted or any(r in item.risk_tags for r in restricted):
                    violates_pref.append(pref)
                    risk_level = "中" if risk_level == "低" else "高"
            if matched_allergens or violates_pref:
                reasons = matched_allergens + violates_pref
                results.append(RiskItem(
                    food_name=item.name,
                    allergens=reasons,
                    risk_level=risk_level,
                    suggestion=f"⚠ 含有/涉及 {'、'.join(reasons)}，"
                               f"{'强烈建议避免' if risk_level == '高' else '需谨慎确认'}",
                ))
        return results

    def _fuzzy_match_allergens(self, allergens: List[str], item: FoodItem) -> List[str]:
        matched = []
        for a in allergens:
            for item_al in item.allergens:
                if a in item_al or item_al in a:
                    matched.append(a)
                    break
            if a in item.name:
                matched.append(a)
        return list(set(matched))

    def _find_alternatives(
        self,
        risky_items: List[RiskItem],
        user_allergens: List[str],
        preferences: List[str],
    ) -> List[SafeAlternative]:
        alternatives = []
        for risky in risky_items:
            original_items = self.db.fuzzy_search(risky.food_name, top_k=1)
            if not original_items:
                continue
            original = original_items[0]
            safe_pool = self.db.filter_safe_items(
                exclude_allergens=user_allergens,
                exclude_risks=[p for pref in preferences for p in self.DIETARY_PREFERENCES.get(pref, [])],
            )
            safe_pool = [f for f in safe_pool if f.category == original.category and f.name != original.name]
            if not safe_pool:
                safe_pool = self.db.filter_safe_items(
                    exclude_allergens=user_allergens,
                )
                safe_pool = [f for f in safe_pool if f.category == original.category]
            if safe_pool:
                safe_pool.sort(key=lambda x: abs(self._avg_price(x) - self._avg_price(original)))
                alt = safe_pool[0]
                alternatives.append(SafeAlternative(
                    original=original.name,
                    alternative=alt.name,
                    category=alt.category,
                    avg_price=self._avg_price(alt),
                    reason=f"同价位替代，安全无 {'、'.join(risky.allergens)} 风险",
                ))
        return alternatives

    def _suggest_safe_foods(
        self,
        allergens: List[str],
        preferences: List[str],
    ) -> List[FoodItem]:
        excluded_risks = ["高油", "高盐", "高糖"]
        restricted_cats = []
        for pref in preferences:
            restricted_cats.extend(self.DIETARY_PREFERENCES.get(pref, []))
        all_safe = self.db.filter_safe_items(exclude_allergens=allergens, exclude_risks=excluded_risks)
        if restricted_cats:
            all_safe = [f for f in all_safe if f.category not in restricted_cats]
        all_safe.sort(key=lambda x: x.health_score(), reverse=True)
        return all_safe[:10]

    def _avg_price(self, item: FoodItem) -> float:
        try:
            parts = item.price_range.split("-")
            return (float(parts[0]) + float(parts[1])) / 2
        except (ValueError, IndexError):
            return 3.0

    def _generate_tips(self, allergens: List[str], preferences: List[str]) -> List[str]:
        tips = []
        if allergens:
            tips.append(f"🚫 您标注的过敏原：{'、'.join(allergens)}")
            tips.append("⚠ 点单时务必跟打菜阿姨确认菜品成分，避免配料/酱料中隐藏的过敏原。")
            tips.append("💡 过敏严重者建议随身携带过敏药物，并告知同餐同学。")
        if preferences:
            tips.append(f"🥗 饮食偏好：{'、'.join(preferences)}")
            if "清真" in preferences:
                tips.append("🕌 清真同学注意区分「清真认证」与「非清真」窗口，避免混拿。")
            if "素食" in preferences or "纯素" in preferences:
                tips.append("🌱 素食同学注意部分素菜可能使用动物油脂炒制，建议询问确认。")
        tips.append("📋 安全习惯：吃饭前先扫一眼菜品颜色和配料，有疑问就问阿姨。")
        return tips

    def get_high_risk_items(self, allergens: List[str]) -> List[Dict]:
        results = []
        for a in allergens:
            items = self.db.get_by_allergen(a)
            for item in items:
                results.append({
                    "allergen": a,
                    "food_name": item.name,
                    "category": item.category,
                    "risk_tags": item.risk_tags,
                })
        return results

    def get_statistics(self) -> Dict:
        return {
            "total_checks_performed": self._check_count,
            "known_allergens_in_db": list(self.COMMON_ALLERGENS),
            "database_size": self.db.get_item_count(),
        }
