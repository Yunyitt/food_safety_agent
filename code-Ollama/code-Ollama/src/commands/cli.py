import argparse
import sys
from typing import Optional, List


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="食安小厨",
        description="食安小厨 - 高校食堂膳食智能助手",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""示例：
  python run.py                              # 启动交互式对话
  python run.py "食堂红烧肉盖饭多少热量"       # 单次问答
  python run.py --model qwen2.5:7b            # 指定 Ollama 模型
  python run.py --temperature 0.7            # 指定创造性温度
  python run.py --verbose                    # 详细日志模式
""",
    )
    parser.add_argument("message", nargs="?", default=None, help="单次问答模式，直接传入问题")
    parser.add_argument("--model", type=str, default=None, help="指定使用的 Ollama 模型名称")
    parser.add_argument("--temperature", type=float, default=None, help="创造性温度 (0-2)")
    parser.add_argument("--timeout", type=int, default=None, help="API 超时时间（秒）")
    parser.add_argument("--no-stream", action="store_true", help="禁用流式输出")
    parser.add_argument("--verbose", "-v", action="store_true", help="启用详细日志输出")
    parser.add_argument("--version", action="store_true", help="显示版本号")
    parser.add_argument("--reset", action="store_true", help="启动时重置对话历史")
    parser.add_argument("--load-history", type=str, default=None, help="从文件加载历史对话")
    parser.add_argument("--save-history", type=str, default=None, help="将对话历史保存到文件")
    return parser


def parse_args(argv: Optional[List[str]] = None) -> argparse.Namespace:
    parser = build_parser()
    args = parser.parse_args(argv)
    if args.version:
        print("食安小厨 v1.0.0 - 高校食堂膳食智能助手")
        print("基于 Ollama 本地大模型 + LangChain 框架构建")
        print("跨平台运行：Windows / macOS / Linux")
        sys.exit(0)
    if args.temperature is not None:
        if not 0 <= args.temperature <= 2:
            parser.error(f"temperature 必须在 [0, 2] 范围内，当前值: {args.temperature}")
    if args.timeout is not None:
        if args.timeout < 10:
            parser.error(f"timeout 不能小于 10 秒，当前值: {args.timeout}")
    return args


class CommandRegistry:
    """命令注册表 - 管理交互式 CLI 的斜杠命令"""

    def __init__(self):
        self._commands = {}
        self._register_defaults()

    def _register_defaults(self):
        self.register("/reset", "重置对话历史", self._cmd_reset)
        self.register("/history", "查看对话历史", self._cmd_history)
        self.register("/quit", "退出程序", self._cmd_quit)
        self.register("/help", "查看所有可用命令", self._cmd_help)
        self.register("/status", "查看智能体状态", self._cmd_status)

    def register(self, name: str, description: str, handler):
        self._commands[name.lower()] = {"desc": description, "handler": handler}

    def execute(self, command: str, agent=None) -> Optional[str]:
        cmd_lower = command.lower().strip()
        if cmd_lower in self._commands:
            return self._commands[cmd_lower]["handler"](agent=agent)
        return None

    def get_help_text(self) -> str:
        lines = ["可用命令："]
        for name, info in self._commands.items():
            lines.append(f"  {name:<12} - {info['desc']}")
        return "\n".join(lines)

    def _cmd_reset(self, agent=None):
        if agent and hasattr(agent, "reset"):
            agent.reset()
        return "对话历史已重置"

    def _cmd_history(self, agent=None):
        if agent and hasattr(agent, "get_history"):
            history = agent.get_history()
            if not history:
                return "暂无对话历史"
            text = ["对话历史："]
            for role, msg in history:
                tag = "用户" if role == "user" else "助手"
                short = msg[:100] + "..." if len(msg) > 100 else msg
                text.append(f"  [{tag}] {short}")
            return "\n".join(text)
        return "暂无历史记录"

    def _cmd_quit(self, agent=None):
        raise SystemExit("再见！祝你用餐愉快！")

    def _cmd_help(self, agent=None):
        return self.get_help_text()

    def _cmd_status(self, agent=None):
        lines = ["智能体状态："]
        if agent:
            lines.append(f"  模型: {getattr(agent, 'model_name', 'unknown')}")
            lines.append(f"  历史消息数: {len(getattr(agent, 'history', []))}")
        lines.append(f"  命令数: {len(self._commands)}")
        return "\n".join(lines)