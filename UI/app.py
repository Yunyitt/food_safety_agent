"""
食安小厨 - 高校食堂膳食智能助手  Web 界面

运行方式：双击 start_ui.bat，或执行
    streamlit run UI/app.py

所有菜品、营养、过敏、规划、预算与推荐数据均来自 code-Ollama 项目的真实服务层；
个人设置与饮食记录保存在 UI/user_data.json，全程本地处理。
"""
import html
import re
import sys
from datetime import date
from pathlib import Path

# 保证从任意工作目录启动时都能找到同目录的 ui_core.py
sys.path.insert(0, str(Path(__file__).resolve().parent))

import streamlit as st

import ui_core as core
import light_llm

st.set_page_config(
    page_title="食安小厨 - 高校食堂膳食智能助手",
    page_icon="🥗",
    layout="wide",
    initial_sidebar_state="expanded",
)

THEME_GREEN = "#2E7D32"
THEME_GREEN_LIGHT = "#E8F5E9"
THEME_ORANGE = "#FF9800"
THEME_ORANGE_LIGHT = "#FFF3E0"
THEME_RED = "#E53935"
THEME_RED_LIGHT = "#FFEBEE"
THEME_BLUE = "#1976D2"
THEME_BG = "#FAFAFA"
THEME_CARD = "#FFFFFF"

SERVICES = core.get_services()
if "profile" not in st.session_state:
    st.session_state.profile = core.load_state()
profile = st.session_state.profile
LLM_STATUS = light_llm.status()

# ==================== 自定义样式 ====================
st.markdown(f"""
<style>
    .stApp {{ background-color: {THEME_BG}; }}
    section[data-testid="stSidebar"] {{
        background: linear-gradient(180deg, #1B5E20 0%, #2E7D32 100%) !important;
    }}
    section[data-testid="stSidebar"] * {{ color: #FFFFFF !important; }}
    section[data-testid="stSidebar"] .stMarkdown {{ color: #FFFFFF !important; }}
    /* 白底输入控件的文字必须恢复深色，否则数字与占位符会与白底同色 */
    section[data-testid="stSidebar"] input,
    section[data-testid="stSidebar"] textarea,
    section[data-testid="stSidebar"] [data-testid="stNumberInput"] *,
    section[data-testid="stSidebar"] [data-testid="stSelectbox"] *,
    section[data-testid="stSidebar"] [data-testid="stMultiSelect"] *,
    section[data-testid="stSidebar"] [role="combobox"] * {{ color: #1a1a1a !important; }}
    section[data-testid="stSidebar"] input::placeholder {{ color: #757575 !important; opacity: 1 !important; }}
    section[data-testid="stSidebar"] .status-pill {{ background:#E8F5E9 !important; color:#2E7D32 !important; }}
    section[data-testid="stSidebar"] .stButton > button {{
        background-color: rgba(255,255,255,0.14); color: white !important;
        border: 1px solid rgba(255,255,255,0.35);
    }}
    .big-title {{ font-size: 28px; font-weight: 800; color: {THEME_GREEN}; margin-bottom: 4px; }}
    .sub-title {{ font-size: 14px; color: #444; margin-bottom: 24px; }}
    .card {{ background: {THEME_CARD}; padding: 20px; border-radius: 16px;
             box-shadow: 0 2px 12px rgba(0,0,0,0.06); margin-bottom: 16px; border: 1px solid #F0F0F0; }}
    .card-green {{ background: {THEME_GREEN_LIGHT}; border: 1px solid #C8E6C9; padding: 16px; border-radius: 12px; }}
    .card-orange {{ background: {THEME_ORANGE_LIGHT}; border: 1px solid #FFE0B2; padding: 16px; border-radius: 12px; }}
    .card-red {{ background: {THEME_RED_LIGHT}; border: 1px solid #FFCDD2; padding: 16px; border-radius: 12px; }}
    .tag {{ display: inline-block; padding: 4px 12px; border-radius: 20px; font-size: 12px;
            font-weight: 600; margin: 2px 4px 2px 0; }}
    .tag-green {{ background: {THEME_GREEN_LIGHT}; color: {THEME_GREEN}; border: 1px solid {THEME_GREEN}; }}
    .tag-orange {{ background: {THEME_ORANGE_LIGHT}; color: {THEME_ORANGE}; border: 1px solid {THEME_ORANGE}; }}
    .tag-red {{ background: {THEME_RED_LIGHT}; color: {THEME_RED}; border: 1px solid {THEME_RED}; }}
    .tag-blue {{ background: #E3F2FD; color: {THEME_BLUE}; border: 1px solid {THEME_BLUE}; }}
    .tag-gray {{ background: #F5F5F5; color: #1a1a1a; border: 1px solid #E0E0E0; }}
    .dish-card {{ background: white; border-radius: 12px; padding: 16px; border: 1px solid #F0F0F0;
                  transition: all 0.2s; height: 100%; }}
    .dish-card:hover {{ box-shadow: 0 4px 20px rgba(46,125,50,0.15); transform: translateY(-2px); border-color: {THEME_GREEN}; }}
    .nutrition-bar {{ height: 8px; border-radius: 4px; background: #F0F0F0; overflow: hidden; }}
    .nutrition-bar-fill {{ height: 100%; border-radius: 4px; transition: width 0.3s; }}
    .score-circle {{ width: 60px; height: 60px; border-radius: 50%; display: flex; align-items: center;
                     justify-content: center; font-size: 20px; font-weight: 800; color: white; }}
    .meal-slot {{ padding: 14px 16px; border-radius: 10px; margin-bottom: 10px; }}
    .meal-breakfast {{ background: #FFF8E1; border-left: 4px solid #FFB300; }}
    .meal-lunch {{ background: {THEME_GREEN_LIGHT}; border-left: 4px solid {THEME_GREEN}; }}
    .meal-dinner {{ background: #E3F2FD; border-left: 4px solid {THEME_BLUE}; }}
    .budget-ring {{ position: relative; display: flex; align-items: center; justify-content: center; }}
    .reason-box {{ font-size: 12px; color: #444; margin-top: 8px; padding: 8px 10px;
                   background: rgba(255,255,255,0.7); border-radius: 8px; }}
    .status-pill {{ display:inline-block; padding:3px 10px; border-radius:12px; font-size:11px;
                    background:{THEME_GREEN_LIGHT}; color:{THEME_GREEN}; border:1px solid #A5D6A7; }}
    .mini-note {{ font-size: 12px; color: #444; }}
    .stButton > button {{ border-radius: 24px; border: none; font-weight: 600; }}
    .stButton > button[kind="secondary"] {{ background:{THEME_GREEN_LIGHT}; color:{THEME_GREEN};
                                            border:1px solid #A5D6A7; }}
    .stButton > button[kind="primary"] {{ background:{THEME_GREEN}; color:#FFFFFF; }}
    .stButton > button:hover {{ filter:brightness(0.97); }}
    .chat-bubble-user {{ background:{THEME_GREEN}; color:#FFFFFF; padding:10px 16px;
                         border-radius:16px 16px 4px 16px; font-size:14px; line-height:1.65;
                         display:inline-block; max-width:100%; word-break:break-word; }}
    .chat-bubble-agent {{ background:#FFFFFF; color:#1a1a1a; padding:10px 16px;
                          border-radius:16px 16px 16px 4px; font-size:14px; line-height:1.75;
                          display:inline-block; max-width:100%; word-break:break-word;
                          border:1px solid #E8E8E8; box-shadow:0 1px 5px rgba(0,0,0,0.06); }}
    .chat-avatar {{ width:32px; height:32px; border-radius:50%; background:{THEME_GREEN};
                    color:#FFFFFF; display:flex; align-items:center; justify-content:center;
                    flex-shrink:0; font-size:15px; }}
    .chat-data-table {{ border-collapse:collapse; margin:6px 0; font-size:13px; width:100%; }}
    .chat-data-table td {{ padding:3px 10px; border-bottom:1px solid #EEF3EE; white-space:nowrap; }}
    .chat-data-table tr:last-child td {{ border-bottom:none; }}
    .chat-data-table td.chat-key {{ color:#2E7D32; font-weight:600; text-align:right; width:1%; }}
    .chat-data-table td.chat-val {{ color:#1a1a1a; text-align:left; }}
    .chat-data-table.no-grid td {{ border-bottom:none; }}
    div[data-testid="stSidebarNav"] {{ background-color: transparent; }}
    .block-container {{ padding-top: 2rem !important; }}
</style>
""", unsafe_allow_html=True)


# ==================== 通用工具 ====================
def score_color(score: int) -> str:
    return THEME_GREEN if score >= 75 else THEME_ORANGE if score >= 60 else THEME_RED


def tag_html(text: str, kind: str = "gray", prefix: str = "") -> str:
    return f'<span class="tag tag-{kind}">{prefix}{html.escape(str(text))}</span>'


def persist() -> None:
    core.save_state(profile)


def generate_answer(text: str) -> str:
    """默认用内置规则引擎；勾选轻量模式后，用 1.5B 小模型（真实数据 grounding）。"""
    if st.session_state.get("use_llm", False) and LLM_STATUS["available"]:
        reply, ok = light_llm.answer(text, profile, core.find_foods,
                                     history=profile.get("chat", []),
                                     model=st.session_state.get("llm_model"))
        if ok:
            return reply
        # 模型失败：回退规则引擎，并附一句说明
        return core.local_answer(text, profile)
    return core.local_answer(text, profile)


_KV_KEYS = ("热量", "蛋白质", "脂肪", "碳水", "膳食纤维", "钠", "健康评分", "风险标签", "过敏原")


def _split_key_value(part):
    """把『热量 520 kcal』拆成 (热量, 520 kcal)；『风险标签：高油』拆成 (风险标签, 高油)。"""
    part = part.strip()
    if "：" in part:
        k, v = part.split("：", 1)
        return k.strip(), v.strip()
    if ":" in part:
        k, v = part.split(":", 1)
        return k.strip(), v.strip()
    # 按已知标签词拆分：命中词表前缀的即为 key，其余整段为 value
    for key in _KV_KEYS:
        if part.startswith(key):
            return key, part[len(key):].strip()
    # 兜底：第一个空格切开
    m = re.match(r"^(\S+)\s+(.+)$", part)
    if m:
        return m.group(1), m.group(2)
    return part, ""


def _render_kv_table(parts):
    """把『热量 520 kcal ｜ 蛋白质 32g』转成对齐两列表格。"""
    rows = []
    for part in parts:
        if not part.strip():
            continue
        key, val = _split_key_value(part)
        rows.append(f"<tr><td class='chat-key'>{html.escape(key)}</td>"
                    f"<td class='chat-val'>{html.escape(val)}</td></tr>")
    if not rows:
        return ""
    return "<table class='chat-data-table no-grid'>" + "".join(rows) + "</table>"


def _render_list_table(lines):
    """把连续编号行（1. 菜名｜热量｜蛋白｜价格｜评分）合并成一张对齐表格。"""
    head = ["#", "菜品", "热量", "蛋白", "价格", "评分"]
    body = []
    for line in lines:
        s = line.strip()
        s = re.sub(r"^\d+\.\s*", "", s)          # 去掉原序号
        cells = [c.strip() for c in re.split(r"[｜|]", s) if c.strip()]
        if len(cells) >= 4:
            while len(cells) < 5:
                cells.append("")
            body.append(cells[:5])
    if not body:
        return ""
    th = "".join(f"<td class='chat-key'>{html.escape(h)}</td>" for h in head)
    trs = []
    for i, cells in enumerate(body, 1):
        tds = f"<td class='chat-key'>{i}</td>"
        tds += "".join(f"<td class='chat-val'>{html.escape(c)}</td>" for c in cells)
        trs.append(f"<tr>{tds}</tr>")
    return "<table class='chat-data-table'><tr>" + th + "</tr>" + "".join(trs) + "</table>"


def render_chat_body(content: str) -> str:
    """把助手消息里竖线拼的数据行转成对齐表格，普通文本原样转义。"""
    lines = (content or "").split("\n")
    out = []
    i = 0
    while i < len(lines):
        line = lines[i]
        stripped = line.strip()
        # 连续编号行 -> 一张列表格
        if re.match(r"^\d+\.\s", stripped) and ("｜" in stripped or "|" in stripped):
            block = []
            while i < len(lines) and re.match(r"^\d+\.\s", lines[i].strip()) \
                    and ("｜" in lines[i] or "|" in lines[i]):
                block.append(lines[i])
                i += 1
            out.append(_render_list_table(block))
            continue
        # 单行的键值数据行 -> 键值表
        if ("｜" in stripped) and len([p for p in stripped.split("｜") if p.strip()]) >= 3 \
                and any(k in stripped for k in _KV_KEYS):
            parts = [p for p in stripped.split("｜") if p.strip()]
            out.append(_render_kv_table(parts))
            i += 1
            continue
        out.append(html.escape(line))
        i += 1
    return "<br>".join(out)


def append_chat(role: str, content: str) -> None:
    profile.setdefault("chat", []).append({"role": role, "content": content, "time": core.today_str()})
    profile["chat"] = profile["chat"][-60:]
    persist()


def dish_card(food, show_button: bool = False, button_key: str = "") -> None:
    info = core.food_to_dict(food)
    risk = core.check_dish(food, profile["allergens"], profile["preferences"])
    tags = "".join(tag_html(a, "red", "⚠️ ") for a in info["allergens"])
    if not tags:
        tags = tag_html("无已知过敏原", "green", "✓ ")
    tags += "".join(tag_html(r, "orange", "⚡ ") for r in info["risk_tags"])
    if risk["level"] == "高":
        tags += tag_html("与你的过敏原冲突", "red", "🚨 ")
    with st.container():
        st.markdown(f"""
        <div class="dish-card">
            <div style="display:flex;justify-content:space-between;align-items:center;margin-bottom:10px;">
                <div>
                    <div style="font-size:18px;font-weight:700;color:#1a1a1a;">{html.escape(info['name'])}</div>
                    {tag_html(info['category'], 'gray')}
                    <span class="mini-note">💰 {html.escape(info['price_range'])} · 每份 {info['serving_size']}g</span>
                </div>
                <div class="score-circle" style="background:{score_color(info['score'])};">{info['score']}</div>
            </div>
            <div style="display:grid;grid-template-columns:repeat(4,1fr);gap:6px;margin-bottom:10px;">
                <div style="text-align:center;"><div style="font-size:16px;font-weight:700;color:{THEME_ORANGE};">{info['calories']}</div><div class="mini-note">热量 kcal</div></div>
                <div style="text-align:center;"><div style="font-size:16px;font-weight:700;color:{THEME_GREEN};">{info['protein']}g</div><div class="mini-note">蛋白质</div></div>
                <div style="text-align:center;"><div style="font-size:16px;font-weight:700;color:{THEME_RED};">{info['fat']}g</div><div class="mini-note">脂肪</div></div>
                <div style="text-align:center;"><div style="font-size:16px;font-weight:700;color:{THEME_BLUE};">{info['carbs']}g</div><div class="mini-note">碳水</div></div>
            </div>
            <div class="mini-note" style="margin-bottom:8px;">膳食纤维 {info['fiber']}g · 钠 {info['sodium']}mg</div>
            <div>{tags}</div>
        </div>
        """, unsafe_allow_html=True)
        if show_button:
            if st.button("➕ 记录这一餐", key=button_key, use_container_width=True):
                core.log_meal(profile, "营养查询", [info], note="来自菜品营养库")
                st.toast(f"已记录：{info['name']}")


# ==================== 侧边栏 ====================
with st.sidebar:
    # 手机端快捷入口触发的跳转，在导航控件实例化之前应用
    pending_nav = st.session_state.pop("nav_target", None)
    if pending_nav:
        st.session_state.nav_page = pending_nav
    # 过敏避雷页切换过敏原后，在 sb_allergens 控件实例化之前同步它的值
    pending_al = st.session_state.pop("pending_allergens", None)
    if pending_al is not None:
        st.session_state.sb_allergens = pending_al

    st.markdown("## 🥗 食安小厨")
    st.markdown("### 高校食堂膳食智能助手")
    st.markdown("---")

    page = st.radio(
        "功能导航",
        ["💬 智能对话", "🥗 营养查询", "🍱 三餐规划", "⚠️ 过敏避雷",
         "💰 预算管控", "🎯 菜品推荐", "📊 膳食报告",
         "📥 菜品管理", "ℹ️ 系统信息"],
        label_visibility="collapsed",
        key="nav_page",
    )

    st.markdown("---")
    st.markdown("#### ⚙️ 个人设置")

    with st.expander("🧬 我的过敏原", expanded=False):
        chosen = st.multiselect(
            "选择您的过敏原", core.ALLERGEN_OPTIONS,
            default=profile["allergens"], key="sb_allergens",
            label_visibility="collapsed",
        )
        if chosen != profile["allergens"]:
            # widget 自带 key，Streamlit 会自动维护 session_state，只需更新持久化数据
            profile["allergens"] = list(chosen)
            persist()

    with st.expander("💰 月度预算", expanded=False):
        budget = st.number_input(
            "月度饮食预算(元)", min_value=100, max_value=5000, step=50,
            value=int(profile["monthly_budget"]), key="sb_budget",
        )
        if int(budget) != int(profile["monthly_budget"]):
            profile["monthly_budget"] = int(budget)
            persist()

    with st.expander("🥗 饮食偏好", expanded=False):
        prefs = st.multiselect(
            "饮食偏好", core.DIET_PREFERENCES,
            default=profile["preferences"], key="sb_prefs",
            label_visibility="collapsed",
        )
        if prefs != profile["preferences"]:
            # widget 自带 key，Streamlit 会自动维护 session_state，只需更新持久化数据
            profile["preferences"] = list(prefs)
            persist()

    with st.expander("📏 身体数据与目标", expanded=False):
        col_a, col_b = st.columns(2)
        with col_a:
            height = st.number_input("身高(cm)", 120.0, 220.0, float(profile["height"]), 1.0, key="sb_height")
            age = st.number_input("年龄", 10, 80, int(profile["age"]), 1, key="sb_age")
        with col_b:
            weight = st.number_input("体重(kg)", 30.0, 150.0, float(profile["weight"]), 1.0, key="sb_weight")
            gender = st.selectbox("性别", ["女", "男"], index=0 if profile["gender"] == "女" else 1, key="sb_gender")
        activity = st.selectbox(
            "活动水平", ["轻度", "中等", "较高", "高强度"],
            index=["轻度", "中等", "较高", "高强度"].index(profile["activity_level"])
            if profile["activity_level"] in ["轻度", "中等", "较高", "高强度"] else 1,
            key="sb_activity",
        )
        goal = st.selectbox(
            "饮食目标", ["减脂", "维持", "增肌"],
            index=["减脂", "维持", "增肌"].index(profile["goal"])
            if profile["goal"] in ["减脂", "维持", "增肌"] else 1,
            key="sb_goal",
        )
        if (height != profile["height"] or weight != profile["weight"] or age != profile["age"]
                or gender != profile["gender"] or activity != profile["activity_level"] or goal != profile["goal"]):
            profile.update({
                "height": height, "weight": weight, "age": age, "gender": gender,
                "activity_level": activity, "goal": goal,
            })
            persist()

    with st.expander("🤖 对话模式", expanded=False):
        use_llm = st.checkbox(
            "启用轻量大模型（1.5B）", value=st.session_state.get("use_llm", False),
            key="use_llm",
        )
        st.caption("默认关闭，使用内置规则引擎，秒回、零资源占用。")
        if LLM_STATUS["available"]:
            cat = LLM_STATUS["catalog"]
            model_keys = list(cat.keys())
            labels = [f"{cat[k][0]} · {cat[k][1]}" for k in model_keys]
            cur = st.session_state.get("llm_model", model_keys[0])
            if cur not in model_keys:
                cur = model_keys[0]
            sel = st.selectbox("选择模型", range(len(model_keys)),
                               index=model_keys.index(cur),
                               format_func=lambda i: labels[i], key="llm_model_sel")
            chosen_key = model_keys[sel]
            st.session_state.llm_model = chosen_key
            st.caption(f"ℹ️ {cat[chosen_key][2]}；无论选哪个，都用轻量参数并在回答后立即释放。")
            st.markdown('<span class="status-pill">本地模型就绪 · 用完即释放</span>',
                        unsafe_allow_html=True)
            st.caption("开启后每次提问会短暂占用 CPU，回答完立即释放模型。")
        else:
            st.caption("Ollama 未运行，当前使用内置规则引擎，全部功能照常可用。")

    st.markdown("---")
    st.markdown(f"""
    <div style="text-align:center;font-size:12px;opacity:0.8;line-height:1.7;">
        本地菜品库 <b>{SERVICES['db'].get_item_count()}</b> 道<br>
        过敏原识别 <b>{len(core.ALLERGEN_OPTIONS)}</b> 种<br>
        数据保存在本机 · 不上传<br>V2.1
    </div>
    """, unsafe_allow_html=True)


# ==================== 页面1：智能对话 ====================
if page == "💬 智能对话":
    st.markdown("<div class='big-title'>💬 食安小厨 智能对话</div>", unsafe_allow_html=True)
    st.markdown(
        "<div class='sub-title'>用一句话查询营养、排查过敏、规划三餐——" +
        ("当前由轻量大模型推理" if st.session_state.get("use_llm") and LLM_STATUS["available"] else "当前由内置规则引擎应答") +
        "</div>", unsafe_allow_html=True,
    )

    # 手机端高频入口：一键直达两个最常用功能
    quick_nav = st.columns(2)
    with quick_nav[0]:
        if st.button("🥗 我要查营养", use_container_width=True, type="primary", key="nav_nutrition"):
            st.session_state.nav_target = "🥗 营养查询"
            st.rerun()
    with quick_nav[1]:
        if st.button("⚠️ 我要查过敏", use_container_width=True, type="primary", key="nav_allergy"):
            st.session_state.nav_target = "⚠️ 过敏避雷"
            st.rerun()
    st.markdown("---")

    # 处理快捷提问 / 输入框提交的消息
    pending = st.session_state.pop("pending_prompt", None)
    if pending:
        append_chat("user", pending)
        answer = generate_answer(pending)
        append_chat("assistant", answer)
        st.rerun()

    quick_prompts = [
        "炸鸡腿热量多少？",
        "我对花生过敏，宫保鸡丁能吃吗？",
        "帮我规划周一三餐",
        "今天预算还剩多少？",
        "推荐一道高蛋白的素菜",
    ]
    st.markdown("#### 快捷提问")
    cols = st.columns(5)
    for i, question in enumerate(quick_prompts):
        with cols[i]:
            if st.button(question, key=f"quick_{i}", use_container_width=True):
                st.session_state.pending_prompt = question
                st.rerun()

    st.markdown("---")
    # 标题与清空按钮同行：清空采用二次确认，避免误触丢失全部对话
    rec_head = st.columns([6, 1])
    with rec_head[0]:
        st.markdown("#### 💬 对话记录")
    with rec_head[1]:
        if st.session_state.get("confirm_clear_chat"):
            if st.button("⚠️ 确认", key="clear_chat_confirm", type="primary", use_container_width=True):
                profile["chat"] = []
                st.session_state.confirm_clear_chat = False
                st.session_state.pop("pending_prompt", None)
                persist()
                st.toast("对话记录已清空")
                st.rerun()
        else:
            if st.button("🗑 清空", key="clear_chat_ask", use_container_width=True):
                st.session_state.confirm_clear_chat = True
                st.rerun()
    if not profile["chat"]:
        st.info("还没有对话，点上面的快捷提问，或在下方输入你的问题。")
    else:
        for msg in profile["chat"]:
            body = render_chat_body(msg["content"])
            if msg["role"] == "user":
                st.markdown(f"""
                <div style="display:flex;justify-content:flex-end;margin:10px 0;">
                    <div style="display:flex;flex-direction:row-reverse;align-items:flex-start;gap:8px;max-width:80%;">
                        <div class="chat-avatar">🧑</div>
                        <div class="chat-bubble-user">{body}</div>
                    </div>
                </div>
                """, unsafe_allow_html=True)
            else:
                st.markdown(f"""
                <div style="display:flex;justify-content:flex-start;margin:10px 0;">
                    <div style="display:flex;align-items:flex-start;gap:8px;max-width:85%;">
                        <div class="chat-avatar">🥗</div>
                        <div class="chat-bubble-agent">{body}</div>
                    </div>
                </div>
                """, unsafe_allow_html=True)

    if user_text := st.chat_input("比如：今天中午吃什么好？"):
        append_chat("user", user_text)
        answer = generate_answer(user_text)
        append_chat("assistant", answer)
        st.rerun()


# ==================== 页面2：营养查询 ====================
elif page == "🥗 营养查询":
    st.markdown("<div class='big-title'>🥗 菜品营养查询</div>", unsafe_allow_html=True)
    st.markdown(
        f"<div class='sub-title'>基于食堂菜品库（{SERVICES['db'].get_item_count()} 道）查询营养成分与健康评分</div>",
        unsafe_allow_html=True,
    )

    search_col, filter_col, safe_col = st.columns([3, 1, 1])
    with search_col:
        keyword = st.text_input("🔍 搜索菜品", placeholder="输入菜名，如：炸鸡腿、宫保鸡丁、杂粮饭…", key="nut_search")
    with filter_col:
        category = st.selectbox(
            "类别", ["全部"] + SERVICES["db"].get_all_categories(), key="nut_category",
            label_visibility="collapsed",
        )
    with safe_col:
        safe_only = st.checkbox("只看对我安全的菜", key="nut_safe", value=False)

    if keyword.strip():
        foods = core.find_foods(keyword.strip(), top_k=30)
    else:
        foods = core.get_all_foods()
    if category != "全部":
        foods = [f for f in foods if f.category == category]
    if safe_only:
        foods = [f for f in foods if core.check_dish(f, profile["allergens"], profile["preferences"])["level"] != "高"]

    st.markdown("---")
    limit = st.session_state.get("nut_limit", 12)
    st.markdown(f"**共找到 {len(foods)} 个菜品**" + (f"（当前展示前 {min(limit, len(foods))} 个）" if len(foods) > 12 else ""))

    if not foods:
        st.info("未找到匹配的菜品，试试其他关键词或放宽筛选条件～")
    else:
        shown = foods[:limit]
        for i in range(0, len(shown), 2):
            row = st.columns(2)
            for j, food in enumerate(shown[i:i + 2]):
                with row[j]:
                    dish_card(food, show_button=True, button_key=f"nut_log_{food.name}_{i + j}")
        if len(foods) > limit:
            if st.button("显示更多菜品", key="nut_more"):
                st.session_state.nut_limit = limit + 12
                st.rerun()


# ==================== 页面3：三餐规划 ====================
elif page == "🍱 三餐规划":
    st.markdown("<div class='big-title'>🍱 课表适配三餐规划</div>", unsafe_allow_html=True)
    st.markdown("<div class='sub-title'>按课表避开上课时段，自动生成营养均衡、避开过敏原的三餐</div>", unsafe_allow_html=True)

    st.markdown("#### 📅 选择日期")
    selected_day = profile.get("selected_day", "周一")
    day_cols = st.columns(7)
    for i, day in enumerate(core.WEEKDAYS):
        with day_cols[i]:
            if st.button(day, key=f"day_{i}", use_container_width=True,
                         type="primary" if day == selected_day else "secondary"):
                profile["selected_day"] = day
                persist()
                st.rerun()

    st.markdown("---")
    left, right = st.columns([3, 1])
    with left:
        st.markdown(f"#### 📚 {selected_day} 课表（勾选有课的节次）")
        period_cols = st.columns(5)
        for i, period in enumerate(core.PERIOD_TIMES):
            with period_cols[i]:
                key = f"sch_{selected_day}_{period}"
                checked = st.checkbox(period, value=period in profile["schedule"].get(selected_day, []), key=key)
                current = set(profile["schedule"].get(selected_day, []))
                if checked and period not in current:
                    current.add(period)
                    profile["schedule"][selected_day] = sorted(current, key=lambda p: list(core.PERIOD_TIMES).index(p))
                    persist()
                elif not checked and period in current:
                    current.remove(period)
                    profile["schedule"][selected_day] = sorted(current, key=lambda p: list(core.PERIOD_TIMES).index(p))
                    persist()
    with right:
        health = SERVICES["health"].full_health_report(
            float(profile["height"]), float(profile["weight"]), int(profile["age"]),
            profile["gender"], profile["activity_level"], profile["goal"],
        )
        suggested = health["daily_target_kcal"]
        st.markdown("#### 🎯 目标热量")
        target = st.slider("每日目标(kcal)", 1200, 2400, suggested, 50, key="plan_target")
        st.caption(f"按你的身体数据建议：{suggested} kcal")
        generate = st.button("✨ 生成三餐规划", type="primary", use_container_width=True, key="gen_plan")

    if generate or "current_plan" in st.session_state:
        if generate:
            st.session_state.current_plan = SERVICES["planner"].plan_single_day(
                day_name=selected_day,
                courses=core.build_courses(profile["schedule"].get(selected_day, [])),
                exclude_allergens=profile["allergens"],
                preferences=profile["preferences"] and {"低盐": "低盐" in profile["preferences"]},
                target_calories=target,
            )
        plan = st.session_state.current_plan
        st.markdown("---")
        st.markdown(f"### 📋 {plan.day} 三餐方案")

        icons = {"早餐": "🌅", "午餐": "☀️", "晚餐": "🌙"}
        classes = {"早餐": "meal-breakfast", "午餐": "meal-lunch", "晚餐": "meal-dinner"}
        for slot in plan.meals:
            names = " + ".join(i["name"] for i in slot.items)
            st.markdown(f"""
            <div class="{classes.get(slot.meal_type, '')} meal-slot">
                <div style="display:flex;justify-content:space-between;align-items:center;margin-bottom:6px;">
                    <div style="font-size:16px;font-weight:700;">{icons.get(slot.meal_type, '🍽️')} {slot.meal_type}</div>
                    <div style="color:{THEME_GREEN};font-weight:600;">🕐 {slot.start_time}-{slot.end_time} · 🔥 {slot.total_calories} kcal</div>
                </div>
                <div style="font-size:15px;color:#1a1a1a;">{html.escape(names)}</div>
                <div class="reason-box">{html.escape(slot.reason)}</div>
            </div>
            """, unsafe_allow_html=True)

        col1, col2, col3 = st.columns(3)
        with col1:
            st.metric("🔥 当日总热量", f"{plan.total_calories} kcal")
        with col2:
            st.metric("💰 预计花费", f"¥{plan.total_cost}")
        with col3:
            st.metric("✅ 过敏过滤", f"已避开 {len(profile['allergens'])} 类过敏原")

        if plan.notes:
            for note in plan.notes:
                st.caption(f"📌 {note}")

        if st.button("📥 采用该方案并记录到饮食日志", type="primary", key="adopt_plan"):
            for slot in plan.meals:
                core.log_meal(
                    profile, slot.meal_type,
                    core.meal_items_to_dicts(slot.items),
                    note=f"{plan.day} {slot.start_time}-{slot.end_time}",
                )
            persist()
            st.toast("三餐方案已记录到饮食日志")

        if st.checkbox("查看整周概览（按当前设置批量规划）", key="week_overview"):
            st.markdown("---")
            st.markdown("#### 🗓 一周规划概览")
            rows = []
            for day in core.WEEKDAYS:
                wp = SERVICES["planner"].plan_single_day(
                    day_name=day,
                    courses=core.build_courses(profile["schedule"].get(day, [])),
                    exclude_allergens=profile["allergens"],
                    target_calories=target,
                )
                rows.append(f"| {day} | {wp.total_calories} kcal | ¥{wp.total_cost} | {'、'.join(c for c in profile['schedule'].get(day, [])) or '无课'} |")
            st.markdown("| 日期 | 热量 | 花费 | 课程 |\n|---|---|---|---|\n" + "\n".join(rows))


# ==================== 页面4：过敏避雷 ====================
elif page == "⚠️ 过敏避雷":
    st.markdown("<div class='big-title'>⚠️ 过敏原避雷检测</div>", unsafe_allow_html=True)
    st.markdown("<div class='sub-title'>点选你的过敏原，批量检测菜品风险并给出安全替代</div>", unsafe_allow_html=True)

    st.markdown("#### 🧬 我的过敏原（点击切换）")
    tag_cols = st.columns(9)
    for i, allergen in enumerate(core.ALLERGEN_OPTIONS):
        with tag_cols[i % 9]:
            selected = allergen in profile["allergens"]
            if st.button(("✅ " if selected else "") + allergen,
                         key=f"alg_{allergen}", use_container_width=True,
                         type="primary" if selected else "secondary"):
                new_list = list(profile["allergens"])
                if selected:
                    new_list.remove(allergen)
                else:
                    new_list.append(allergen)
                profile["allergens"] = new_list
                # 用暂存键在侧栏控件实例化前同步（不能直接改已实例化 widget 的 key）
                st.session_state.pending_allergens = new_list
                persist()
                st.rerun()

    st.markdown(f"当前过敏原：{'、'.join(profile['allergens']) if profile['allergens'] else '未设置'}"
                f"　｜　饮食偏好：{'、'.join(profile['preferences']) if profile['preferences'] else '无'}")

    st.markdown("---")
    st.markdown("#### 🔍 批量检测菜品风险")
    all_names = [f.name for f in core.get_all_foods()]
    defaults = [n for n in ["宫保鸡丁", "炸鸡腿", "番茄炒蛋", "青椒肉丝"] if n in all_names]
    check_cols = st.columns([4, 1])
    with check_cols[0]:
        chosen_names = st.multiselect("选择要检测的菜品", all_names, default=defaults,
                                      key="allergy_dishes", label_visibility="collapsed")
    with check_cols[1]:
        check_btn = st.button("🔍 检测", type="primary", use_container_width=True, key="do_check")

    if check_btn:
        st.session_state.allergy_result = chosen_names
        risky = []
        for name in chosen_names:
            food = SERVICES["db"].exact_match(name)
            if not food:
                continue
            result = core.check_dish(food, profile["allergens"], profile["preferences"])
            if result["level"] == "高":
                risky.append({"dish": name, "allergens": result["matched"] or result["pref_issues"]})
        profile.setdefault("allergy_events", []).extend(
            {"date": core.today_str(), "dish": r["dish"], "allergens": r["allergens"]} for r in risky
        )
        persist()

    if "allergy_result" in st.session_state:
        st.markdown("---")
        st.markdown("#### 📋 检测结果")
        for name in st.session_state.allergy_result:
            food = SERVICES["db"].exact_match(name)
            if not food:
                continue
            result = core.check_dish(food, profile["allergens"], profile["preferences"])
            if result["level"] == "高":
                st.markdown(f"""
                <div class="card-red">
                    <div style="display:flex;justify-content:space-between;align-items:center;">
                        <div>
                            <div style="font-size:16px;font-weight:700;color:{THEME_RED};">🚨 {html.escape(food.name)} — 高风险</div>
                            <div style="font-size:13px;color:#222;margin-top:4px;">{html.escape(result['advice'])}</div>
                            <div class="mini-note">菜品自身过敏原：{'、'.join(food.allergens) if food.allergens else '无'}</div>
                        </div>
                        <span class="tag tag-red">建议避开</span>
                    </div>
                </div>
                """, unsafe_allow_html=True)
                alternatives = core.safe_alternatives(food, profile["allergens"], profile["preferences"])
                if alternatives:
                    alt_text = "、".join(f"{a.name}（约 {core.price_text(a)}）" for a in alternatives)
                    st.markdown(f"<div class='card-green' style='margin-top:-8px;'>✅ 安全替代：{html.escape(alt_text)}</div>",
                                unsafe_allow_html=True)
            elif result["level"] == "中":
                st.markdown(f"""
                <div class="card-orange">
                    <div style="font-size:16px;font-weight:700;color:{THEME_ORANGE};">⚠️ {html.escape(food.name)} — 需注意</div>
                    <div style="font-size:13px;color:#222;">{html.escape(result['advice'])}</div>
                </div>
                """, unsafe_allow_html=True)
            else:
                st.markdown(f"""
                <div class="card-green">
                    <div style="display:flex;justify-content:space-between;align-items:center;">
                        <div>
                            <div style="font-size:16px;font-weight:700;color:{THEME_GREEN};">✅ {html.escape(food.name)} — 安全</div>
                            <div style="font-size:13px;color:#222;">{html.escape(result['advice'])}</div>
                        </div>
                        <span class="tag tag-green">可食用</span>
                    </div>
                </div>
                """, unsafe_allow_html=True)

    st.markdown("---")
    st.markdown("#### 💡 为你推荐的安全菜品")
    safe_pool = [
        f for f in core.get_all_foods()
        if core.check_dish(f, profile["allergens"], profile["preferences"])["level"] == "安全"
    ]
    safe_pool.sort(key=lambda f: (-f.health_score(), core.avg_price(f)))
    if not safe_pool:
        st.info("当前过敏原与偏好限制较多，暂无完全匹配的菜品，建议放宽条件。")
    else:
        for i in range(0, min(6, len(safe_pool)), 3):
            cols = st.columns(3)
            for j, food in enumerate(safe_pool[i:i + 3]):
                with cols[j]:
                    st.markdown(f"""
                    <div class="dish-card">
                        <div style="font-size:15px;font-weight:700;margin-bottom:8px;">✨ {html.escape(food.name)}</div>
                        <div class="mini-note" style="margin-bottom:4px;">🔥 {food.calories} kcal · 💰 {core.price_text(food)}</div>
                        <div style="font-size:12px;color:{THEME_GREEN};">✅ 评分 {food.health_score()} · 无冲突</div>
                    </div>
                    """, unsafe_allow_html=True)


# ==================== 页面5：预算管控 ====================
elif page == "💰 预算管控":
    st.markdown("<div class='big-title'>💰 生活费预算管控</div>", unsafe_allow_html=True)
    st.markdown("<div class='sub-title'>记录每一餐的真实支出，实时掌握本月预算执行情况</div>", unsafe_allow_html=True)

    stats = core.budget_stats(profile)
    progress = min(stats["progress"], 100)
    ring_color = THEME_GREEN if progress < 60 else THEME_ORANGE if progress < 85 else THEME_RED

    ring_cols = st.columns([1, 2])
    with ring_cols[0]:
        st.markdown(f"""
        <div style="text-align:center;padding:16px;">
            <div class="budget-ring">
                <svg width="140" height="140">
                    <circle cx="70" cy="70" r="60" stroke="#F0F0F0" stroke-width="10" fill="none"/>
                    <circle cx="70" cy="70" r="60" stroke="{ring_color}" stroke-width="10" fill="none"
                            stroke-dasharray="377" stroke-dashoffset="{377 - 377 * progress / 100}"
                            stroke-linecap="round" transform="rotate(-90 70 70)"/>
                </svg>
                <div style="position:absolute;top:50%;left:50%;transform:translate(-50%,-50%);text-align:center;">
                    <div style="font-size:22px;font-weight:800;color:{ring_color};">¥{stats['remaining']:.0f}</div>
                    <div style="font-size:11px;color:#444;">剩余</div>
                </div>
            </div>
            <div class="mini-note" style="margin-top:8px;">月度预算 ¥{stats['budget']}</div>
        </div>
        """, unsafe_allow_html=True)

    with ring_cols[1]:
        stat_cols = st.columns(2)
        with stat_cols[0]:
            st.markdown(f"""
            <div class="card">
                <div class="mini-note">已支出</div>
                <div style="font-size:28px;font-weight:800;color:{THEME_RED};">¥{stats['spent']:.1f}</div>
                <div class="mini-note">{stats['progress']:.1f}% 已使用</div>
                <div class="nutrition-bar" style="margin-top:8px;">
                    <div class="nutrition-bar-fill" style="width:{progress}%;background:{ring_color};"></div>
                </div>
            </div>
            """, unsafe_allow_html=True)
        with stat_cols[1]:
            st.markdown(f"""
            <div class="card">
                <div class="mini-note">日均剩余可用</div>
                <div style="font-size:28px;font-weight:800;color:{THEME_GREEN};">¥{stats['daily_remaining']:.1f}</div>
                <div class="mini-note">本月剩余 {stats['days_left']} 天</div>
                <div class="mini-note" style="margin-top:8px;">当前日均支出 ¥{stats['daily_avg']:.1f}</div>
            </div>
            """, unsafe_allow_html=True)
        if stats["remaining"] < 0:
            st.markdown(f"""
            <div class="card-red">
                <b style="color:{THEME_RED};">🚨 本月预算已超支 ¥{abs(stats['remaining']):.1f}</b><br>
                <span class="mini-note">建议优先选择食堂特价窗口，减少饮品和小吃支出。</span>
            </div>
            """, unsafe_allow_html=True)
        elif stats["progress"] >= 80:
            st.markdown(f"""
            <div class="card-orange">
                <b style="color:{THEME_ORANGE};">⚠️ 接近预算上限</b><br>
                <span class="mini-note">建议每天控制在 ¥{stats['daily_remaining']:.1f} 以内。</span>
            </div>
            """, unsafe_allow_html=True)
        else:
            st.markdown(f"""
            <div class="card-green">
                <b style="color:{THEME_GREEN};">💡 预算执行健康</b><br>
                <span class="mini-note">按当前节奏，本月预计支出约 ¥{stats['daily_avg'] * stats['days_passed']:.0f}。</span>
            </div>
            """, unsafe_allow_html=True)

    st.markdown("---")
    st.markdown("#### ➕ 记录一笔消费")
    form_cols = st.columns([2.2, 1, 1.4, 1])
    with form_cols[0]:
        expense_name = st.text_input("菜品 / 餐食", key="exp_name", placeholder="例如：红烧排骨 + 米饭")
    with form_cols[1]:
        amount = st.number_input("金额(元)", 0.5, 200.0, 15.0, 0.5, key="exp_amount")
    with form_cols[2]:
        meal_type = st.selectbox("餐次", ["早餐", "午餐", "晚餐", "加餐"], key="exp_meal")
    with form_cols[3]:
        st.markdown("<div style='height:28px;'></div>", unsafe_allow_html=True)
        if st.button("记录", type="primary", use_container_width=True, key="add_expense"):
            if expense_name.strip():
                core.add_expense(profile, expense_name.strip(), amount, meal_type)
                persist()
                st.toast(f"已记录支出 ¥{amount}")
            else:
                st.warning("请先填写菜品名称")

    st.markdown("#### 📝 最近消费记录")
    if not stats["records"]:
        st.info("还没有消费记录，先记一笔吧。")
    else:
        for rec in stats["records"][:10]:
            idx = profile["expenses"].index(rec)
            rc = st.columns([1, 3, 1, 0.6])
            with rc[0]:
                st.markdown(f"<div class='mini-note'>{html.escape(rec['date'])}</div>", unsafe_allow_html=True)
            with rc[1]:
                st.markdown(f"<div style='font-size:14px;'>{html.escape(rec.get('name', ''))}"
                            f" <span class='tag tag-gray'>{html.escape(rec.get('meal', ''))}</span></div>",
                            unsafe_allow_html=True)
            with rc[2]:
                st.markdown(f"<div style='font-size:14px;font-weight:600;color:{THEME_RED};text-align:right;'>"
                            f"-¥{rec['amount']:.1f}</div>", unsafe_allow_html=True)
            with rc[3]:
                if st.button("✕", key=f"del_exp_{idx}"):
                    profile["expenses"].pop(idx)
                    persist()

    st.markdown("---")
    st.markdown("#### 🎯 按预算生成高性价比三餐")
    try:
        daily_suggestion = max(15.0, min(stats["daily_remaining"], stats["daily_avg"] or 40.0))
        budget_plan = SERVICES["budget"].create_budget_plan(
            budget=round(daily_suggestion * 7, 1),
            period="周",
            exclude_allergens=profile["allergens"],
        )
        st.caption(
            f"按建议日均 ¥{daily_suggestion:.1f} × 7 天生成，已过滤你的过敏原"
        )
        for combo in budget_plan.daily_combos:
            items = " + ".join(i["name"] for i in combo.items)
            st.markdown(f"""
            <div class="card" style="padding:14px 18px;margin-bottom:8px;">
                <div style="display:flex;justify-content:space-between;">
                    <div><b>{html.escape(combo.meal_type)}</b>　{html.escape(items)}</div>
                    <div style="color:{THEME_GREEN};font-weight:700;">¥{combo.total_cost:.1f}</div>
                </div>
                <div class="mini-note">约 {combo.total_calories} kcal · {'预算内' if combo.within_budget else '略超预算'}</div>
            </div>
            """, unsafe_allow_html=True)
        for tip in budget_plan.tips:
            st.caption(tip)
    except Exception as exc:
        st.info(f"当前预算条件下无法生成搭配：{exc}")


# ==================== 页面6：菜品推荐 ====================
elif page == "🎯 菜品推荐":
    st.markdown("<div class='big-title'>🎯 智能菜品推荐</div>", unsafe_allow_html=True)
    st.markdown("<div class='sub-title'>按热量、蛋白质、价格与过敏原筛选真实食堂菜品</div>", unsafe_allow_html=True)

    rec_cols = st.columns(4)
    with rec_cols[0]:
        cal_target = st.slider("🔥 单餐热量目标(kcal)", 200, 800, 550, 25, key="rec_cal")
    with rec_cols[1]:
        nutrition_pref = st.selectbox("🥚 营养偏好", ["综合均衡", "高蛋白", "低脂", "高纤维", "低钠"], key="rec_pref")
    with rec_cols[2]:
        price_max = st.slider("💰 价格上限(元)", 3, 20, 12, 1, key="rec_price")
    with rec_cols[3]:
        st.markdown("<div style='height:28px;'></div>", unsafe_allow_html=True)
        rec_btn = st.button("🎯 获取推荐", type="primary", use_container_width=True, key="do_recommend")

    if rec_btn or "rec_result" not in st.session_state:
        ranked = core.recommend_foods(profile, cal_target, nutrition_pref, price_max, top_k=9)
        st.session_state.rec_result = [x["food"] for x in ranked]
        st.session_state.rec_scores = {x["food"].name: x["score"] for x in ranked}

    st.markdown("---")
    results = st.session_state.rec_result
    st.markdown(f"#### ✨ 为你精选 {len(results)} 道菜品")
    st.caption("营养需求 / 饮食偏好 / 过敏忌口 / 预算范围四维加权评分（各占 25%），已去重并排除冲突菜品")

    if not results:
        st.info("当前条件没有匹配的菜品，试试调高热量目标或价格上限。")
    else:
        for i in range(0, len(results), 3):
            cols = st.columns(3)
            for j, food in enumerate(results[i:i + 3]):
                with cols[j]:
                    info = core.food_to_dict(food)
                    reason = []
                    if food.protein >= 20:
                        reason.append("高蛋白")
                    if food.fiber >= 3:
                        reason.append("高纤维")
                    if not food.risk_tags:
                        reason.append("无风险标签")
                    if "推荐" in food.tags:
                        reason.append("平台推荐")
                    match_score = st.session_state.get("rec_scores", {}).get(food.name)
                    if match_score is not None:
                        reason.insert(0, f"匹配度 {match_score}")
                    reason_html = "".join(tag_html(r, "green") for r in reason[:4])
                    st.markdown(f"""
                    <div class="dish-card">
                        <div style="display:flex;justify-content:space-between;align-items:center;margin-bottom:8px;">
                            <div style="font-size:17px;font-weight:700;">🍽️ {html.escape(food.name)}</div>
                            <div class="score-circle" style="background:{score_color(info['score'])};width:46px;height:46px;font-size:16px;">{info['score']}</div>
                        </div>
                        <div class="mini-note" style="margin-bottom:6px;">🔥 {food.calories} kcal · 🥚 {food.protein}g · 💰 {core.price_text(food)}</div>
                        <div>{reason_html}</div>
                    </div>
                    """, unsafe_allow_html=True)
                    if st.button("➕ 记录", key=f"rec_log_{food.name}_{i + j}", use_container_width=True):
                        core.log_meal(profile, "菜品推荐", [info], note=f"推荐理由：{nutrition_pref}")
                        persist()
                        st.toast(f"已记录：{food.name}")


# ==================== 页面7：膳食报告 ====================
elif page == "📊 膳食报告":
    st.markdown("<div class='big-title'>📊 膳食报告</div>", unsafe_allow_html=True)
    st.markdown("<div class='sub-title'>基于你的饮食日志、消费记录与过敏风险记录生成分析报告</div>", unsafe_allow_html=True)

    period = st.radio("报告周期", ["今天", "本月", "最近7天", "全部"], horizontal=True, key="report_period")
    meals = core.filter_by_period(profile.get("meals_log", []), period)
    expenses = core.filter_by_period(profile.get("expenses", []), period)
    report_text = core.build_report_text(profile, period)

    st.markdown("---")
    st.markdown("#### 📈 营养摄入统计")
    days = len({m.get("date") for m in meals})
    if meals:
        avg = lambda key: round(sum(i.get(key, 0) for m in meals for i in m.get("items", [])) / max(days, 1), 1)
        avg_cal = round(sum(m.get("total_calories", 0) for m in meals) / max(days, 1))
        protein, fat, carbs = avg("protein"), avg("fat"), avg("carbs")
    else:
        avg_cal = protein = fat = carbs = 0

    nut_cols = st.columns(4)
    cards = [
        ("平均热量", f"{avg_cal:,}", "kcal", "参考 1800-2400", THEME_ORANGE),
        ("平均蛋白质", f"{protein}", "g", "参考 65-85", THEME_GREEN),
        ("平均脂肪", f"{fat}", "g", "参考 50-70", THEME_RED),
        ("平均碳水", f"{carbs}", "g", "参考 200-300", THEME_BLUE),
    ]
    for col, (title, value, unit, ref, color) in zip(nut_cols, cards):
        with col:
            st.markdown(f"""
            <div class="card" style="text-align:center;">
                <div class="mini-note">{title}</div>
                <div style="font-size:24px;font-weight:800;color:{color};">{value}<span style="font-size:13px;"> {unit}</span></div>
                <div class="mini-note">{ref}</div>
            </div>
            """, unsafe_allow_html=True)

    stat_cols = st.columns(3)
    with stat_cols[0]:
        st.metric("记录天数", f"{days} 天")
    with stat_cols[1]:
        st.metric("饮食记录", f"{len(meals)} 条")
    with stat_cols[2]:
        st.metric("期间支出", f"¥{sum(e.get('amount', 0) for e in expenses):.1f}")

    st.markdown("---")
    st.markdown("#### 💡 健康建议")
    for line in report_text.split("【健康建议】")[-1].split("说明：")[0].strip().splitlines():
        if line.strip():
            st.markdown(f"""
            <div class="card" style="padding:12px 18px;margin-bottom:8px;">
                <div style="font-size:14px;color:#222;">{html.escape(line.strip())}</div>
            </div>
            """, unsafe_allow_html=True)

    st.markdown("---")
    st.markdown("#### ⚠️ 过敏原风险记录")
    events = core.filter_by_period(profile.get("allergy_events", []), period)
    if events:
        for event in events[-5:]:
            st.markdown(f"""
            <div class="card-orange" style="margin-bottom:8px;">
                <b>📌 {html.escape(event.get('dish', ''))}</b><br>
                <span class="mini-note">{html.escape(event.get('date', ''))} · 涉及：{html.escape('、'.join(event.get('allergens', [])))}</span>
            </div>
            """, unsafe_allow_html=True)
    else:
        st.success("本周期未记录到过敏风险，继续保持！")

    st.markdown("---")
    download_col, preview_col = st.columns([1, 3])
    with download_col:
        st.download_button(
            "📥 下载完整膳食报告",
            data=report_text.encode("utf-8"),
            file_name=f"食安小厨_膳食报告_{period}_{date.today().isoformat()}.txt",
            mime="text/plain",
            type="primary",
            use_container_width=True,
        )
    with preview_col:
        with st.expander("预览报告全文"):
            st.text(report_text)

    if not meals:
        st.info("暂无饮食记录。去「营养查询」「三餐规划」页面记录几餐，报告就会自动生成。")


# ==================== 页面8：菜品数据管理 ====================
elif page == "📥 菜品管理":
    st.markdown("<div class='big-title'>📥 菜品数据管理</div>", unsafe_allow_html=True)
    st.markdown(
        "<div class='sub-title'>导入本校食堂真实菜品，营养查询 / 三餐规划 / 过敏避雷 / 推荐 / 报告全站同步生效</div>",
        unsafe_allow_html=True,
    )

    user_foods = core.ext.load_user_foods()
    extra_count = len(core.ext.load_extra_foods())
    total_count = SERVICES["db"].get_item_count()
    base_count = max(0, total_count - extra_count - len(user_foods))

    ov = st.columns(3)
    with ov[0]:
        st.metric("项目内置菜品", f"{base_count} 道")
    with ov[1]:
        st.metric("扩展菜品库", f"{extra_count} 道")
    with ov[2]:
        st.metric("我导入的菜品", f"{len(user_foods)} 道", f"全站共 {total_count} 道")

    st.markdown("---")
    tab_import, tab_manage, tab_template = st.tabs(["⬆️ 导入菜品", "🗂 已导入管理", "📄 下载模板"])

    with tab_import:
        st.markdown("#### 上传菜品表")
        st.caption("支持 CSV / Excel，字段：菜名、类别、份量、热量、蛋白质、脂肪、碳水、纤维、钠、过敏原、风险标签、价格区间")
        uploaded = st.file_uploader("选择文件", type=["csv", "xlsx", "xls"], key="food_uploader")
        if uploaded is not None:
            rows = []
            try:
                if uploaded.name.lower().endswith(".csv"):
                    import csv as _csv
                    import io as _io
                    reader = _csv.DictReader(_io.StringIO(uploaded.getvalue().decode("utf-8-sig")))
                    rows = [dict(r) for r in reader]
                else:
                    import pandas as _pd
                    rows = _pd.read_excel(uploaded).to_dict("records")
            except Exception as exc:
                st.error(f"文件解析失败：{exc}。Excel 导入需要 pandas 与 openpyxl，也可改用 CSV 模板。")

            if rows:
                cn_map = {
                    "菜名": "name", "名称": "name", "类别": "category",
                    "份量": "serving_size", "份量(g)": "serving_size",
                    "热量": "calories", "蛋白质": "protein", "脂肪": "fat",
                    "碳水": "carbs", "膳食纤维": "fiber", "钠": "sodium",
                    "过敏原": "allergens", "风险标签": "risk_tags",
                    "价格": "price_range", "价格区间": "price_range",
                    "标签": "tags",
                }
                mapped = [
                    {cn_map.get(k, k): v for k, v in row.items() if k is not None}
                    for row in rows
                ]
                preview = [core.ext.normalize_food(r) for r in mapped]
                st.markdown(f"**解析到 {len(preview)} 道菜，预览前 5 条：**")
                st.dataframe(
                    [{"菜名": f["name"], "类别": f["category"], "热量": f["calories"],
                      "蛋白质": f["protein"], "过敏原": "、".join(f["allergens"]),
                      "价格": f["price_range"]} for f in preview[:5]],
                    use_container_width=True,
                )
                if st.button("✅ 确认导入", type="primary", key="confirm_import"):
                    added = core.ext.refresh_user_foods(mapped)
                    core.get_services.cache_clear()
                    SERVICES = core.get_services()
                    if added:
                        st.success(f"成功导入 {added} 道菜品，全站已同步更新（当前共 {SERVICES['db'].get_item_count()} 道）。")
                    else:
                        st.warning("没有新增菜品：菜名可能重复或为空。")
                    st.rerun()

    with tab_manage:
        if not user_foods:
            st.info("还没有导入菜品。你可以在上面上传表格，或先用下方模板整理本校食堂菜表。")
        else:
            for raw in user_foods:
                f = core.ext.normalize_food(raw)
                c1, c2 = st.columns([5, 1])
                with c1:
                    st.markdown(
                        f"**{html.escape(f['name'])}**　{tag_html(f['category'], 'gray')}　"
                        f"🔥 {f['calories']} kcal · 🥚 {f['protein']}g · 💰 {html.escape(f['price_range'])}"
                        + (f"　⚠️ {'、'.join(f['allergens'])}" if f["allergens"] else ""),
                        unsafe_allow_html=True,
                    )
                with c2:
                    if st.button("删除", key=f"del_food_{f['name']}"):
                        core.ext.delete_user_food(f["name"])
                        core.get_services.cache_clear()
                        SERVICES = core.get_services()
                        st.success(f"已删除 {f['name']}")
                        st.rerun()

    with tab_template:
        st.markdown("#### 字段说明")
        st.markdown("""
        | 字段 | 含义 | 示例 |
        |---|---|---|
        | name | 菜品名称（必填，不可重复） | 香煎鸡胸肉 |
        | category | 主食 / 荤菜 / 素菜 / 汤品 / 小吃 / 饮品 / 水果 | 荤菜 |
        | serving_size | 每份克数 | 150 |
        | calories | 每份热量 kcal | 220 |
        | protein / fat / carbs | 蛋白质 / 脂肪 / 碳水（克） | 42 / 5 / 0 |
        | fiber / sodium | 膳食纤维（克）/ 钠（mg） | 0 / 120 |
        | allergens | 过敏原，多个用逗号或竖线分隔 | 鸡蛋,小麦 |
        | risk_tags | 风险标签：高油 / 高盐 / 高糖 | 高油 |
        | price_range | 价格区间 | 7.0-10.0 |
        """)
        st.download_button(
            "📄 下载 CSV 导入模板",
            data=core.ext.template_csv().encode("utf-8-sig"),
            file_name="食安小厨_菜品导入模板.csv",
            mime="text/csv",
            type="primary",
        )


# ==================== 页面9：系统信息 ====================
elif page == "ℹ️ 系统信息":
    import json as _json

    info = core.get_system_info()
    stats = core.get_usage_stats(profile)

    st.markdown("<div class='big-title'>ℹ️ 系统信息</div>", unsafe_allow_html=True)
    st.markdown(
        "<div class='sub-title'>当前版本、功能模块与你的使用记录，数据全部保存在本机</div>",
        unsafe_allow_html=True,
    )

    meta = st.columns(4)
    with meta[0]:
        st.markdown(f"<div class='card' style='text-align:center;'><div class='mini-note'>系统版本</div>"
                    f"<div style='font-size:20px;font-weight:800;color:{THEME_GREEN};'>{info['version']}</div></div>",
                    unsafe_allow_html=True)
    with meta[1]:
        st.metric("菜品数据", f"{info['food_count']} 道")
    with meta[2]:
        st.metric("过敏原识别", f"{info['allergen_count']} 种")
    with meta[3]:
        st.metric("业务服务", f"{len(info['services'])} 项")

    st.markdown("#### 🏗 技术架构")
    for idx, layer in enumerate(info["architecture"], 1):
        st.markdown(f"<div class='card' style='padding:12px 18px;margin-bottom:6px;'>"
                    f"<b style='color:{THEME_GREEN};'>{idx}. </b>{html.escape(layer)}</div>",
                    unsafe_allow_html=True)

    st.markdown("#### 🧩 功能模块")
    st.markdown("".join(tag_html(s, "green") for s in info["services"]), unsafe_allow_html=True)

    st.markdown("---")
    st.markdown("#### 📊 我的使用记录")
    sc = st.columns(4)
    with sc[0]:
        st.metric("对话轮数", stats["chat_rounds"])
    with sc[1]:
        st.metric("饮食记录", stats["meal_records"])
    with sc[2]:
        st.metric("消费记录", stats["expense_records"])
    with sc[3]:
        st.metric("活跃天数", stats["active_days"])
    sc2 = st.columns(4)
    with sc2[0]:
        st.metric("过敏风险记录", stats["allergy_events"])
    with sc2[1]:
        st.metric("用户反馈", stats["feedback_count"])
    with sc2[2]:
        st.metric("首次使用", stats["first_date"])
    with sc2[3]:
        st.metric("最近使用", stats["last_date"])
    if stats["top_foods"]:
        st.caption("高频菜品：" + "、".join(f"{n}（{c} 次）" for n, c in stats["top_foods"]))

    export = {
        "system": info,
        "usage": stats,
        "export_time": core.datetime.now().strftime("%Y-%m-%d %H:%M"),
    }
    st.download_button(
        "📥 导出使用统计 JSON",
        data=_json.dumps(export, ensure_ascii=False, indent=2).encode("utf-8"),
        file_name=f"食安小厨_使用统计_{core.today_str()}.json",
        mime="application/json",
    )

    st.markdown("---")
    st.markdown("#### 💬 意见反馈")
    with st.container():
        fc = st.columns([1, 1, 3])
        with fc[0]:
            fb_category = st.selectbox("反馈类型", ["功能建议", "菜品数据", "界面体验", "其他"], key="fb_cat")
        with fc[1]:
            fb_rating = st.slider("满意度", 1, 5, 5, key="fb_rating")
        with fc[2]:
            fb_content = st.text_input("说说你的想法", placeholder="例如：希望增加某个食堂窗口的菜品", key="fb_content")
        if st.button("提交反馈", type="primary", key="submit_fb"):
            if fb_content.strip():
                core.add_feedback(profile, fb_category, fb_content.strip(), fb_rating)
                persist()
                st.success("感谢反馈，已保存到本地记录。")
            else:
                st.warning("请先填写反馈内容")
    if profile.get("feedback"):
        st.caption("最近反馈：")
        for fb in profile["feedback"][-5:][::-1]:
            st.markdown(f"<div class='card' style='padding:10px 16px;margin-bottom:6px;'>"
                        f"<span class='mini-note'>{html.escape(fb['date'])} · {html.escape(fb['category'])} · "
                        f"{'★' * fb['rating']}</span><br>{html.escape(fb['content'])}</div>",
                        unsafe_allow_html=True)

    st.markdown("---")
    st.markdown("#### 📁 数据文件")
    for label, path in info["data_files"].items():
        st.caption(f"**{label}**：`{path}`")

    with st.expander("🚀 如何在其他设备上访问"):
        st.markdown("""
        **在本机使用**：双击 `start_ui.bat`，浏览器打开 `http://127.0.0.1:8501`。

        **在手机或同学电脑上使用**：把 `start_ui.bat` 中的
        `--server.address 127.0.0.1` 改为 `--server.address 0.0.0.0`，
        连接同一 WiFi 后，用浏览器访问 `http://你的电脑IP:8501`。
        也可以把这个网址做成二维码，贴在食堂窗口或分享到班级群。

        **关于数据**：饮食记录、消费记录和过敏设置都保存在你自己的设备上，
        不会上传到任何服务器。换设备使用时需要重新填写个人设置。
        """)

    with st.expander("🗂 数据管理", expanded=False):
        st.caption(f"本地数据文件：{core.DATA_FILE}")
        st.caption(f"饮食记录 {len(profile.get('meals_log', []))} 条 ｜ 消费记录 {len(profile.get('expenses', []))} 条")
        if st.button("清空全部本地记录", key="reset_all"):
            core.reset_data_file()
            for key in list(st.session_state.keys()):
                if key not in {"use_llm", "llm_agent"}:
                    del st.session_state[key]
            st.rerun()
