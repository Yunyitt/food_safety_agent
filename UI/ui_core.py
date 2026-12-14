"""
食安小厨 · UI 业务核心

职责：
1. 加载 code-Ollama 项目中的真实菜品库与六大业务服务
2. 用户档案、饮食日志、消费记录的本地持久化
3. 过敏/偏好判定、规则对话引擎、膳食报告文本生成

本模块不依赖 Streamlit，可单独导入测试。
"""
from __future__ import annotations

import json
import os
import sys
from datetime import date, datetime, timedelta
from functools import lru_cache
from pathlib import Path
from typing import Dict, List, Optional

# ==================== 路径与服务加载 ====================
UI_DIR = Path(__file__).resolve().parent
PROJECT_ROOT = UI_DIR.parent
CORE_DIR = PROJECT_ROOT / "code-Ollama" / "code-Ollama"

if str(CORE_DIR) not in sys.path:
    sys.path.insert(0, str(CORE_DIR))

from src.data.nutrition_db import FOOD_DATABASE, FoodItem, NutritionDatabase  # noqa: E402
from src.services.allergy_checker import AllergyChecker  # noqa: E402
from src.services.budget_service import BudgetService  # noqa: E402
from src.services.food_recommender import FoodRecommender  # noqa: E402
from src.services.meal_planner import MealPlanner  # noqa: E402
from src.services.nutrition_service import NutritionService  # noqa: E402
from src.services.report_generator import ReportGenerator  # noqa: E402
from src.utils.health_calculator import HealthCalculator  # noqa: E402

import data_extender as ext  # noqa: E402

# 在 UI 层就地扩展菜品库（131 -> 173）与过敏原体系（13 -> 40+）
ext.extend_runtime_database()

DATA_FILE = UI_DIR / "user_data.json"

WEEKDAYS = ["周一", "周二", "周三", "周四", "周五", "周六", "周日"]
PERIOD_TIMES = {
    "1-2节": ("08:00", "09:40"),
    "3-4节": ("10:00", "11:40"),
    "5-6节": ("14:00", "15:40"),
    "7-8节": ("16:00", "17:40"),
    "9-10节": ("19:00", "20:40"),
}
ALLERGEN_OPTIONS = list(ext.ALLERGEN_LIBRARY)
DIET_PREFERENCES = ["素食", "清真", "低糖", "低脂", "低盐", "高蛋白"]

# 用户说法 -> 数据库过敏原标签的别名映射
ALLERGEN_ALIASES = {
    "牛奶": ["牛奶", "乳制品", "乳糖"],
    "乳制品": ["乳制品", "牛奶"],
    "海鲜": ["海鲜", "虾", "蟹", "鱼", "贝类", "章鱼", "鱿鱼"],
    "小麦": ["小麦", "麸质", "面筋"],
    "大豆": ["大豆", "黄豆", "豆腐"],
    "坚果": ["坚果", "花生", "杏仁", "核桃", "腰果"],
}
ALLERGEN_ALIASES.update(ext.ALLERGEN_ALIASES_EXT)

DEFAULT_STATE: Dict = {
    "allergens": ["花生"],
    "preferences": [],
    "monthly_budget": 800,
    "height": 170.0,
    "weight": 60.0,
    "age": 20,
    "gender": "女",
    "activity_level": "中等",
    "goal": "维持",
    "schedule": {day: [] for day in WEEKDAYS},
    "meals_log": [],
    "expenses": [],
    "allergy_events": [],
    "feedback": [],
    "chat": [],
    "selected_day": "周一",
}


@lru_cache(maxsize=1)
def get_services() -> Dict:
    """单例加载所有真实服务，避免每次交互重建数据库索引。"""
    db = NutritionDatabase()
    return {
        "db": db,
        "nutrition": NutritionService(db),
        "allergy": AllergyChecker(db),
        "planner": MealPlanner(db),
        "budget": BudgetService(db),
        "recommender": FoodRecommender(db),
        "health": HealthCalculator(),
        "report": ReportGenerator(),
    }


# ==================== 本地数据持久化 ====================
def load_state() -> Dict:
    """读取用户数据，缺失字段用默认值补齐。"""
    state = json.loads(json.dumps(DEFAULT_STATE))  # 深拷贝
    if DATA_FILE.exists():
        try:
            with open(DATA_FILE, "r", encoding="utf-8") as f:
                saved = json.load(f)
            for key, value in saved.items():
                if key == "schedule" and isinstance(value, dict):
                    for day in WEEKDAYS:
                        if day in value:
                            state["schedule"][day] = value[day]
                else:
                    state[key] = value
        except (OSError, ValueError):
            pass
    return state


def save_state(state: Dict) -> None:
    """保存用户数据到 UI/user_data.json。"""
    try:
        with open(DATA_FILE, "w", encoding="utf-8") as f:
            json.dump(state, f, ensure_ascii=False, indent=2)
    except OSError:
        pass


def reset_data_file() -> None:
    if DATA_FILE.exists():
        try:
            DATA_FILE.unlink()
        except OSError:
            pass


# ==================== 菜品与价格工具 ====================
def avg_price(item: FoodItem) -> float:
    try:
        parts = item.price_range.split("-")
        return round((float(parts[0]) + float(parts[1])) / 2, 1)
    except (ValueError, IndexError, AttributeError):
        return 3.0


def price_text(item: FoodItem) -> str:
    try:
        parts = item.price_range.split("-")
        low = str(int(float(parts[0])))
        high = str(int(float(parts[1])))
        return f"{low}-{high}元"
    except (ValueError, IndexError, AttributeError):
        return "价格待询"


def find_foods(keyword: str, top_k: int = 6) -> List[FoodItem]:
    """在真实菜品库中查找菜品（精确优先，其次模糊）。"""
    keyword = (keyword or "").strip()
    if not keyword:
        return []
    services = get_services()
    exact = services["db"].exact_match(keyword)
    if exact:
        return [exact]
    scored = []
    for item in FOOD_DATABASE:
        score = 0.0
        if keyword in item["name"]:
            score = 50 + len(keyword) * 2
        elif item["name"] in keyword and len(item["name"]) >= 2:
            score = 35
        else:
            common = sum(1 for ch in keyword if ch in item["name"])
            if common >= 2:
                score = common * 3
        if score > 0:
            if item.get("risk_tags"):
                score -= 2
            scored.append((score, item))
    scored.sort(key=lambda x: x[0], reverse=True)
    # 存在高相关命中时，去掉仅靠单字巧合匹配的结果
    if scored and scored[0][0] >= 50:
        scored = [x for x in scored if x[0] >= scored[0][0] - 5]
    return [FoodItem(**item) for _, item in scored[:top_k]]


def food_to_dict(item: FoodItem) -> Dict:
    return {
        "name": item.name,
        "category": item.category,
        "serving_size": item.serving_size,
        "calories": item.calories,
        "protein": item.protein,
        "fat": item.fat,
        "carbs": item.carbs,
        "fiber": item.fiber,
        "sodium": item.sodium,
        "allergens": list(item.allergens),
        "risk_tags": list(item.risk_tags),
        "price_range": price_text(item),
        "avg_price": avg_price(item),
        "score": item.health_score(),
        "tags": list(item.tags),
    }


def get_all_foods() -> List[FoodItem]:
    return [FoodItem(**item) for item in FOOD_DATABASE]


# ==================== 过敏与偏好判定 ====================
def _expand_allergen(name: str) -> List[str]:
    return ALLERGEN_ALIASES.get(name, [name])


def check_dish(item: FoodItem, allergens: List[str], preferences: List[str]) -> Dict:
    """按用户过敏原与饮食偏好判断单道菜的风险等级。"""
    expanded: List[str] = []
    for a in allergens:
        expanded.extend(_expand_allergen(a))

    matched = []
    for a in expanded:
        if a in item.allergens or a in item.name:
            matched.append(a)
    matched = list(dict.fromkeys(matched))

    pref_issues = []
    for pref in preferences or []:
        if pref == "素食" and item.category == "荤菜":
            pref_issues.append("不符合素食")
        elif pref == "清真" and ("猪肉" in item.name or "猪" in item.name):
            pref_issues.append("非清真菜品")
        elif pref == "低糖" and "高糖" in item.risk_tags:
            pref_issues.append("高糖")
        elif pref == "低脂" and "高油" in item.risk_tags:
            pref_issues.append("高油")
        elif pref == "低盐" and "高盐" in item.risk_tags:
            pref_issues.append("高盐")

    if matched:
        level = "高"
        advice = f"含 {', '.join(matched)}，强烈建议避开"
    elif pref_issues:
        level = "中"
        advice = f"与偏好冲突：{', '.join(pref_issues)}，建议谨慎选择"
    else:
        level = "安全"
        advice = "未发现与你的过敏原/偏好冲突"
    return {"level": level, "matched": matched, "pref_issues": pref_issues, "advice": advice}


def safe_alternatives(item: FoodItem, allergens: List[str], preferences: List[str], top_k: int = 3) -> List[FoodItem]:
    """同类、同价位、无冲突的安全替代品。"""
    expanded = []
    for a in allergens:
        expanded.extend(_expand_allergen(a))
    candidates = []
    for raw in FOOD_DATABASE:
        if raw["name"] == item.name or raw["category"] != item.category:
            continue
        candidate = FoodItem(**raw)
        if check_dish(candidate, allergens, preferences)["level"] != "安全":
            continue
        price_diff = abs(avg_price(candidate) - avg_price(item))
        candidates.append((price_diff, -candidate.health_score(), candidate))
    candidates.sort(key=lambda x: (x[0], x[1]))
    return [c[2] for c in candidates[:top_k]]


# ==================== 日志与统计 ====================
def today_str() -> str:
    return date.today().isoformat()


def log_meal(state: Dict, meal_type: str, items: List[Dict], note: str = "") -> None:
    state.setdefault("meals_log", []).append({
        "date": today_str(),
        "time": datetime.now().strftime("%H:%M"),
        "meal_type": meal_type,
        "items": items,
        "total_calories": sum(i.get("calories", 0) for i in items),
        "total_cost": round(sum(i.get("avg_price", 0) for i in items), 1),
        "note": note,
    })


def add_expense(state: Dict, name: str, amount: float, meal: str, when: Optional[str] = None) -> None:
    state.setdefault("expenses", []).append({
        "date": when or today_str(),
        "name": name,
        "amount": round(float(amount), 1),
        "meal": meal,
    })


def filter_by_period(records: List[Dict], period: str, date_key: str = "date") -> List[Dict]:
    today = date.today()
    if period == "今天":
        return [r for r in records if _parse_date(r.get(date_key, "")) == today]
    if period == "最近7天":
        start = today - timedelta(days=6)
        return [r for r in records if _parse_date(r.get(date_key, "")) >= start]
    if period == "本月":
        return [r for r in records if _parse_date(r.get(date_key, "")).strftime("%Y-%m") == today.strftime("%Y-%m")]
    return list(records)


def _parse_date(value: str) -> date:
    try:
        return datetime.strptime(value, "%Y-%m-%d").date()
    except (ValueError, TypeError):
        return date.today()


def budget_stats(state: Dict) -> Dict:
    budget = float(state.get("monthly_budget", 800))
    expenses = filter_by_period(state.get("expenses", []), "本月")
    spent = round(sum(e.get("amount", 0) for e in expenses), 1)
    today = date.today()
    days_total = 30
    days_passed = min(today.day, days_total)
    days_left = max(1, days_total - days_passed)
    remaining = round(budget - spent, 1)
    progress = round(spent / budget * 100, 1) if budget else 0.0
    return {
        "budget": budget,
        "spent": spent,
        "remaining": remaining,
        "progress": progress,
        "days_passed": days_passed,
        "days_left": days_left,
        "daily_avg": round(spent / max(days_passed, 1), 1),
        "daily_remaining": round(max(remaining, 0) / days_left, 1),
        "records": sorted(expenses, key=lambda r: r.get("date", ""), reverse=True),
    }


def build_courses(periods: List[str]) -> List[Dict]:
    courses = []
    for period in periods or []:
        start, end = PERIOD_TIMES.get(period, ("08:00", "09:40"))
        courses.append({"name": period, "start": start, "end": end})
    return courses


def meal_items_to_dicts(items: List[Dict]) -> List[Dict]:
    """MealPlanner 输出的菜品字典补齐价格均值字段。"""
    result = []
    for item in items:
        row = dict(item)
        price = row.get("price_range", "0-0")
        try:
            parts = str(price).split("-")
            row["avg_price"] = round((float(parts[0]) + float(parts[1])) / 2, 1)
        except (ValueError, IndexError):
            row["avg_price"] = 3.0
        result.append(row)
    return result


# ==================== 本地对话引擎 ====================
def _format_food(food: FoodItem) -> str:
    risk = "、".join(food.risk_tags) if food.risk_tags else "无"
    allergen = "、".join(food.allergens) if food.allergens else "无已知过敏原"
    return (
        f"【{food.name}】（{food.category}，每份 {food.serving_size}g · 约 {price_text(food)}）\n"
        f"热量 {food.calories} kcal ｜ 蛋白质 {food.protein}g ｜ 脂肪 {food.fat}g ｜ "
        f"碳水 {food.carbs}g ｜ 膳食纤维 {food.fiber}g ｜ 钠 {food.sodium}mg\n"
        f"健康评分 {food.health_score()}/100 ｜ 风险标签：{risk} ｜ 过敏原：{allergen}"
    )


def local_answer(text: str, state: Dict) -> str:
    """不依赖大模型的本地规则应答，覆盖食堂膳食的五大高频意图。"""
    text = (text or "").strip()
    if not text:
        return "请告诉我你的问题，比如：炸鸡腿热量多少？"

    allergens = state.get("allergens", [])
    preferences = state.get("preferences", [])
    services = get_services()

    # 1. 过敏/忌口
    if any(k in text for k in ["过敏", "忌口", "不能吃", "能吃吗", "安全吗", "雷"]):
        foods = find_foods(text, top_k=1)
        if not foods:
            return "你想确认哪道菜是否安全？请告诉我具体菜名，例如：我对花生过敏，宫保鸡丁能吃吗？"
        food = foods[0]
        result = check_dish(food, allergens, preferences)
        lines = [f"【过敏避雷检测】{food.name}", ""]
        if result["level"] == "高":
            lines.append(f"🚨 高风险：{result['advice']}")
        elif result["level"] == "中":
            lines.append(f"⚠️ 需注意：{result['advice']}")
        else:
            lines.append("✅ 安全：未发现与你的过敏原/偏好冲突。")
        lines.append(f"该菜过敏原：{'、'.join(food.allergens) if food.allergens else '无已知过敏原'}")
        lines.append(f"你的过敏原：{'、'.join(allergens) if allergens else '未设置'}")
        alternatives = safe_alternatives(food, allergens, preferences, top_k=3)
        if alternatives:
            lines.append("")
            lines.append("✅ 可替代菜品：" + "、".join(a.name for a in alternatives))
        lines.append("")
        lines.append("温馨提示：食堂菜品可能存在交叉配料，点单时请再向工作人员确认。")
        return "\n".join(lines)

    # 2. 预算
    if any(k in text for k in ["预算", "还剩", "花了", "支出", "生活费"]):
        stats = budget_stats(state)
        warning = "预算已超支，建议暂停非必要加餐。" if stats["remaining"] < 0 else (
            "接近预算上限，建议控制在日均 20 元以内。" if stats["progress"] >= 80 else "预算执行健康，继续保持。"
        )
        return (
            f"【预算执行状态】\n月度预算 ¥{stats['budget']:.0f} ｜ 已支出 ¥{stats['spent']:.1f} "
            f"（{stats['progress']}%）｜ 剩余 ¥{stats['remaining']:.1f}\n"
            f"本月剩余 {stats['days_left']} 天，日均可用 ¥{stats['daily_remaining']:.1f}；"
            f"当前日均支出 ¥{stats['daily_avg']:.1f}。\n💡 {warning}"
        )

    # 3. 三餐规划
    if any(k in text for k in ["规划", "三餐", "课表", "安排", "早饭", "午饭", "晚饭"]):
        day = state.get("selected_day", "周一")
        target = services["health"].daily_calorie_target(
            float(state["height"]), float(state["weight"]), int(state["age"]),
            state["gender"], state["activity_level"], state["goal"]
        )["daily_target"]
        plan = services["planner"].plan_single_day(
            day_name=day,
            courses=build_courses(state["schedule"].get(day, [])),
            exclude_allergens=allergens,
            target_calories=max(1200, min(2400, target)),
        )
        lines = [f"【{day}三餐规划 · 已结合课表与过敏原】", ""]
        for slot in plan.meals:
            names = " + ".join(i["name"] for i in slot.items)
            lines.append(f"{slot.meal_type} {slot.start_time}-{slot.end_time}：{names}（约 {slot.total_calories} kcal）")
        lines.append("")
        lines.append(f"全天约 {plan.total_calories} kcal，预计 ¥{plan.total_cost}。")
        lines.extend(plan.notes[:2])
        return "\n".join(lines)

    # 4. 营养查询
    if any(k in text for k in ["热量", "营养", "大卡", "卡路里", "成分", "脂肪", "蛋白质"]):
        foods = find_foods(text, top_k=3)
        if not foods:
            return "没有在食堂菜品库中找到这道菜。换个菜名试试，比如：炸鸡腿、番茄炒蛋、杂粮饭。"
        lines = ["【营养查询 · 数值为估算，仅供参考】", ""]
        lines.extend(_format_food(f) for f in foods)
        if len(foods) == 1 and foods[0].calories > 400:
            lines.append("💡 能量较高，建议搭配一份绿叶蔬菜，主食适量。")
        return "\n\n".join(lines)

    # 5. 菜品推荐
    if any(k in text for k in ["推荐", "吃什么", "建议", "搭配"]):
        pool = [FoodItem(**item) for item in FOOD_DATABASE]
        pool = [f for f in pool if check_dish(f, allergens, preferences)["level"] != "高"]
        if "高蛋白" in text:
            pool.sort(key=lambda f: -f.protein)
        elif "低脂" in text or "减脂" in text:
            pool.sort(key=lambda f: (len(f.risk_tags), f.fat))
        elif "素" in text:
            pool = [f for f in pool if f.category == "素菜"]
            pool.sort(key=lambda f: -f.health_score())
        else:
            pool.sort(key=lambda f: (-("推荐" in f.tags), -f.health_score()))
        if not pool:
            return "当前条件下没有合适的菜品，试着放宽过敏原或偏好设置。"
        lines = ["【今日推荐 · 已过滤你的过敏原】", ""]
        for i, food in enumerate(pool[:5], 1):
            lines.append(f"{i}. {food.name}｜{food.calories} kcal｜蛋白 {food.protein}g｜约 {price_text(food)}｜评分 {food.health_score()}")
        return "\n".join(lines)

    return (
        "我只负责高校食堂膳食相关的问题哦～ 你可以问我：\n"
        "· 某道菜的热量与营养\n· 某种过敏原能不能吃\n· 结合课表规划三餐\n"
        "· 预算还剩多少\n· 推荐几道健康菜品"
    )


# ==================== 报告文本 ====================
def build_report_text(state: Dict, period: str = "本月") -> str:
    meals = filter_by_period(state.get("meals_log", []), period)
    expenses = filter_by_period(state.get("expenses", []), period)
    services = get_services()
    stats = budget_stats(state)

    total_cal = sum(m.get("total_calories", 0) for m in meals)
    total_cost = sum(m.get("total_cost", 0) for m in meals)
    days = len({m.get("date") for m in meals})
    if meals:
        avg_cal = round(total_cal / max(days, 1))
        protein = round(sum(i.get("protein", 0) for m in meals for i in m.get("items", [])) / max(days, 1), 1)
        fat = round(sum(i.get("fat", 0) for m in meals for i in m.get("items", [])) / max(days, 1), 1)
        carbs = round(sum(i.get("carbs", 0) for m in meals for i in m.get("items", [])) / max(days, 1), 1)
    else:
        avg_cal = protein = fat = carbs = 0

    lines = [
        "=" * 56,
        f"食安小厨 · 膳食报告（{period}）",
        "=" * 56,
        f"生成时间：{datetime.now().strftime('%Y-%m-%d %H:%M')}",
        f"记录天数：{days} 天 ｜ 饮食记录：{len(meals)} 条",
        "",
        "【营养摄入】",
        f"平均每日热量：{avg_cal} kcal（参考 1800-2400 kcal）",
        f"平均每日蛋白质：{protein} g（参考 65-85 g）",
        f"平均每日脂肪：{fat} g（参考 50-70 g）",
        f"平均每日碳水：{carbs} g（参考 200-300 g）",
        "",
        "【预算执行】",
        f"本月预算 ¥{stats['budget']:.0f} ｜ 已支出 ¥{sum(e.get('amount', 0) for e in expenses):.1f} "
        f"｜ 剩余 ¥{stats['remaining']:.1f}",
        "",
        "【过敏风险】",
    ]
    allergy_events = filter_by_period(state.get("allergy_events", []), period)
    if allergy_events:
        for event in allergy_events[-5:]:
            lines.append(f"- {event.get('date')}｜{event.get('dish')}｜{'、'.join(event.get('allergens', []))}")
    else:
        lines.append("- 本周期未记录到过敏风险")

    health = services["health"].full_health_report(
        float(state["height"]), float(state["weight"]), int(state["age"]),
        state["gender"], state["activity_level"], state["goal"]
    )
    lines.extend([
        "",
        "【个性化指标】",
        f"BMI：{health['bmi']}（{health['bmi_category']}）｜ 每日建议热量：{health['daily_target_kcal']} kcal",
        f"建议蛋白质 {health['protein_g']}g ｜ 脂肪 {health['fat_g']}g ｜ 碳水 {health['carbs_g']}g ｜ 饮水 {health['water_ml']}ml",
        "",
        "【健康建议】",
    ])
    suggestions = []
    if meals:
        if protein < 65:
            suggestions.append("蛋白质摄入偏低，建议增加鸡蛋、豆制品、鱼虾或瘦肉。")
        if fat > 70:
            suggestions.append("脂肪摄入偏高，建议减少油炸与肥肉类菜品。")
        if avg_cal > 2400:
            suggestions.append("热量偏高，建议控制主食份量并增加蔬菜。")
        elif 0 < avg_cal < 1500:
            suggestions.append("热量偏低，建议适当加餐，避免能量不足。")
    if stats["remaining"] < 0:
        suggestions.append("本月预算已超支，建议优先选择食堂特价组合。")
    if not suggestions:
        suggestions.append("当前记录显示饮食结构较为均衡，继续保持。")
    for i, tip in enumerate(suggestions, 1):
        lines.append(f"{i}. {tip}")
    lines.append("")
    lines.append("说明：营养数值基于食堂常见份量估算，仅供参考；如有疾病或特殊体质请咨询校医院。")
    lines.append("=" * 56)
    return "\n".join(lines)


# ==================== 四维加权推荐（计划书 2.2 节） ====================
def recommend_foods(state: Dict, cal_target: int = 550, nutrition_pref: str = "综合均衡",
                    price_max: float = 12.0, top_k: int = 9) -> List[Dict]:
    """营养需求 / 饮食偏好 / 过敏忌口 / 预算范围各 25% 加权评分，含去重机制。"""
    def _pref_score(item: FoodItem) -> float:
        if nutrition_pref == "高蛋白":
            specific = min(item.protein / 40.0, 1.0)
        elif nutrition_pref == "低脂":
            specific = max(0.0, 1.0 - item.fat / 30.0)
        elif nutrition_pref == "高纤维":
            specific = min(item.fiber / 6.0, 1.0)
        elif nutrition_pref == "低钠":
            specific = max(0.0, 1.0 - item.sodium / 800.0)
        else:
            return item.health_score() / 100.0
        return 0.75 * specific + 0.25 * item.health_score() / 100.0

    allergens = state.get("allergens", [])
    preferences = state.get("preferences", [])
    seen = set()
    scored = []
    for food in get_all_foods():
        if food.name in seen:
            continue
        seen.add(food.name)
        risk = check_dish(food, allergens, preferences)
        if risk["level"] == "高":
            continue

        cal_fit = max(0.0, 1.0 - abs(food.calories - cal_target) / max(cal_target, 1))
        nutrition_score = 0.6 * cal_fit + 0.4 * _pref_score(food)
        pref_score = 1.0 if risk["level"] == "安全" else 0.5
        allergy_score = 0.0 if risk["matched"] else 1.0
        price = avg_price(food)
        budget_score = 1.0 if price <= price_max else max(0.0, 1.0 - (price - price_max) / max(price_max, 1.0))

        total = 0.25 * (nutrition_score + pref_score + allergy_score + budget_score)
        scored.append({"food": food, "score": round(total * 100, 1), "risk": risk})

    scored.sort(key=lambda x: (-x["score"], x["food"].name))
    return scored[:top_k]


# ==================== 反馈与使用统计 ====================
def add_feedback(state: Dict, category: str, content: str, rating: int = 5) -> None:
    state.setdefault("feedback", []).append({
        "date": datetime.now().strftime("%Y-%m-%d %H:%M"),
        "category": category,
        "content": content,
        "rating": rating,
    })


def get_usage_stats(state: Dict) -> Dict:
    """从本地使用日志生成统计信息。"""
    from collections import Counter

    meals = state.get("meals_log", [])
    expenses = state.get("expenses", [])
    chat = state.get("chat", [])
    dates = [m.get("date") for m in meals] + [e.get("date") for e in expenses]
    dates = [d for d in dates if d]
    top_foods = Counter(
        item.get("name", "") for m in meals for item in m.get("items", [])
        if item.get("name")
    )
    return {
        "food_count": len(FOOD_DATABASE),
        "allergen_count": len(ALLERGEN_OPTIONS),
        "chat_rounds": len(chat) // 2,
        "meal_records": len(meals),
        "expense_records": len(expenses),
        "allergy_events": len(state.get("allergy_events", [])),
        "feedback_count": len(state.get("feedback", [])),
        "active_days": len(set(dates)),
        "top_foods": top_foods.most_common(5),
        "first_date": min(dates) if dates else "暂无记录",
        "last_date": max(dates) if dates else "暂无记录",
    }


def get_system_info() -> Dict:
    return {
        "name": "食安小厨——高校食堂膳食智能助手",
        "version": "V2.1 · 全功能版",
        "food_count": len(FOOD_DATABASE),
        "allergen_count": len(ALLERGEN_OPTIONS),
        "allergen_db_tags": len(get_services()["db"].get_all_allergens()),
        "categories": get_services()["db"].get_all_categories(),
        "services": [
            "智能对话中心 FoodSafetyAgent", "营养查询 NutritionService",
            "三餐规划 MealPlanner", "过敏避雷 AllergyChecker",
            "预算管控 BudgetService", "智能推荐 FoodRecommender",
            "膳食报告 ReportGenerator",
        ],
        "data_files": {
            "用户数据": str(DATA_FILE),
            "内置扩展菜品": str(ext.EXTRA_FOODS_FILE),
            "导入菜品": str(ext.USER_FOODS_FILE),
        },
        "architecture": [
            "数据层：菜品营养库与膳食模板", "工具层：健康计算 / 验证 / 记忆",
            "服务层：六大业务服务独立封装", "智能体层：FoodSafetyAgent 工具调度",
            "界面层：Streamlit Web 交互界面",
        ],
    }


# ==================== Ollama 可用性检测 ====================
def ollama_status() -> Dict:
    """检测本地 Ollama 与 langchain 依赖是否可用。"""
    env_file = CORE_DIR / ".env"
    model = "qwen2.5:7b-instruct-q4_K_M"
    if env_file.exists():
        for line in env_file.read_text(encoding="utf-8").splitlines():
            if line.startswith("LLM_MODEL="):
                model = line.split("=", 1)[1].strip()
    import urllib.request
    reachable = False
    try:
        urllib.request.urlopen("http://localhost:11434", timeout=1)
        reachable = True
    except Exception:
        pass
    try:
        import langchain_openai  # noqa: F401
        langchain_ok = True
    except ImportError:
        langchain_ok = False
    return {"reachable": reachable, "langchain": langchain_ok, "model": model, "ready": reachable and langchain_ok}


def build_llm_agent():
    """仅在依赖与 Ollama 均就绪时创建真实 Agent。"""
    if not ollama_status()["ready"]:
        return None
    try:
        from src.agents.agent import FoodSafetyAgent
        return FoodSafetyAgent()
    except Exception:
        return None
