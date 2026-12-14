import os
import sys


def check_env():
    from dotenv import load_dotenv
    env_path = os.path.join(os.path.dirname(__file__), ".env")
    if os.path.exists(env_path):
        load_dotenv(env_path)

    base_url = os.getenv("LLM_BASE_URL", "http://localhost:11434/v1")
    model = os.getenv("LLM_MODEL", "qwen2.5:7b")

    print(f"  模型: {model}")
    print(f"  地址: {base_url}")

    import urllib.request
    try:
        urllib.request.urlopen(base_url.replace("/v1", ""), timeout=2)
    except Exception:
        print()
        print("=" * 60)
        print("⚠  无法连接到 Ollama 服务")
        print("=" * 60)
        print("\n请确认：")
        print("  1. Ollama 已安装并正在运行")
        print("  2. 已拉取所需模型，例如：")
        print("     ollama pull qwen2.5:7b")
        print("  3. 服务地址与 .env 中 LLM_BASE_URL 一致")
        print("=" * 60)
        sys.exit(1)


def run_interactive():
    check_env()

    from src.agents.agent import FoodSafetyAgent

    print()
    print("╔══════════════════════════════════════════════════════════╗")
    print("║              🍳 食安小厨 - 高校食堂膳食智能助手             ║")
    print("╚══════════════════════════════════════════════════════════╝")
    print()
    print("功能：")
    print("  ① 食堂菜品热量与营养查询")
    print("  ② 课表适配三餐规划")
    print("  ③ 生活费预算管控搭配")
    print("  ④ 忌口与过敏原避雷")
    print()
    print("命令：")
    print("  /reset    - 重置对话历史")
    print("  /history  - 查看对话历史")
    print("  /quit     - 退出程序")
    print()

    try:
        agent = FoodSafetyAgent()
    except Exception as e:
        print(f"❌ 初始化失败: {e}")
        sys.exit(1)

    print("✅ 智能体已就绪，请输入你的问题（流式输出中...）\n")

    while True:
        try:
            user_input = input("你: ").strip()
        except (EOFError, KeyboardInterrupt):
            print("\n👋 再见！")
            break

        if not user_input:
            continue

        if user_input in ("/quit", "/exit", "/q"):
            print("👋 再见！祝你用餐愉快！")
            break
        elif user_input == "/reset":
            agent.reset()
            print("🔄 对话历史已重置")
            continue
        elif user_input == "/history":
            history = agent.get_history()
            if not history:
                print("📭 暂无对话历史")
            else:
                print("📜 对话历史：")
                for role, msg in history:
                    tag = "用户" if role == "user" else "助手"
                    short = msg[:80] + "..." if len(msg) > 80 else msg
                    print(f"  [{tag}] {short}")
            continue

        print()
        print("食安小厨: ", end="", flush=True)
        try:
            for chunk in agent.chat_stream(user_input):
                print(chunk, end="", flush=True)
            print("\n")
        except Exception as e:
            print(f"\n❌ 出错了: {e}\n")


def run_single(message: str):
    check_env()

    from src.agents.agent import FoodSafetyAgent

    agent = FoodSafetyAgent()
    for chunk in agent.chat_stream(message):
        print(chunk, end="", flush=True)
    print()


if __name__ == "__main__":
    if len(sys.argv) > 1:
        msg = " ".join(sys.argv[1:])
        run_single(msg)
    else:
        run_interactive()