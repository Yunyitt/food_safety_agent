import re
from typing import Optional, List
from ..utils.exceptions import InvalidInputError


class InputValidator:
    """
    用户输入校验器
    对智能体接收到的各类用户输入进行合法性检查，
    防止无效或恶意输入影响系统运行
    """

    MAX_INPUT_LENGTH = 2000
    MIN_INPUT_LENGTH = 1

    FORBIDDEN_PATTERNS = [
        re.compile(r"<script[^>]*>.*?</script>", re.IGNORECASE | re.DOTALL),
        re.compile(r"javascript:", re.IGNORECASE),
        re.compile(r"\\x[0-9a-fA-F]{2}"),
        re.compile(r"[\x00-\x08\x0b\x0c\x0e-\x1f\x7f]"),
    ]

    SQL_INJECTION_PATTERNS = [
        re.compile(r"(\b(SELECT|INSERT|UPDATE|DELETE|DROP|CREATE|ALTER|EXEC|UNION)\b)", re.IGNORECASE),
        re.compile(r"(--|;|\/\*|\*\/)"),
    ]

    def validate_text(self, text: Optional[str], field_name: str = "输入") -> str:
        if text is None:
            raise InvalidInputError(f"{field_name}不能为空")
        text = text.strip()
        if len(text) < self.MIN_INPUT_LENGTH:
            raise InvalidInputError(f"{field_name}内容过短，请输入有效内容")
        if len(text) > self.MAX_INPUT_LENGTH:
            raise InvalidInputError(f"{field_name}内容过长（{len(text)}字符），最大支持 {self.MAX_INPUT_LENGTH} 字符")
        for pattern in self.FORBIDDEN_PATTERNS:
            if pattern.search(text):
                raise InvalidInputError(f"{field_name}包含非法字符或标签")
        for pattern in self.SQL_INJECTION_PATTERNS:
            if pattern.search(text):
                raise InvalidInputError(f"{field_name}包含疑似注入攻击内容")
        return text

    def validate_budget(self, budget: float, period: str = "周") -> float:
        if not isinstance(budget, (int, float)):
            raise InvalidInputError("预算必须是数字")
        if budget <= 0:
            raise InvalidInputError("预算必须大于 0")
        budget_limits = {
            "日": (3.0, 200.0),
            "周": (20.0, 1500.0),
            "月": (80.0, 6000.0),
        }
        if period in budget_limits:
            low, high = budget_limits[period]
            if budget < low:
                raise InvalidInputError(f"{period}预算 {budget} 元过低，建议不低于 {low} 元")
            if budget > high:
                raise InvalidInputError(f"{period}预算 {budget} 元过高，建议不超过 {high} 元")
        return float(budget)

    def validate_meal_time(self, time_str: str) -> str:
        time_str = time_str.strip()
        pattern = re.compile(r"^([01]?\d|2[0-3]):[0-5]\d$")
        if not pattern.match(time_str):
            raise InvalidInputError(f"时间格式错误：'{time_str}'，正确格式为 HH:MM（如 08:30）")
        return time_str

    def validate_allergens(self, allergens: Optional[List[str]]) -> List[str]:
        if not allergens:
            return []
        known_allergens = {
            "花生", "花生酱", "坚果", "杏仁", "核桃", "腰果",
            "牛奶", "乳制品", "乳糖",
            "鸡蛋", "鸭蛋", "鹅蛋", "蛋黄",
            "海鲜", "虾", "蟹", "贝类", "鱿鱼", "章鱼",
            "鱼", "三文鱼", "金枪鱼",
            "小麦", "面筋", "麸质",
            "大豆", "黄豆", "豆腐",
            "芝麻", "芒果", "菠萝", "猕猴桃",
        }
        validated = []
        for a in allergens:
            a_clean = self.validate_text(str(a), "过敏原")
            for known in known_allergens:
                if known in a_clean or a_clean in known:
                    validated.append(known)
                    break
            else:
                validated.append(a_clean)
        return list(set(validated))

    def validate_course_schedule(self, schedule: dict) -> dict:
        if not isinstance(schedule, dict):
            raise InvalidInputError("课表数据格式错误，应为字典类型")
        valid_days = {"周一", "周二", "周三", "周四", "周五", "周六", "周日"}
        valid_days_en = {"monday", "tuesday", "wednesday", "thursday", "friday", "saturday", "sunday"}
        validated = {}
        for day, courses in schedule.items():
            day_cn = None
            if day in valid_days:
                day_cn = day
            elif day.lower() in valid_days_en:
                mapping = {
                    "monday": "周一", "tuesday": "周二", "wednesday": "周三",
                    "thursday": "周四", "friday": "周五", "saturday": "周六", "sunday": "周日"
                }
                day_cn = mapping[day.lower()]
            if day_cn is None:
                raise InvalidInputError(f"无效的星期标识：'{day}'")
            if not isinstance(courses, list):
                raise InvalidInputError(f"星期 '{day_cn}' 的课程数据应为列表")
            validated[day_cn] = []
            for course in courses:
                if isinstance(course, dict):
                    validated[day_cn].append({
                        "name": self.validate_text(course.get("name", ""), "课程名"),
                        "start": self.validate_meal_time(course.get("start", "00:00")),
                        "end": self.validate_meal_time(course.get("end", "00:00")),
                        "location": course.get("location", ""),
                    })
                elif isinstance(course, str):
                    validated[day_cn].append(self.validate_text(course, "课程"))
        return validated

    def sanitize_output(self, text: str) -> str:
        if not text:
            return ""
        text = text.replace("<", "＜").replace(">", "＞")
        text = text.replace("&", "＆")
        text = re.sub(r"[\x00-\x08\x0b\x0c\x0e-\x1f\x7f]", "", text)
        return text