import pytest, sys, os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", ".."))

from src.data.nutrition_db import NutritionDatabase
from src.utils.exceptions import BudgetError, InvalidInputError


class TestBudgetService:
    def setup_method(self):
        from src.services.budget_service import BudgetService
        self.service = BudgetService(db=NutritionDatabase())

    def test_create_weekly_budget(self):
        plan = self.service.create_budget_plan(budget=140, period="周")
        assert plan.budget_info.period == "周"
        assert plan.budget_info.total_budget == 140.0
        assert plan.budget_info.daily_budget == pytest.approx(20.0)

    def test_create_daily_budget(self):
        plan = self.service.create_budget_plan(budget=25, period="日")
        assert plan.budget_info.period == "日"

    def test_create_monthly_budget(self):
        plan = self.service.create_budget_plan(budget=600, period="月")
        assert plan.budget_info.period == "月"

    def test_combos_have_items(self):
        plan = self.service.create_budget_plan(budget=150, period="周")
        for combo in plan.daily_combos:
            assert len(combo.items) > 0

    def test_invalid_period(self):
        with pytest.raises(BudgetError):
            self.service.create_budget_plan(budget=100, period="年")

    def test_invalid_budget_too_low(self):
        with pytest.raises(InvalidInputError):
            self.service.create_budget_plan(budget=1, period="周")

    def test_savings_tracking(self):
        stats = self.service.get_statistics()
        assert "total_plans_generated" in stats
        assert "total_amount_saved" in stats
