import os, json
from typing import Any, Dict, List
from ..utils.exceptions import ConfigError


REQUIRED_CONFIG_FIELDS = {
    "config": ["model", "temperature", "timeout"],
    "sp": None,
}

MODEL_NAME_PATTERNS = [
    "qwen", "llama", "mistral", "gemma", "phi",
    "deepseek", "glm", "yi", "chatglm", "internlm",
    "olmo", "codellama", "starcoder",
]


def validate_config_file(config_path: str) -> Dict[str, Any]:
    if not os.path.exists(config_path):
        raise ConfigError(f"配置文件不存在: {config_path}")
    if not os.path.isfile(config_path):
        raise ConfigError(f"配置路径不是文件: {config_path}")
    if os.path.getsize(config_path) == 0:
        raise ConfigError(f"配置文件为空: {config_path}")
    try:
        with open(config_path, "r", encoding="utf-8") as f:
            content = f.read()
    except PermissionError:
        raise ConfigError(f"无权限读取配置文件: {config_path}")
    except UnicodeDecodeError:
        raise ConfigError(f"配置文件编码错误，应为 UTF-8: {config_path}")
    try:
        config = json.loads(content)
    except json.JSONDecodeError as e:
        raise ConfigError(f"配置文件 JSON 格式错误: {e}")
    validate_config_structure(config)
    validate_config_values(config)
    return config


def validate_config_structure(config: Dict[str, Any]):
    if not isinstance(config, dict):
        raise ConfigError("配置根节点应为 JSON 对象")
    for key, required_subfields in REQUIRED_CONFIG_FIELDS.items():
        if key not in config:
            raise ConfigError(f"配置缺少必填字段: '{key}'")
        if required_subfields is not None and isinstance(required_subfields, list):
            if not isinstance(config[key], dict):
                raise ConfigError(f"配置字段 '{key}' 应为 JSON 对象")
            for sub in required_subfields:
                if sub not in config[key]:
                    raise ConfigError(f"配置缺少必填子字段: '{key}.{sub}'")


def validate_config_values(config: Dict[str, Any]):
    cfg = config.get("config", {})
    model = cfg.get("model", "")
    if not isinstance(model, str) or not model.strip():
        raise ConfigError("config.model 必须是非空字符串")
    if not any(pattern in model.lower() for pattern in MODEL_NAME_PATTERNS):
        raise ConfigError(f"模型名称 '{model}' 不符合 Ollama 本地模型命名规范")
    temperature = cfg.get("temperature")
    if temperature is not None:
        if not isinstance(temperature, (int, float)):
            raise ConfigError("config.temperature 必须是数字")
        if temperature < 0 or temperature > 2:
            raise ConfigError(f"config.temperature 值 {temperature} 超出有效范围 [0, 2]")
    top_p = cfg.get("top_p")
    if top_p is not None:
        if not isinstance(top_p, (int, float)):
            raise ConfigError("config.top_p 必须是数字")
        if top_p <= 0 or top_p > 1:
            raise ConfigError(f"config.top_p 值 {top_p} 超出有效范围 (0, 1]")
    timeout = cfg.get("timeout")
    if timeout is not None:
        if not isinstance(timeout, (int, float)):
            raise ConfigError("config.timeout 必须是数字")
        if timeout < 10:
            raise ConfigError(f"config.timeout 值 {timeout} 过小，建议不低于 10 秒")
        if timeout > 3600:
            raise ConfigError(f"config.timeout 值 {timeout} 过大，建议不超过 3600 秒")
    sp = config.get("sp", "")
    if not isinstance(sp, str) or len(sp.strip()) < 10:
        raise ConfigError("系统提示词 (sp) 内容过短或格式错误")


def validate_environment_variables() -> List[str]:
    issues = []
    api_key = os.getenv("LLM_API_KEY", "")
    if not api_key or api_key == "your_api_key_here":
        issues.append("LLM_API_KEY 未配置或仍为默认值")
    elif len(api_key) < 10:
        issues.append("LLM_API_KEY 长度异常，可能不完整")
    base_url = os.getenv("LLM_BASE_URL", "")
    if base_url:
        if not base_url.startswith("http"):
            issues.append(f"LLM_BASE_URL 协议格式错误: {base_url}")
    return issues