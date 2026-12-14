class FoodSafetyAgentError(Exception):
    """食安小厨智能体基础异常类"""
    def __init__(self, message: str, code: str = "UNKNOWN_ERROR"):
        self.message = message
        self.code = code
        super().__init__(f"[{code}] {message}")


class ConfigError(FoodSafetyAgentError):
    """配置文件相关异常"""
    def __init__(self, message: str):
        super().__init__(message, code="CONFIG_ERROR")


class APIKeyError(FoodSafetyAgentError):
    """API Key 配置异常 (Ollama 模式下通常不需要)"""
    def __init__(self, message: str = "未检测到有效的 API Key（Ollama 本地模型通常不需要 API Key）"):
        super().__init__(message, code="API_KEY_ERROR")


class ModelNotFoundError(FoodSafetyAgentError):
    """模型不存在或未拉取异常"""
    def __init__(self, model_name: str):
        super().__init__(
            f"模型 '{model_name}' 不存在，请先使用 ollama pull 拉取模型",
            code="MODEL_NOT_FOUND"
        )


class NetworkError(FoodSafetyAgentError):
    """网络连接异常"""
    def __init__(self, message: str = "网络连接失败，请检查网络环境"):
        super().__init__(message, code="NETWORK_ERROR")


class NutritionDataError(FoodSafetyAgentError):
    """营养数据查询异常"""
    def __init__(self, food_name: str):
        super().__init__(
            f"未在数据库中找到菜品 '{food_name}' 的营养信息，请尝试更精确的描述",
            code="NUTRITION_DATA_NOT_FOUND"
        )


class InvalidInputError(FoodSafetyAgentError):
    """用户输入校验异常"""
    def __init__(self, message: str):
        super().__init__(message, code="INVALID_INPUT")


class BudgetError(FoodSafetyAgentError):
    """预算计算异常"""
    def __init__(self, message: str):
        super().__init__(message, code="BUDGET_ERROR")


class AllergyConflictError(FoodSafetyAgentError):
    """过敏原冲突异常"""
    def __init__(self, allergen: str, food_name: str):
        super().__init__(
            f"警告：菜品 '{food_name}' 含有您标注的过敏原 '{allergen}'，请勿食用！",
            code="ALLERGY_CONFLICT"
        )


class MealPlanError(FoodSafetyAgentError):
    """三餐规划异常"""
    def __init__(self, message: str):
        super().__init__(message, code="MEAL_PLAN_ERROR")


class DatabaseError(FoodSafetyAgentError):
    """本地数据库异常"""
    def __init__(self, message: str):
        super().__init__(message, code="DATABASE_ERROR")