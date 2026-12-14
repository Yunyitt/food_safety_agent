# 食安小厨 · 高校食堂膳食智能助手

> 基于 **LangChain + Function Calling + 本地大模型（Ollama）** 的 Agent 应用，面向高校食堂场景，提供营养查询、三餐规划、预算管控、过敏避雷四大能力。全链路本地运行，数据不出本机。

## 核心能力

- **热量与营养查询**：解析菜品描述，从真实菜品库匹配营养数据，标注高油/高盐/高糖风险
- **课表适配三餐规划**：结合课程时间、食堂营业时间与营养目标，生成不冲突的三餐搭配
- **生活费预算管控**：日/周/月预算拆解到每餐，推荐高性价比组合
- **忌口与过敏原避雷**：识别过敏原与特殊饮食需求，给出安全替代菜品

## 技术亮点

| 模块 | 实现 |
|---|---|
| Agent 架构 | LangChain + ChatOpenAI（兼容 Ollama OpenAI 接口），System Prompt 分角色/任务/边界/流程/输出四段式 |
| 工具调用（Function Calling） | 自研 `ToolRegistry`，将 8 项业务能力注册为 OpenAI function calling 格式，支持参数 schema、枚举约束、动态启停 |
| 检索增强（Grounding） | 提问前从结构化菜品库检索真实数据注入上下文，约束模型仅基于真实数值作答，抑制营养数据幻觉 |
| 记忆机制 | `MemoryStore` 支持多轮对话历史、会话上下文与用户偏好持久化，线程安全 + 超限自动裁剪 |
| 推理优化 | 1.5B 小模型 / 512 上下文 / 2 线程 / `keep_alive=0` 立即释放 / 30 秒超时自动回退规则引擎 |
| Web 界面 | Streamlit 多页应用（对话、营养可视化、三餐规划、预算看板），自定义主题与交互 |
| 质量保障 | 21 个测试文件、80+ 用例，覆盖数据层、服务层与端到端流程 |

## 项目结构

```
food-safety-agent/
├── code-Ollama/code-Ollama/     # Agent 核心服务
│   ├── src/
│   │   ├── agents/              # FoodSafetyAgent + ToolRegistry
│   │   ├── services/            # 营养/过敏/规划/预算/推荐/报告
│   │   ├── data/                # 菜品营养数据库
│   │   ├── utils/               # 记忆存储/校验/日志/异常
│   │   └── tests/               # 单元测试与集成测试
│   ├── config/                  # 模型与 Prompt 配置
│   └── run.py                   # CLI 交互入口
└── UI/                          # Streamlit Web 界面
    ├── app.py                   # 页面与交互
    ├── ui_core.py               # 业务核心（可独立导入测试）
    └── light_llm.py             # 轻量 Ollama 接入（含降级策略）
```

## 快速开始

### 环境要求
- Python 3.10+
- [Ollama](https://ollama.com/) 本地服务

### 1. 安装依赖并启动 Ollama
```bash
ollama serve
ollama pull qwen2.5:1.5b-instruct-q4_K_M
```

### 2. 命令行版本
```bash
cd code-Ollama/code-Ollama
pip install -r requirements.txt
cp .env.example .env
python run.py
```

### 3. Web 界面版本（推荐）
```bash
pip install streamlit
streamlit run UI/app.py
```
浏览器访问 `http://localhost:8501`。默认不启用大模型，可秒回；在侧栏勾选「轻量大模型」后按需调用本地模型。

## 运行测试
```bash
cd code-Ollama/code-Ollama
python -m unittest discover -s src/tests -p "test_*.py"
```

## 设计说明

本项目是**完全本地化**的 AI Agent 实践：不依赖任何云端 API，模型、数据与推理全部在本机完成。针对普通笔记本算力有限的情况，专门设计了轻量推理与规则降级策略，保证在低配设备上也能稳定交互——详见 `UI/OLLAMA_轻量接入说明.md`。
