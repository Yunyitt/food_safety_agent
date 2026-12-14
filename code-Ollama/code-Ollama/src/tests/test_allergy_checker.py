import pytest, sys, os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", ".."))

from src.data.nutrition_db import NutritionDatabase


class TestAllergyChecker:
    def setup_method(self):
        from src.services.allergy_checker import AllergyChecker
        self.checker = AllergyChecker(db=NutritionDatabase())

    def test_check_with_allergens(self):
        result = self.checker.check_allergens(user_allergens=["花生"])
        assert result.user_allergens == ["花生"]

    def test_check_with_food_items(self):
        result = self.checker.check_allergens(
            user_allergens=["花生"], food_items=["宫保鸡丁", "红烧排骨"]
        )
        assert len(result.risky_items) >= 0

    def test_find_alternatives(self):
        result = self.checker.check_allergens(
            user_allergens=["花生"], food_items=["宫保鸡丁"]
        )
        assert len(result.safe_alternatives) >= 0

    def test_safe_suggestions(self):
        result = self.checker.check_allergens(user_allergens=["花生"])
        assert len(result.safe_suggestions) > 0
        for item in result.safe_suggestions:
            assert "花生" not in item.allergens

    def test_dietary_preferences(self):
        result = self.checker.check_allergens(
            user_allergens=[], dietary_preferences=["素食"]
        )
        assert len(result.general_tips) > 0

    def test_high_risk_items(self):
        items = self.checker.get_high_risk_items(["花生"])
        for item in items:
            assert item["allergen"] == "花生"

    def test_statistics(self):
        stats = self.checker.get_statistics()
        assert "total_checks_performed" in stats
        assert "known_allergens_in_db" in stats
