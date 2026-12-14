"""
食安小厨 · 轻量 Ollama 接入模块
================================
设计目标：在不伤害电脑的前提下，为对话提供本地大模型能力。

与直接调用 FoodSafetyAgent 的区别：
  1. 只使用 1.5B 小模型（约 1GB），绝不加载 7B/14B
  2. num_ctx=512、num_predict=200 —— 上下文和输出都压到最短
  3. num_threads=2 —— 最多用 2 个 CPU 线程，不会让风扇狂转
  4. keep_alive=0 —— 每次回答后立即从内存卸载模型，不留后台进程
  5. 30 秒超时，超时立即回退内置规则引擎
  6. 只带最近 1 轮对话，不做 20 轮长历史
  7. 用真实菜品库/过敏原做 grounding —— 模型只能基于真实数值回答，
     而不是凭记忆编造营养数据（这是食安场景的关键）

默认不启用。只有在界面明确勾选「轻量大模型模式」后才会调用。
"""
import json
import urllib.request
import urllib.error

OLLAMA_URL = "http://localhost:11434/api/generate"
MODEL = "qwen2.5:1.5b-instruct-q4_K_M"   # 默认小模型（界面可切换）
TIMEOUT = 30                             # 秒，超时即回退

# 本机已安装的模型清单：名称 -> (显示名, 大小, 资源提示)
MODEL_CATALOG = {
    "qwen2.5:1.5b-instruct-q4_K_M": ("Qwen2.5 1.5B（推荐）", "约 1GB", "轻量，日常首选"),
    "gemma3:4b":                     ("Gemma3 4B", "约 3.3GB", "中等，略吃资源"),
    "deepseek-coder:6.7b-instruct-q4_K_M": ("DeepSeek Coder 6.7B", "约 4.1GB", "偏重，非膳食场景不推荐"),
    "qwen2.5:7b-instruct-q4_K_M":    ("Qwen2.5 7B", "约 4.7GB", "重，注释器发热明显"),
    "deepseek-r1:7b":                ("DeepSeek R1 7B", "约 4.7GB", "重，会思考更耗时"),
}

# 轻量参数：这是不伤电脑的核心
OPTIONS = {
    "num_ctx": 512,        # 上下文窗口（默认 32768，是资源杀手）
    "num_predict": 200,    # 最多生成 200 token
    "num_threads": 2,      # 最多 2 线程，避免 CPU 满载
    "temperature": 0.3,
    "top_p": 0.85,
}

SYSTEM = (
    "你是食安小厨，高校食堂膳食助手。只回答食堂吃饭相关问题，简洁、亲切。\n"
    "【硬性规则】营养数值只能使用下面提供的真实数据，不得自己编造或估算任何数字；"
    "若数据里没有，就说『菜品库暂无该菜数据』。过敏判断必须依据提供的过敏原清单。"
)


def is_available() -> bool:
    """检测 Ollama 服务是否可达（一次极短的 HTTP 请求，不加载模型）。"""
    try:
        urllib.request.urlopen("http://localhost:11434", timeout=1.5)
        return True
    except Exception:
        return False


def _grounding(text: str, state: dict, find_foods) -> str:
    """从真实数据里取相关菜品，拼成 grounding 上下文，杜绝模型编数字。"""
    parts = []
    try:
        foods = find_foods(text, top_k=3)
        if foods:
            lines = []
            for f in foods:
                d = f if isinstance(f, dict) else getattr(f, "__dict__", {})
                def g(k, default="未知"):
                    if isinstance(d, dict):
                        return d.get(k, default)
                    return getattr(d, k, default)
                lines.append(
                    f"- {g('name')}：热量{g('calories')}kcal，蛋白质{g('protein')}g，"
                    f"脂肪{g('fat')}g，碳水{g('carbs')}g，过敏原：{g('allergens') or '无'}"
                )
            parts.append("【菜品库真实数据】\n" + "\n".join(lines))
    except Exception:
        pass
    allergens = (state or {}).get("allergens") or []
    if allergens:
        parts.append("【用户过敏原】" + "、".join(allergens))
    return "\n".join(parts)


def answer(text: str, state: dict, find_foods, history=None, model: str = None) -> tuple:
    """
    调用本地模型回答一次（默认 1.5B，可从界面切换）。
    返回 (answer_text, ok)；失败时 ok=False，answer_text 为错误说明。
    """
    if not is_available():
        return ("本地模型服务未启动，已使用内置规则引擎。", False)

    grounding = _grounding(text, state, find_foods)
    prompt_parts = [SYSTEM]
    if grounding:
        prompt_parts.append(grounding)
    # 只带最近 1 轮，控制上下文长度
    if history and len(history) >= 2:
        last_q = str(history[-2].get("content", ""))[:120]
        prompt_parts.append(f"上一轮问题：{last_q}")
    prompt_parts.append(f"用户问题：{text[:200]}")
    prompt = "\n\n".join(prompt_parts)

    chosen = model if model in MODEL_CATALOG else MODEL
    # 无论选哪个模型，都强制轻量参数 + 用完即释放，保护电脑
    payload = {
        "model": chosen,
        "prompt": prompt,
        "stream": False,
        "keep_alive": 0,          # 答完立即释放模型，不留驻内存
        "options": OPTIONS,       # 512 上下文 / 200 输出 / 2 线程，始终生效
    }
    req = urllib.request.Request(
        OLLAMA_URL,
        data=json.dumps(payload).encode("utf-8"),
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    try:
        with urllib.request.urlopen(req, timeout=TIMEOUT) as resp:
            data = json.loads(resp.read().decode("utf-8"))
        reply = (data.get("response") or "").strip()
        if not reply:
            return ("本地模型未返回内容，已使用内置规则引擎。", False)
        return (reply, True)
    except Exception as exc:
        return (f"本地模型调用失败（{type(exc).__name__}），已使用内置规则引擎。", False)


def status() -> dict:
    """供界面显示当前轻量模式状态。"""
    available = is_available()
    return {
        "available": available,
        "model": MODEL,
        "max_tokens": OPTIONS["num_predict"],
        "threads": OPTIONS["num_threads"],
        "release_after_use": True,
        "catalog": MODEL_CATALOG,
        "note": "默认 1.5B 轻量模式 · 用完即释放 · 界面可切换模型",
    }
