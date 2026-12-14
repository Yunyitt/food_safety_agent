import unittest
from src.data.nutrition_db import NutritionDatabase, FoodItem


class TestNutritionDatabase(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.db = NutritionDatabase()

    def test_database_not_empty(self):
        self.assertGreater(self.db.get_item_count(), 0)

    def test_get_categories(self):
        cats = self.db.get_all_categories()
        self.assertIn("主食", cats)
        self.assertIn("荤菜", cats)
        self.assertIn("素菜", cats)

    def test_search_by_name(self):
        results = self.db.search_by_name("米饭")
        self.assertGreater(len(results), 0)
        self.assertIn("米饭", results[0].name)

    def test_exact_match(self):
        item = self.db.exact_match("白米饭")
        self.assertIsNotNone(item)
        self.assertEqual(item.calories, 232)

    def test_exact_match_nonexistent(self):
        item = self.db.exact_match("不存在的食物xyz")
        self.assertIsNone(item)

    def test_fuzzy_search(self):
        results = self.db.fuzzy_search("鱼")
        self.assertGreater(len(results), 0)
        names = [r.name for r in results]
        self.assertTrue(any("鱼" in n for n in names))

    def test_fuzzy_search_empty(self):
        results = self.db.fuzzy_search("")
        self.assertEqual(results, [])

    def test_get_by_category(self):
        staple = self.db.get_by_category("主食")
        self.assertGreater(len(staple), 0)
        for item in staple:
            self.assertEqual(item.category, "主食")

    def test_get_by_allergen(self):
        wheat_items = self.db.get_by_allergen("小麦")
        self.assertGreater(len(wheat_items), 0)
        for item in wheat_items:
            self.assertIn("小麦", item.allergens)

    def test_get_by_risk(self):
        high_fat = self.db.get_by_risk("高油")
        self.assertGreater(len(high_fat), 0)

    def test_filter_safe(self):
        safe = self.db.filter_safe_items(
            exclude_allergens=["小麦"],
            exclude_risks=["高油", "高盐"],
        )
        for item in safe:
            self.assertNotIn("小麦", item.allergens)
            self.assertNotIn("高油", item.risk_tags)
            self.assertNotIn("高盐", item.risk_tags)

    def test_food_item_health_score(self):
        good = self.db.exact_match("白灼虾")
        self.assertGreaterEqual(good.health_score(), 70)
        bad = self.db.exact_match("奶茶（全糖）")
        self.assertLessEqual(bad.health_score(), 50)

    def test_food_item_to_dict(self):
        item = self.db.exact_match("白米饭")
        d = item.to_dict()
        self.assertIsInstance(d, dict)
        self.assertEqual(d["name"], "白米饭")
        self.assertIn("calories", d)

    def test_get_stats(self):
        stats = self.db.get_stats()
        self.assertIn("total", stats)
        self.assertIn("by_category", stats)
        self.assertEqual(stats["total"], self.db.get_item_count())


if __name__ == "__main__":
    unittest.main()