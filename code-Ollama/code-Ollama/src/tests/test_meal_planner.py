import pytest, sys, os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", ".."))

from src.data.nutrition_db import NutritionDatabase
from src.utils.exceptions import MealPlanError


class TestMealPlanner:
    def setup_method(self):
        from src.services.meal_planner import MealPlanner
        self.planner = MealPlanner(db=NutritionDatabase())

    def test_plan_single_day_basic(self):
        plan = self.planner.plan_single_day(day_name="周一")
        assert len(plan.meals) == 3
        assert plan.total_calories > 0
        assert plan.day == "周一"

    def test_plan_with_courses(self):
        courses = [
            {"name": "高等数学", "start": "08:00", "end": "09:40"},
            {"name": "大学英语", "start": "10:00", "end": "11:40"},
        ]
        plan = self.planner.plan_single_day(day_name="周二", courses=courses)
        assert len(plan.meals) == 3

    def test_plan_with_allergens(self):
        plan = self.planner.plan_single_day(
            day_name="周三", exclude_allergens=["花生"]
        )
        for meal in plan.meals:
            for item in meal.items:
                assert "花生" not in item.get("allergens", [])

    def test_plan_invalid_target_calories(self):
        with pytest.raises(MealPlanError):
            self.planner.plan_single_day(day_name="测试", target_calories=5000)

    def test_plan_week(self):
        schedule = {"周一": [{"name": "课", "start": "08:00", "end": "09:40"}]}
        plans = self.planner.plan_week(schedule)
        assert len(plans) == 7

    def test_statistics(self):
        stats = self.planner.get_statistics()
        assert "total_plans_generated" in stats
