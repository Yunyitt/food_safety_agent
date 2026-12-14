import pytest
import sys, os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", ".."))

from src.utils.exceptions import (
    FoodSafetyAgentError, ConfigError, APIKeyError, NutritionDataError,
    InvalidInputError, BudgetError, AllergyConflictError,
)


class TestExceptions:
    def test_base_exception(self):
        e = FoodSafetyAgentError("测试", code="TEST")
        assert e.message == "测试"
        assert e.code == "TEST"
        assert "TEST" in str(e)

    def test_config_error(self):
        e = ConfigError("配置错误")
        assert e.code == "CONFIG_ERROR"
        assert "配置错误" in str(e)

    def test_api_key_error_default(self):
        e = APIKeyError()
        assert e.code == "API_KEY_ERROR"
        assert "API Key" in str(e)


class TestInputValidator:
    def test_validate_text_normal(self):
        from src.utils.validators import InputValidator
        v = InputValidator()
        result = v.validate_text("你好")
        assert result == "你好"

    def test_validate_text_empty(self):
        from src.utils.validators import InputValidator
        v = InputValidator()
        with pytest.raises(InvalidInputError):
            v.validate_text("")

    def test_validate_budget_normal(self):
        from src.utils.validators import InputValidator
        v = InputValidator()
        result = v.validate_budget(140, "周")
        assert result == 140.0

    def test_validate_budget_zero(self):
        from src.utils.validators import InputValidator
        v = InputValidator()
        with pytest.raises(InvalidInputError):
            v.validate_budget(0, "周")

    def test_validate_meal_time(self):
        from src.utils.validators import InputValidator
        v = InputValidator()
        assert v.validate_meal_time("08:30") == "08:30"
        with pytest.raises(InvalidInputError):
            v.validate_meal_time("25:00")
        with pytest.raises(InvalidInputError):
            v.validate_meal_time("abc")

    def test_validate_allergens(self):
        from src.utils.validators import InputValidator
        v = InputValidator()
        result = v.validate_allergens(["花生", "牛奶"])
        assert "花生" in result
        assert "牛奶" in result


class TestNutritionDB:
    def test_load_database(self):
        from src.data.nutrition_db import NutritionDatabase
        db = NutritionDatabase()
        assert db.get_item_count() > 0

    def test_search_by_name(self):
        from src.data.nutrition_db import NutritionDatabase
        db = NutritionDatabase()
        results = db.search_by_name("米饭")
        assert len(results) > 0
        assert results[0].category == "主食"

    def test_fuzzy_search(self):
        from src.data.nutrition_db import NutritionDatabase
        db = NutritionDatabase()
        results = db.fuzzy_search("红烧烤肉")
        assert len(results) > 0

    def test_get_by_category(self):
        from src.data.nutrition_db import NutritionDatabase
        db = NutritionDatabase()
        items = db.get_by_category("荤菜")
        assert len(items) > 5

    def test_get_by_allergen(self):
        from src.data.nutrition_db import NutritionDatabase
        db = NutritionDatabase()
        items = db.get_by_allergen("花生")
        assert len(items) > 0

    def test_filter_safe_items(self):
        from src.data.nutrition_db import NutritionDatabase
        db = NutritionDatabase()
        safe = db.filter_safe_items(exclude_allergens=["花生"])
        for item in safe:
            assert "花生" not in item.allergens

    def test_fooditem_health_score(self):
        from src.data.nutrition_db import NutritionDatabase
        db = NutritionDatabase()
        items = db.get_by_category("素菜")
        if items:
            healthy = items[0]
            assert 0 <= healthy.health_score() <= 100
