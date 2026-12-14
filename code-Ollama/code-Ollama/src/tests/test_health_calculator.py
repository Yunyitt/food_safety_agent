import unittest
from src.utils.health_calculator import HealthCalculator, UserProfile


class TestHealthCalculator(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.calc = HealthCalculator()

    def test_calculate_bmi(self):
        bmi = self.calc.calculate_bmi(170, 65)
        self.assertAlmostEqual(bmi, 22.5, delta=0.5)

    def test_bmi_category_normal(self):
        info = self.calc.bmi_category(22.0)
        self.assertEqual(info["category"], "正常")

    def test_bmi_category_thin(self):
        info = self.calc.bmi_category(17.0)
        self.assertEqual(info["category"], "偏瘦")

    def test_bmi_category_overweight(self):
        info = self.calc.bmi_category(26.0)
        self.assertEqual(info["category"], "偏胖")

    def test_bmi_category_obese(self):
        info = self.calc.bmi_category(30.0)
        self.assertEqual(info["category"], "肥胖")

    def test_calculate_bmr_male(self):
        bmr = self.calc.calculate_bmr(170, 65, 25, "男")
        self.assertGreater(bmr, 1400)
        self.assertLess(bmr, 1800)

    def test_calculate_bmr_female(self):
        bmr = self.calc.calculate_bmr(160, 55, 25, "女")
        self.assertGreater(bmr, 1200)
        self.assertLess(bmr, 1600)

    def test_calculate_tdee(self):
        bmr = 1500
        tdee = self.calc.calculate_tdee(bmr, "中等")
        self.assertAlmostEqual(tdee, 1500 * 1.55, delta=50)

    def test_daily_calorie_target_maintain(self):
        plan = self.calc.daily_calorie_target(170, 65, 25, "男", "中等", "维持")
        self.assertIn("daily_target", plan)
        self.assertIn("breakfast", plan)
        self.assertIn("lunch", plan)
        self.assertIn("dinner", plan)
        self.assertAlmostEqual(plan["breakfast"] + plan["lunch"] + plan["dinner"],
                               plan["daily_target"], delta=5)

    def test_daily_calorie_target_loss(self):
        plan = self.calc.daily_calorie_target(170, 70, 25, "男", "中等", "减脂")
        self.assertLess(plan["daily_target"], plan["tdee"])

    def test_water_need(self):
        water = self.calc.water_need(65)
        self.assertEqual(water, 1950)

    def test_water_need_with_activity(self):
        water = self.calc.water_need(65, 60)
        self.assertEqual(water, 1950 + 15)

    def test_protein_target(self):
        p = self.calc.protein_target(65, "中等", "维持")
        self.assertGreater(p, 0)

    def test_full_health_report(self):
        report = self.calc.full_health_report(170, 65, 25, "男", "中等", "维持")
        self.assertIn("bmi", report)
        self.assertIn("bmr_kcal", report)
        self.assertIn("daily_target_kcal", report)
        self.assertIn("water_ml", report)

    def test_invalid_gender_raises(self):
        with self.assertRaises(ValueError):
            self.calc.calculate_bmr(170, 65, 25, "未知")

    def test_invalid_height_raises(self):
        with self.assertRaises(ValueError):
            self.calc.calculate_bmr(50, 65, 25, "男")


if __name__ == "__main__":
    unittest.main()