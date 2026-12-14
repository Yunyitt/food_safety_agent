import unittest
from src.data.nutrition_db import NutritionDatabase
from src.services.food_recommender import FoodRecommender
from src.utils.health_calculator import HealthCalculator
from src.services.report_generator import ReportGenerator


class TestIntegration(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.db = NutritionDatabase()
        cls.recommender = FoodRecommender(cls.db)
        cls.calc = HealthCalculator()

    def test_end_to_end_query(self):
        item = self.db.exact_match("宫保鸡丁")
        self.assertIsNotNone(item)
        self.assertGreater(item.calories, 0)

    def test_recommend_and_plan(self):
        plan = self.recommender.daily_meal_plan(2000, goal="减脂")
        self.assertIn("早餐", plan)
        self.assertIn("午餐", plan)
        self.assertIn("晚餐", plan)
        self.assertGreater(plan["总计热量"], 0)

    def test_report_generation(self):
        plan = self.recommender.daily_meal_plan(2000)
        report = ReportGenerator.meal_plan_report(plan)
        self.assertIn("每日饮食计划", report)
        self.assertIn("早餐", report)

    def test_health_full_flow(self):
        health = self.calc.full_health_report(170, 65, 25, "男", "中等", "维持")
        self.assertIn("bmi", health)
        report = ReportGenerator.health_summary_report(health)
        self.assertIn("健康摘要报告", report)

    def test_recommend_exclude_allergens(self):
        safe = self.recommender.recommend_safe(exclude_allergens=["海鲜"])
        for item in safe:
            self.assertNotIn("海鲜", item.allergens)
            self.assertNotIn("虾", item.allergens)
            self.assertNotIn("鱼", item.allergens)

    def test_comparison_report(self):
        a = self.db.exact_match("白米饭")
        b = self.db.exact_match("白切鸡")
        self.assertIsNotNone(a)
        self.assertIsNotNone(b)
        report = ReportGenerator.nutrition_comparison_report(
            "白米饭", a.to_dict(), "白切鸡", b.to_dict()
        )
        self.assertIn("营养对比", report)

    def test_allergy_warning_report(self):
        allergens = ["小麦", "海鲜"]
        report = ReportGenerator.allergy_warning_report(
            "汉堡", ["小麦", "鸡蛋"], allergens
        )
        self.assertIn("过敏风险提示", report)


if __name__ == "__main__":
    unittest.main()