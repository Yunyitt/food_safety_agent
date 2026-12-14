import pytest, sys, os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", ".."))

from src.data.nutrition_db import NutritionDatabase


class TestNutritionService:
    def setup_method(self):
        from src.services.nutrition_service import NutritionService
        self.service = NutritionService(db=NutritionDatabase())

    def test_query_food_exact(self):
        items = self.service.query_food("白米饭")
        assert len(items) > 0
        assert items[0].name == "白米饭"

    def test_query_food_fuzzy(self):
        items = self.service.query_food("红烧肉")
        assert len(items) > 0

    def test_query_food_not_found(self):
        items = self.service.query_food("不存在的外星菜")
        assert len(items) == 0

    def test_parse_meal_description(self):
        food_names = self.service.parse_meal_description("我吃了红烧肉和白米饭")
        assert len(food_names) > 0

    def test_analyze_meal(self):
        result = self.service.analyze_meal("红烧肉盖饭配白米饭")
        assert "total_calories" in result
        assert "items" in result
        assert "health_score" in result

    def test_analyze_meal_multiple(self):
        result = self.service.analyze_meal("宫保鸡丁 + 清炒时蔬 + 二两米饭 + 紫菜蛋花汤")
        assert result["total_calories"] > 300

    def test_statistics(self):
        stats = self.service.get_statistics()
        assert "total_calls" in stats
        assert "database_size" in stats
