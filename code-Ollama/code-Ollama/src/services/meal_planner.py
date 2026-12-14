from typing import List, Dict, Optional, Tuple
from dataclasses import dataclass, field
from datetime import time
from ..data.nutrition_db import NutritionDatabase, FoodItem
from ..utils.validators import InputValidator
from ..utils.exceptions import MealPlanError, InvalidInputError


@dataclass
class MealSlot:
    meal_type: str
    start_time: str
    end_time: str
    items: List[Dict] = field(default_factory=list)
    total_calories: int = 0
    reason: str = ""


@dataclass
class DailyPlan:
    day: str
    meals: List[MealSlot] = field(default_factory=list)
    total_calories: int = 0
    total_cost: float = 0.0
    notes: List[str] = field(default_factory=list)


class MealPlanner:
    """课表三餐规划服务 - 结合用户课表、作息和食堂营业时间生成三餐搭配"""

    BREAKFAST_RANGE = (time(6, 0), time(9, 30))
    LUNCH_RANGE = (time(11, 0), time(14, 0))
    DINNER_RANGE = (time(17, 0), time(20, 30))
    MIN_DAILY_CALORIES = 1200
    MAX_DAILY_CALORIES = 2400

    def __init__(self, db: Optional[NutritionDatabase] = None):
        self.db = db or NutritionDatabase()
        self.validator = InputValidator()
        self._plan_count = 0

    def plan_single_day(
        self,
        day_name: str,
        courses: Optional[List[Dict]] = None,
        dining_hours: Optional[Dict[str, Tuple[str, str]]] = None,
        preferences: Optional[Dict] = None,
        exclude_allergens: Optional[List[str]] = None,
        target_calories: Optional[int] = None,
    ) -> DailyPlan:
        self._plan_count += 1
        courses = courses or []
        dining_hours = dining_hours or {
            "早餐": ("06:30", "09:00"),
            "午餐": ("11:00", "13:00"),
            "晚餐": ("17:00", "19:30"),
        }
        preferences = preferences or {}
        exclude_allergens = exclude_allergens or []
        target_calories = target_calories or 1800

        if not (self.MIN_DAILY_CALORIES <= target_calories <= self.MAX_DAILY_CALORIES):
            raise MealPlanError(
                f"目标热量 {target_calories} 超出合理范围 [{self.MIN_DAILY_CALORIES}, {self.MAX_DAILY_CALORIES}]"
            )

        plan = DailyPlan(day=day_name)

        breakfast_slot = self._plan_meal(
            meal_type="早餐",
            dining_window=dining_hours.get("早餐", ("06:30", "09:00")),
            course_conflicts=self._find_conflicts(courses, self.BREAKFAST_RANGE),
            target_cal=round(target_calories * 0.25),
            exclude_allergens=exclude_allergens,
            preferences=preferences,
        )
        plan.meals.append(breakfast_slot)

        lunch_slot = self._plan_meal(
            meal_type="午餐",
            dining_window=dining_hours.get("午餐", ("11:00", "13:00")),
            course_conflicts=self._find_conflicts(courses, self.LUNCH_RANGE),
            target_cal=round(target_calories * 0.40),
            exclude_allergens=exclude_allergens,
            preferences=preferences,
        )
        plan.meals.append(lunch_slot)

        dinner_slot = self._plan_meal(
            meal_type="晚餐",
            dining_window=dining_hours.get("晚餐", ("17:00", "19:30")),
            course_conflicts=self._find_conflicts(courses, self.DINNER_RANGE),
            target_cal=round(target_calories * 0.35),
            exclude_allergens=exclude_allergens,
            preferences=preferences,
        )
        plan.meals.append(dinner_slot)

        plan.total_calories = sum(slot.total_calories for slot in plan.meals)
        plan.total_cost = self._calculate_total_cost(plan.meals)
        plan.notes = self._generate_notes(plan, courses)
        return plan

    def _plan_meal(
        self,
        meal_type: str,
        dining_window: Tuple[str, str],
        course_conflicts: List[Dict],
        target_cal: int,
        exclude_allergens: List[str],
        preferences: Dict,
    ) -> MealSlot:
        best_time = self._find_best_meal_time(dining_window, course_conflicts, meal_type)
        items = self._select_meal_items(meal_type, target_cal, exclude_allergens, preferences)
        total_cal = sum(i["calories"] for i in items)
        reason = self._explain_meal_choice(meal_type, best_time, course_conflicts, target_cal, total_cal)
        return MealSlot(
            meal_type=meal_type,
            start_time=best_time[0],
            end_time=best_time[1],
            items=items,
            total_calories=total_cal,
            reason=reason,
        )

    def _find_conflicts(self, courses: List[Dict], time_range: Tuple[time, time]) -> List[Dict]:
        conflicts = []
        t_start, t_end = time_range
        for course in courses:
            try:
                c_start = self._parse_time(course.get("start", ""))
                c_end = self._parse_time(course.get("end", ""))
                if c_start and c_end:
                    if c_start <= t_end and c_end >= t_start:
                        conflicts.append(course)
            except (ValueError, KeyError):
                continue
        return conflicts

    def _parse_time(self, time_str: str) -> Optional[time]:
        if not time_str:
            return None
        try:
            parts = time_str.split(":")
            return time(int(parts[0]), int(parts[1]))
        except (ValueError, IndexError):
            return None

    def _find_best_meal_time(
        self,
        dining_window: Tuple[str, str],
        conflicts: List[Dict],
        meal_type: str,
    ) -> Tuple[str, str]:
        d_start = self._parse_time(dining_window[0])
        d_end = self._parse_time(dining_window[1])
        if not d_start or not d_end:
            return dining_window
        if not conflicts:
            if meal_type == "早餐":
                ideal = time(7, 30)
            elif meal_type == "午餐":
                ideal = time(11, 45)
            else:
                ideal = time(17, 45)
            return self._fit_time_into_window(ideal, dining_window)
        for course in conflicts:
            c_end = self._parse_time(course.get("end", ""))
            if c_end:
                post_course_start = self._add_minutes(c_end, 15)
                post_course_end = self._add_minutes(c_end, 45)
                if d_start <= post_course_start <= d_end:
                    return (self._time_to_str(post_course_start), self._time_to_str(min(post_course_end, d_end)))
        return dining_window

    def _fit_time_into_window(self, ideal: time, window: Tuple[str, str]) -> Tuple[str, str]:
        w_start = self._parse_time(window[0])
        w_end = self._parse_time(window[1])
        if w_start <= ideal <= w_end:
            start = self._time_to_str(ideal)
            end = self._time_to_str(self._add_minutes(ideal, 30))
            return (start, end)
        if ideal < w_start:
            return window
        return window

    def _add_minutes(self, t: time, minutes: int) -> time:
        total_min = t.hour * 60 + t.minute + minutes
        return time((total_min // 60) % 24, total_min % 60)

    def _time_to_str(self, t: time) -> str:
        return f"{t.hour:02d}:{t.minute:02d}"

    def _select_meal_items(
        self,
        meal_type: str,
        target_cal: int,
        exclude_allergens: List[str],
        preferences: Dict,
    ) -> List[Dict]:
        items = []
        if meal_type == "早餐":
            staple = self._pick_best(["主食"], exclude_allergens, calories_range=(200, 350))
            drink = self._pick_best(["汤品", "饮品"], exclude_allergens, calories_range=(0, 150))
            protein = self._pick_best(["荤菜"], exclude_allergens, calories_range=(100, 250), allow_empty=True)
            if staple: items.append(staple)
            if drink: items.append(drink)
            if protein and protein["calories"] + sum(i["calories"] for i in items) < target_cal + 100:
                items.append(protein)
        elif meal_type == "午餐":
            staple = self._pick_best(["主食"], exclude_allergens, calories_range=(200, 300))
            meat = self._pick_best(["荤菜"], exclude_allergens, calories_range=(180, 300))
            veg = self._pick_best(["素菜"], exclude_allergens, calories_range=(50, 150))
            soup = self._pick_best(["汤品"], exclude_allergens, calories_range=(50, 200), allow_empty=True)
            if staple: items.append(staple)
            if meat: items.append(meat)
            if veg: items.append(veg)
            if soup: items.append(soup)
        else:
            staple = self._pick_best(["主食"], exclude_allergens, calories_range=(150, 250))
            light_meat = self._pick_best(["荤菜"], exclude_allergens, calories_range=(150, 250), allow_empty=True)
            veg = self._pick_best(["素菜"], exclude_allergens, calories_range=(50, 150))
            soup = self._pick_best(["汤品"], exclude_allergens, calories_range=(50, 150), allow_empty=True)
            if staple: items.append(staple)
            if veg: items.append(veg)
            if light_meat: items.append(light_meat)
            if soup: items.append(soup)
        return items

    def _pick_best(
        self,
        categories: List[str],
        exclude_allergens: List[str],
        calories_range: Tuple[int, int],
        allow_empty: bool = False,
    ) -> Optional[Dict]:
        candidates = []
        for cat in categories:
            cat_items = self.db.filter_safe_items(
                category=cat, exclude_allergens=exclude_allergens
            )
            for item in cat_items:
                if calories_range[0] <= item.calories <= calories_range[1]:
                    candidates.append(item)
        if not candidates:
            if allow_empty:
                return None
            all_safe = self.db.filter_safe_items(exclude_allergens=exclude_allergens)
            if all_safe:
                candidates = sorted(all_safe, key=lambda x: abs(x.calories - (calories_range[0] + calories_range[1]) // 2))[:3]
            else:
                return None
        candidates.sort(key=lambda x: x.health_score(), reverse=True)
        best = candidates[0]
        return {
            "name": best.name,
            "category": best.category,
            "calories": best.calories,
            "protein": best.protein,
            "fat": best.fat,
            "carbs": best.carbs,
            "risk_tags": best.risk_tags,
            "allergens": best.allergens,
            "health_score": best.health_score(),
            "price_range": best.price_range,
        }

    def _explain_meal_choice(
        self, meal_type: str, time_range: Tuple[str, str],
        conflicts: List[Dict], target: int, actual: int
    ) -> str:
        reason = f"{meal_type}安排在 {time_range[0]}-{time_range[1]}"
        if conflicts:
            course_names = "、".join(c.get("name", "课程") for c in conflicts)
            reason += f"，避开了冲突课程（{course_names}）"
        reason += f"，目标 {target} 大卡，实际约 {actual} 大卡"
        diff = actual - target
        if abs(diff) <= 50:
            reason += "，营养均衡"
        elif diff > 50:
            reason += "，热量略高，注意控制"
        else:
            reason += "，热量偏低，可适当加餐"
        return reason + "。"

    def _calculate_total_cost(self, meals: List[MealSlot]) -> float:
        total = 0.0
        for meal in meals:
            for item in meal.items:
                price_str = item.get("price_range", "0-0")
                try:
                    parts = price_str.split("-")
                    avg = (float(parts[0]) + float(parts[1])) / 2
                    total += avg
                except (ValueError, IndexError):
                    continue
        return round(total, 1)

    def _generate_notes(self, plan: DailyPlan, courses: List[Dict]) -> List[str]:
        notes = []
        if plan.total_calories < self.MIN_DAILY_CALORIES:
            notes.append(f"今日热量 {plan.total_calories} 大卡，低于建议最低值 {self.MIN_DAILY_CALORIES}，建议加餐。")
        elif plan.total_calories > self.MAX_DAILY_CALORIES:
            notes.append(f"今日热量 {plan.total_calories} 大卡，高于建议上限 {self.MAX_DAILY_CALORIES}，建议适当减少。")
        has_early_class = any(
            self._parse_time(c.get("start", "")) and self._parse_time(c["start"]) <= time(8, 0)
            for c in courses
        )
        if has_early_class:
            notes.append("今日有早八课程，建议提前 20 分钟出发去食堂，避免排队。")
        return notes

    def plan_week(self, course_schedule: Dict[str, List[Dict]], **kwargs) -> List[DailyPlan]:
        weekly_plans = []
        for day in ["周一", "周二", "周三", "周四", "周五", "周六", "周日"]:
            day_courses = course_schedule.get(day, [])
            plan = self.plan_single_day(day_name=day, courses=day_courses, **kwargs)
            weekly_plans.append(plan)
        return weekly_plans

    def get_statistics(self) -> Dict:
        return {"total_plans_generated": self._plan_count, "database_size": self.db.get_item_count()}
