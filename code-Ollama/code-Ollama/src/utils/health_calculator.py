from typing import Optional, Dict
from dataclasses import dataclass


@dataclass
class UserProfile:
    height: float
    weight: float
    age: int
    gender: str
    activity_level: str = "中等"


class HealthCalculator:
    """健康计算器 - 提供 BMI/BMR/TDEE/每日热量推荐等健康指标计算"""

    ACTIVITY_MULTIPLIERS = {
        "sedentary": 1.2,
        "轻度": 1.375,
        "中等": 1.55,
        "较高": 1.725,
        "高强度": 1.9,
    }

    BMI_CATEGORIES = [
        (0, 18.5, "偏瘦", "建议适当增加热量摄入，多吃高蛋白食物和主食，配合力量训练。"),
        (18.5, 24, "正常", "体重在健康范围内，继续保持均衡饮食和适量运动。"),
        (24, 28, "偏胖", "建议控制高热量高脂食物摄入，增加有氧运动，每周运动 150 分钟以上。"),
        (28, 100, "肥胖", "建议严格控制饮食，减少油糖盐，每天进行 30-60 分钟中等强度有氧运动。"),
    ]

    def calculate_bmi(self, height_cm: float, weight_kg: float) -> float:
        if height_cm <= 0 or weight_kg <= 0:
            raise ValueError("身高和体重必须为正数")
        height_m = height_cm / 100.0
        return round(weight_kg / (height_m * height_m), 1)

    def bmi_category(self, bmi: float) -> Dict[str, str]:
        for low, high, label, advice in self.BMI_CATEGORIES:
            if low <= bmi < high:
                return {"category": label, "advice": advice}
        return {"category": "未知", "advice": ""}

    def calculate_bmr(self, height_cm: float, weight_kg: float,
                      age: int, gender: str) -> int:
        if not (100 <= height_cm <= 250):
            raise ValueError(f"身高 {height_cm}cm 不在合理范围 [100, 250]")
        if not (20 <= weight_kg <= 200):
            raise ValueError(f"体重 {weight_kg}kg 不在合理范围 [20, 200]")
        if not (10 <= age <= 100):
            raise ValueError(f"年龄 {age} 不在合理范围 [10, 100]")
        gender = gender.lower()
        if gender in ("男", "male", "m"):
            return int(10 * weight_kg + 6.25 * height_cm - 5 * age + 5)
        elif gender in ("女", "female", "f"):
            return int(10 * weight_kg + 6.25 * height_cm - 5 * age - 161)
        else:
            raise ValueError(f"未知性别: {gender}，请使用 男/女")

    def calculate_tdee(self, bmr: int, activity_level: str = "中等") -> int:
        if activity_level not in self.ACTIVITY_MULTIPLIERS:
            raise ValueError(f"未知活动水平: {activity_level}")
        return int(bmr * self.ACTIVITY_MULTIPLIERS[activity_level])

    def daily_calorie_target(
        self,
        height_cm: float,
        weight_kg: float,
        age: int,
        gender: str,
        activity_level: str = "中等",
        goal: str = "维持",
    ) -> Dict[str, int]:
        bmr = self.calculate_bmr(height_cm, weight_kg, age, gender)
        tdee = self.calculate_tdee(bmr, activity_level)
        goal = goal.strip()
        if goal in ("维持", "保持", "maintain"):
            target = tdee
        elif goal in ("减脂", "减重", "lose", "loss"):
            target = max(1200, int(tdee - 300))
        elif goal in ("增肌", "增重", "gain", "muscle"):
            target = int(tdee + 300)
        else:
            raise ValueError(f"未知目标: {goal}")
        return {
            "bmr": bmr,
            "tdee": tdee,
            "daily_target": target,
            "breakfast": int(target * 0.25),
            "lunch": int(target * 0.40),
            "dinner": int(target * 0.35),
        }

    def water_need(self, weight_kg: float, activity_minutes: int = 0) -> int:
        base = int(weight_kg * 30)
        extra = int(activity_minutes * 0.25)
        return base + extra

    def protein_target(self, weight_kg: float,
                       activity_level: str = "中等",
                       goal: str = "维持") -> int:
        per_kg = {"sedentary": 0.8, "轻度": 1.0, "中等": 1.2,
                  "较高": 1.5, "高强度": 1.8}
        if goal in ("增肌", "增重"):
            per_kg = {k: v + 0.3 for k, v in per_kg.items()}
        multiplier = per_kg.get(activity_level, 1.2)
        return int(weight_kg * multiplier)

    def fat_target(self, daily_calories: int, goal: str = "维持") -> int:
        if goal in ("减脂", "减重"):
            ratio = 0.20
        else:
            ratio = 0.25
        return int(daily_calories * ratio / 9)

    def carbs_target(self, daily_calories: int, goal: str = "维持") -> int:
        if goal in ("减脂", "减重"):
            ratio = 0.40
        else:
            ratio = 0.50
        return int(daily_calories * ratio / 4)

    def create_user_profile(self, height: float, weight: float,
                            age: int, gender: str,
                            activity_level: str = "中等") -> UserProfile:
        return UserProfile(
            height=height, weight=weight, age=age,
            gender=gender, activity_level=activity_level,
        )

    def full_health_report(self, height_cm: float, weight_kg: float,
                           age: int, gender: str,
                           activity_level: str = "中等",
                           goal: str = "维持") -> Dict:
        bmi = self.calculate_bmi(height_cm, weight_kg)
        bmi_info = self.bmi_category(bmi)
        calorie_plan = self.daily_calorie_target(
            height_cm, weight_kg, age, gender, activity_level, goal
        )
        water = self.water_need(weight_kg)
        protein = self.protein_target(weight_kg, activity_level, goal)
        fat = self.fat_target(calorie_plan["daily_target"], goal)
        carbs = self.carbs_target(calorie_plan["daily_target"], goal)
        return {
            "bmi": bmi,
            "bmi_category": bmi_info["category"],
            "bmi_advice": bmi_info["advice"],
            "bmr_kcal": calorie_plan["bmr"],
            "tdee_kcal": calorie_plan["tdee"],
            "daily_target_kcal": calorie_plan["daily_target"],
            "meal_distribution": {
                "breakfast_kcal": calorie_plan["breakfast"],
                "lunch_kcal": calorie_plan["lunch"],
                "dinner_kcal": calorie_plan["dinner"],
            },
            "water_ml": water,
            "protein_g": protein,
            "fat_g": fat,
            "carbs_g": carbs,
            "goal": goal,
            "activity_level": activity_level,
        }