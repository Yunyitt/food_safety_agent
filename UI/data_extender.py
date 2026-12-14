"""
食安小厨 · 数据扩展与导入层

职责：
1. 在运行时就地扩展 code-Ollama 的 FOOD_DATABASE（131 -> 170+），
   使营养查询、三餐规划、预算搭配、推荐、报告全部看到同一份数据。
2. 提供 30+ 种过敏原识别体系与别名映射。
3. 读取用户通过「菜品管理」页导入的菜品（user_foods.json）。

本模块只写入 UI 目录内的文件，不修改 code-Ollama 源码。
"""
from __future__ import annotations

import json
from pathlib import Path
from typing import Dict, List

UI_DIR = Path(__file__).resolve().parent
EXTRA_FOODS_FILE = UI_DIR / "extra_foods.json"
USER_FOODS_FILE = UI_DIR / "user_foods.json"

# 计划书承诺 30+ 种常见过敏原识别能力
ALLERGEN_LIBRARY: List[str] = [
    "花生", "坚果", "杏仁", "腰果", "核桃", "开心果", "芝麻",
    "海鲜", "虾", "蟹", "贝类", "鱼", "鱿鱼", "章鱼",
    "鸡蛋", "牛奶", "乳制品", "乳糖",
    "小麦", "麸质", "大豆", "黄豆", "豆腐", "燕麦", "荞麦",
    "玉米", "芒果", "猕猴桃", "菠萝", "草莓", "香蕉", "苹果",
    "葡萄", "桃", "蜂蜜", "花粉", "尘螨", "酒精", "味精",
    "食用色素", "亚硫酸盐",
]

# 用户口语说法 -> 数据库标签的扩展映射
ALLERGEN_ALIASES_EXT: Dict[str, List[str]] = {
    "乳糖": ["乳糖", "乳制品", "牛奶"],
    "乳制品": ["乳制品", "牛奶", "乳糖"],
    "牛奶": ["牛奶", "乳制品", "乳糖"],
    "麸质": ["麸质", "小麦", "面筋"],
    "小麦": ["小麦", "麸质", "面筋"],
    "黄豆": ["大豆", "黄豆", "豆腐"],
    "豆腐": ["大豆", "豆腐", "黄豆"],
    "大豆": ["大豆", "黄豆", "豆腐"],
    "荞麦": ["荞麦", "小麦"],
    "燕麦": ["燕麦", "麸质"],
    "杏仁": ["杏仁", "坚果"],
    "腰果": ["腰果", "坚果"],
    "核桃": ["核桃", "坚果"],
    "开心果": ["开心果", "坚果"],
    "坚果": ["坚果", "花生", "杏仁", "核桃", "腰果"],
    "鱿鱼": ["鱿鱼", "海鲜"],
    "章鱼": ["章鱼", "海鲜"],
    "贝类": ["贝类", "海鲜"],
    "蟹": ["蟹", "海鲜"],
    "虾": ["虾", "海鲜"],
    "鱼": ["鱼", "海鲜"],
    "海鲜": ["海鲜", "虾", "蟹", "鱼", "贝类", "章鱼", "鱿鱼"],
    "花粉": ["花粉"],
    "尘螨": ["尘螨"],
    "酒精": ["酒精", "料酒", "黄酒"],
    "味精": ["味精", "鸡精"],
    "食用色素": ["食用色素"],
    "亚硫酸盐": ["亚硫酸盐"],
}

# 菜品导入模板字段
IMPORT_FIELDS = [
    "name", "category", "serving_size", "calories", "protein", "fat",
    "carbs", "fiber", "sodium", "allergens", "risk_tags", "price_range", "tags",
]
CATEGORIES = ["主食", "荤菜", "素菜", "汤品", "小吃", "饮品", "水果"]


def _read_json(path: Path) -> list:
    if not path.exists():
        return []
    try:
        with open(path, "r", encoding="utf-8") as f:
            data = json.load(f)
        return data if isinstance(data, list) else []
    except (OSError, ValueError):
        return []


def load_extra_foods() -> list:
    """加载内置扩展菜品（extra_foods.json）。"""
    return _read_json(EXTRA_FOODS_FILE)


def load_user_foods() -> list:
    """加载用户导入的菜品（user_foods.json）。"""
    return _read_json(USER_FOODS_FILE)


def save_user_foods(foods: list) -> None:
    with open(USER_FOODS_FILE, "w", encoding="utf-8") as f:
        json.dump(foods, f, ensure_ascii=False, indent=2)


def normalize_food(raw: Dict) -> Dict:
    """把导入的一行数据规范化为 FoodItem 可直接构造的字典。"""
    def _num(key, default=0, cast=float):
        try:
            return cast(raw.get(key, default))
        except (TypeError, ValueError):
            return default

    def _list(key):
        value = raw.get(key, "")
        if isinstance(value, list):
            return [str(v).strip() for v in value if str(v).strip()]
        return [s.strip() for s in str(value).replace("，", ",").split(",") if s.strip()]

    category = str(raw.get("category", "素菜")).strip() or "素菜"
    if category not in CATEGORIES:
        category = "素菜"
    return {
        "name": str(raw.get("name", "")).strip(),
        "category": category,
        "serving_size": int(_num("serving_size", 150, float)),
        "calories": int(_num("calories", 200, float)),
        "protein": _num("protein", 0.0),
        "fat": _num("fat", 0.0),
        "carbs": _num("carbs", 0.0),
        "fiber": _num("fiber", 0.0),
        "sodium": int(_num("sodium", 0, float)),
        "allergens": _list("allergens"),
        "risk_tags": _list("risk_tags"),
        "price_range": str(raw.get("price_range", "3.0-5.0")).strip() or "3.0-5.0",
        "tags": _list("tags") or ["导入菜品"],
    }


def extend_runtime_database() -> int:
    """就地扩展 nutrition_db.FOOD_DATABASE，返回本次新增数量。

    就地扩展（append）而非重新绑定，是为了让已经从该模块 import 的
    ui_core、NutritionDatabase 及各业务服务共享同一份数据。
    """
    from src.data import nutrition_db as nd  # noqa: WPS433

    existing = {item["name"] for item in nd.FOOD_DATABASE}
    added = 0
    for raw in load_extra_foods() + load_user_foods():
        item = normalize_food(raw)
        if not item["name"] or item["name"] in existing:
            continue
        nd.FOOD_DATABASE.append(item)
        existing.add(item["name"])
        added += 1
    return added


def refresh_user_foods(new_foods: list) -> int:
    """写入用户导入菜品并即时合并进运行时数据库，返回新增数量。"""
    old = load_user_foods()
    names = {normalize_food(f)["name"] for f in old}
    added = 0
    for raw in new_foods:
        item = normalize_food(raw)
        if not item["name"] or item["name"] in names:
            continue
        old.append(item)
        names.add(item["name"])
        added += 1
    save_user_foods(old)
    extend_runtime_database()
    return added


def delete_user_food(name: str) -> bool:
    """删除用户导入的菜品；同步从运行时数据库移除。"""
    foods = load_user_foods()
    kept = [f for f in foods if normalize_food(f)["name"] != name]
    if len(kept) == len(foods):
        return False
    save_user_foods(kept)
    from src.data import nutrition_db as nd  # noqa: WPS433
    nd.FOOD_DATABASE[:] = [f for f in nd.FOOD_DATABASE if f["name"] != name]
    return True


def template_csv() -> str:
    """返回可直接下载的 CSV 模板内容。"""
    header = ",".join(IMPORT_FIELDS)
    sample = (
        "测试菜品,素菜,150,180,6.0,8.0,20.0,2.5,150,小麦|鸡蛋,高油,3.0-5.0,导入菜品|推荐"
    )
    return f"{header}\n{sample}\n"
