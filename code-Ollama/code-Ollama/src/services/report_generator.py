from typing import Dict, List, Optional, Any
from datetime import datetime


class ReportGenerator:
    """报告生成器 - 生成健康分析、营养评估、饮食日记等报告"""

    @staticmethod
    def health_summary_report(health_data: Dict) -> str:
        lines = ["=" * 60, "健康摘要报告", "=" * 60]
        if "bmi" in health_data:
            lines.append(f"BMI 指数: {health_data['bmi']}")
            lines.append(f"BMI 分类: {health_data.get('bmi_category', '-')}")
        if "bmi_advice" in health_data:
            lines.append(f"健康建议: {health_data['bmi_advice']}")
        lines.append("-" * 60)
        if "bmr_kcal" in health_data:
            lines.append(f"基础代谢 (BMR): {health_data['bmr_kcal']} kcal")
        if "tdee_kcal" in health_data:
            lines.append(f"每日总消耗 (TDEE): {health_data['tdee_kcal']} kcal")
        if "daily_target_kcal" in health_data:
            lines.append(f"每日热量目标: {health_data['daily_target_kcal']} kcal")
        if "meal_distribution" in health_data:
            md = health_data["meal_distribution"]
            lines.append(f"  早餐目标: {md.get('breakfast_kcal', '-')} kcal")
            lines.append(f"  午餐目标: {md.get('lunch_kcal', '-')} kcal")
            lines.append(f"  晚餐目标: {md.get('dinner_kcal', '-')} kcal")
        lines.append("-" * 60)
        if "protein_g" in health_data:
            lines.append(f"建议蛋白质摄入: {health_data['protein_g']} g")
        if "fat_g" in health_data:
            lines.append(f"建议脂肪摄入: {health_data['fat_g']} g")
        if "carbs_g" in health_data:
            lines.append(f"建议碳水摄入: {health_data['carbs_g']} g")
        if "water_ml" in health_data:
            lines.append(f"建议饮水量: {health_data['water_ml']} ml")
        lines.append("=" * 60)
        lines.append(f"生成时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
        return "\n".join(lines)

    @staticmethod
    def meal_plan_report(plan: Dict) -> str:
        lines = ["=" * 60, "每日饮食计划", "=" * 60]
        for meal in ["早餐", "午餐", "晚餐"]:
            if meal not in plan:
                continue
            lines.append(f"\n【{meal}】 (目标 {plan.get(f'{meal}总热量', 0)} kcal)")
            for item in plan[meal]:
                name = item.get("name", "?")
                kcal = item.get("calories", 0)
                p = item.get("protein", 0)
                f = item.get("fat", 0)
                c = item.get("carbs", 0)
                lines.append(f"  - {name}")
                lines.append(f"    热量: {kcal} kcal  蛋白: {p}g  脂肪: {f}g  碳水: {c}g")
        lines.append("-" * 60)
        lines.append(f"总计摄入: {plan.get('总计热量', 0)} kcal")
        if "目标热量" in plan:
            lines.append(f"目标热量: {plan['目标热量']} kcal")
        if "目标达成率" in plan:
            lines.append(f"达成率: {plan['目标达成率']}%")
        lines.append("=" * 60)
        return "\n".join(lines)

    @staticmethod
    def nutrition_comparison_report(food_name_a: str, food_a: Dict,
                                     food_name_b: str, food_b: Dict) -> str:
        keys = [
            ("calories", "热量 (kcal)"),
            ("protein", "蛋白质 (g)"),
            ("fat", "脂肪 (g)"),
            ("carbs", "碳水 (g)"),
            ("fiber", "膳食纤维 (g)"),
            ("sodium", "钠 (mg)"),
        ]
        lines = ["=" * 60, f"营养对比: {food_name_a} vs {food_name_b}",
                 "=" * 60]
        lines.append(f"{'营养指标':<20} {food_name_a:>15} {food_name_b:>15}")
        lines.append("-" * 60)
        best = {}
        for key, label in keys:
            va = food_a.get(key, 0)
            vb = food_b.get(key, 0)
            better = ""
            if key == "calories" or key == "fat" or key == "sodium":
                better = "← 前者" if va < vb else "← 后者" if vb < va else ""
            else:
                better = "← 前者" if va > vb else "← 后者" if vb > va else ""
            best[key] = better
            lines.append(f"{label:<20} {str(va):>15} {str(vb):>15}  {better}")
        lines.append("=" * 60)
        return "\n".join(lines)

    @staticmethod
    def allergy_warning_report(food_name: str, allergens: List[str],
                                 user_allergens: List[str]) -> str:
        overlap = [a for a in allergens if a in user_allergens]
        lines = ["=" * 60, "⚠️ 过敏风险提示", "=" * 60]
        lines.append(f"食物: {food_name}")
        if overlap:
            lines.append(f"\n⚠️ 警告: 该食物包含您已知的过敏原!")
            lines.append(f"  交叉过敏原: {', '.join(overlap)}")
            lines.append(f"  建议避免食用，或在食用前咨询医生。")
        else:
            lines.append(f"\n✅ 安全: 该食物不含您已知的过敏原。")
        if allergens:
            lines.append(f"\n该食物含有的全部过敏原: {', '.join(allergens)}")
        if user_allergens:
            lines.append(f"您个人的过敏原清单: {', '.join(user_allergens)}")
        lines.append("=" * 60)
        return "\n".join(lines)

    @staticmethod
    def daily_summary_report(date: str, meals: List[Dict],
                              target_kcal: int) -> str:
        total_kcal = 0
        total_protein = 0
        total_fat = 0
        total_carbs = 0
        lines = ["=" * 60, f"每日饮食日志 - {date}", "=" * 60]
        for meal in meals:
            meal_name = meal.get("meal_type", "未分类")
            items = meal.get("items", [])
            lines.append(f"\n【{meal_name}】")
            meal_kcal = 0
            for item in items:
                meal_kcal += item.get("calories", 0)
                total_protein += item.get("protein", 0)
                total_fat += item.get("fat", 0)
                total_carbs += item.get("carbs", 0)
                lines.append(f"  - {item.get('name', '?')}: "
                             f"{item.get('calories', 0)} kcal")
            lines.append(f"  小计: {meal_kcal} kcal")
            total_kcal += meal_kcal
        lines.append("-" * 60)
        lines.append(f"全天摄入: {total_kcal} kcal")
        lines.append(f"目标热量: {target_kcal} kcal")
        diff = total_kcal - target_kcal
        if diff > 0:
            lines.append(f"超  {diff} kcal ({diff / target_kcal * 100:.1f}%)")
        else:
            lines.append(f"差  {abs(diff)} kcal ({abs(diff) / target_kcal * 100:.1f}%)")
        lines.append(f"蛋白质: {total_protein:.1f} g")
        lines.append(f"脂肪: {total_fat:.1f} g")
        lines.append(f"碳水: {total_carbs:.1f} g")
        lines.append("=" * 60)
        return "\n".join(lines)

    @staticmethod
    def export_report_to_text(report: str, filepath: str):
        try:
            with open(filepath, "w", encoding="utf-8") as f:
                f.write(report)
        except Exception as e:
            raise IOError(f"导出报告失败: {e}")