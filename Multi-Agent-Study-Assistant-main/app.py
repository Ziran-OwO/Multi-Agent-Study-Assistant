import streamlit as st
from dotenv import load_dotenv
from agent_handler import StudyAssistantHandler
from config import ConfigManager
from datetime import datetime
import os
import json
import re

# Load environment variables
load_dotenv()

# Page configuration
st.set_page_config(page_title="AI Study Assistant", layout="wide", page_icon="📚")

# ── Auto-scroll helper ──
def auto_scroll():
    """Inject JavaScript to auto-scroll the page to the bottom."""
    st.markdown(
        '<script>window.scrollTo(0, document.body.scrollHeight);</script>',
        unsafe_allow_html=True
    )

# ── Value translation mappings ──
KNOWLEDGE_LEVEL_CN = {
    "beginner": "初学者",
    "intermediate": "中级",
    "advanced": "高级",
    "expert": "专家",
    "初学者": "初学者",
    "中级": "中级",
    "高级": "高级",
    "专家": "专家"
}

LEARNING_STYLE_CN = {
    "visual": "视觉型",
    "auditory": "听觉型",
    "kinesthetic": "动觉型",
    "reading_writing": "读写型",
    "mixed": "混合型",
    "视觉型": "视觉型",
    "听觉型": "听觉型",
    "动觉型": "动觉型",
    "读写型": "读写型",
    "混合型": "混合型"
}

LEARNING_PACE_CN = {
    "fast": "快速",
    "steady": "稳定",
    "flexible": "灵活",
    "快速": "快速",
    "稳定": "稳定",
    "灵活": "灵活"
}

def translate_profile_value(key, value):
    """Translate English profile values to Chinese."""
    if not value:
        return value
    if key == "knowledge_level":
        return KNOWLEDGE_LEVEL_CN.get(value, value)
    elif key == "learning_style":
        return LEARNING_STYLE_CN.get(value, value)
    elif key == "learning_pace":
        return LEARNING_PACE_CN.get(value, value)
    return value

# ── Profile persistence ──
PROFILES_FILE = "./saved_profiles.json"

def load_saved_profiles():
    """Load saved profiles from file."""
    if os.path.exists(PROFILES_FILE):
        try:
            with open(PROFILES_FILE, 'r', encoding='utf-8') as f:
                return json.load(f)
        except (json.JSONDecodeError, IOError):
            return {}
    return {}

def save_profile_to_file(profile, profile_name=""):
    """Save a profile to the persistent storage."""
    profiles = load_saved_profiles()
    if not profile_name:
        profile_name = f"{profile.get('topic', '未命名')}_{datetime.now().strftime('%m%d_%H%M')}"
    profiles[profile_name] = {
        "profile": profile,
        "saved_at": datetime.now().isoformat()
    }
    with open(PROFILES_FILE, 'w', encoding='utf-8') as f:
        json.dump(profiles, f, ensure_ascii=False, indent=2)
    return profile_name

# Custom CSS for better styling
st.markdown("""
<style>
    .stTabs [data-baseweb="tab-list"] {
        gap: 8px;
    }
    .stTabs [data-baseweb="tab"] {
        padding: 10px 16px;
        border-radius: 8px 8px 0 0;
    }
    .stMetric {
        background-color: #f0f2f6;
        padding: 12px;
        border-radius: 8px;
    }
    .stExpander {
        border: 1px solid #e0e0e0;
        border-radius: 8px;
    }
    div[data-testid="stStatus"] {
        border-radius: 8px;
    }
    .stButton>button {
        border-radius: 8px;
    }
    /* Phase card styling */
    .phase-card {
        background: linear-gradient(135deg, #f8f9fa 0%, #e9ecef 100%);
        border-left: 4px solid #00b4d8;
        border-radius: 0 12px 12px 0;
        padding: 20px 24px;
        margin: 16px 0;
        box-shadow: 0 2px 8px rgba(0,0,0,0.06);
    }
    .phase-card h4 {
        color: #0077b6;
        margin: 0 0 8px 0;
        font-size: 1.1em;
    }
    .phase-card .phase-desc {
        color: #495057;
        margin: 8px 0;
        line-height: 1.6;
    }
    .phase-card .phase-meta {
        display: flex;
        gap: 16px;
        margin-top: 12px;
        font-size: 0.9em;
        color: #6c757d;
    }
    .phase-card .phase-meta span {
        background: #ffffff;
        padding: 2px 10px;
        border-radius: 12px;
        border: 1px solid #dee2e6;
    }
    /* Weekly plan card */
    .week-card {
        background: #ffffff;
        border: 1px solid #e0e0e0;
        border-radius: 12px;
        padding: 16px 20px;
        margin: 10px 0;
        transition: box-shadow 0.2s;
    }
    .week-card:hover {
        box-shadow: 0 4px 12px rgba(0,0,0,0.08);
    }
    .week-card h5 {
        color: #0077b6;
        margin: 0 0 8px 0;
    }
    /* Checkpoint styling */
    .checkpoint-item {
        display: flex;
        align-items: flex-start;
        gap: 12px;
        padding: 12px 16px;
        margin: 8px 0;
        background: #f0f7ff;
        border-radius: 10px;
        border: 1px solid #b8daff;
    }
    .checkpoint-item .cp-icon {
        font-size: 1.2em;
        min-width: 28px;
        text-align: center;
    }
    .checkpoint-item .cp-text {
        color: #333;
        line-height: 1.5;
    }
    /* Milestone badge */
    .milestone-badge {
        display: inline-block;
        background: linear-gradient(135deg, #28a745, #20c997);
        color: white;
        padding: 6px 16px;
        border-radius: 20px;
        font-size: 0.9em;
        margin-top: 8px;
    }
    /* Objective list */
    .obj-list {
        list-style: none;
        padding: 0;
        margin: 8px 0;
    }
    .obj-list li {
        padding: 4px 0;
        padding-left: 20px;
        position: relative;
        color: #333;
    }
    .obj-list li::before {
        content: "▸";
        color: #00b4d8;
        position: absolute;
        left: 0;
        font-weight: bold;
    }
    /* Profile card in sidebar */
    .profile-card {
        background: #f8f9fa;
        border-radius: 10px;
        padding: 12px;
        margin: 8px 0;
    }
    /* Quiz result card */
    .quiz-result-correct {
        background: #d4edda;
        border-left: 4px solid #28a745;
        border-radius: 0 8px 8px 0;
        padding: 12px 16px;
        margin: 8px 0;
    }
    .quiz-result-wrong {
        background: #f8d7da;
        border-left: 4px solid #dc3545;
        border-radius: 0 8px 8px 0;
        padding: 12px 16px;
        margin: 8px 0;
    }
</style>
""", unsafe_allow_html=True)

st.title("📚 多智能体AI学习助手")
st.markdown("基于AI智能体的个性化学习 - 学习分析、路线规划、智能测验、RAG辅导！")

# Initialize config manager
config_manager = ConfigManager()

# Sidebar configuration
with st.sidebar:
    st.header("⚙️ 配置")

    # Provider selection
    provider = st.selectbox(
        "AI 提供商",
        ["groq", "openai"],
        index=0,
        help="Groq 免费且快速。OpenAI 需要付费API密钥。"
    )

# Model selection based on provider
    if provider == "groq":
        model_options = ["llama-3.3-70b-versatile", "llama-3.1-70b-versatile", "mixtral-8x7b-32768"]
        selected_model = st.selectbox("选择模型", model_options, index=0)
    else:
        model_options = ["gpt-4o", "gpt-4-turbo", "gpt-4o-mini", "gpt-3.5-turbo",
                         "mimo-v2.5-pro","mimo-v2.5","mimo-v2-omni","mimo-v2-flash"]
        selected_model = st.selectbox("选择模型", model_options, index=0)
    st.divider()

    st.subheader("📖 关于")
    st.markdown("""
    本AI学习助手使用多个专业智能体来：
    - **分析** 你的学习需求
    - **创建** 个性化学习路线
    - **生成** 定制测验题目
    - **辅导** 解答你的问题
    - **查找** 最佳学习资源

    **Groq**: 免费、快速推理（推荐）
    **OpenAI**: 需要付费API密钥
    """)

# Initialize session state
if "step" not in st.session_state:
    st.session_state.step = 1
if "subject_category" not in st.session_state:
    st.session_state.subject_category = None
if "topic" not in st.session_state:
    st.session_state.topic = None
if "knowledge_level" not in st.session_state:
    st.session_state.knowledge_level = None
if "learning_goal" not in st.session_state:
    st.session_state.learning_goal = None
if "time_available" not in st.session_state:
    st.session_state.time_available = None
if "learning_style" not in st.session_state:
    st.session_state.learning_style = None
if "student_analysis" not in st.session_state:
    st.session_state.student_analysis = None
if "learning_roadmap" not in st.session_state:
    st.session_state.learning_roadmap = None
if "learning_resources" not in st.session_state:
    st.session_state.learning_resources = None
if "handler" not in st.session_state:
    st.session_state.handler = None
if "uploaded_files_count" not in st.session_state:
    st.session_state.uploaded_files_count = 0
# Profiling conversation state
if "profiling_messages" not in st.session_state:
    st.session_state.profiling_messages = []
if "student_profile" not in st.session_state:
    st.session_state.student_profile = {}
if "profiling_complete" not in st.session_state:
    st.session_state.profiling_complete = False

# Category display names
category_display = {
    "programming": "💻 编程开发",
    "mathematics": "🔢 数学",
    "science": "🔬 自然科学",
    "languages": "🌍 语言学习",
    "business": "💼 商业管理",
    "test_preparation": "📝 考试备考"
}

# Step 1: Choose Subject Category
if st.session_state.step == 1:
    st.header("第一步：选择学科类别")

    categories = config_manager.get_all_subject_categories()

    cols = st.columns(3)
    for i, category in enumerate(categories):
        with cols[i % 3]:
            display_name = category_display.get(category, category.title())
            if st.button(display_name, use_container_width=True, key=f"cat_{category}"):
                st.session_state.subject_category = category
                st.session_state.step = 2
                st.rerun()

    # Show saved profiles
    saved_profiles = load_saved_profiles()
    if saved_profiles:
        st.divider()
        st.subheader("📂 历史学习画像")
        st.write("选择一个已保存的画像，快速进入学习：")
        for name, data in saved_profiles.items():
            profile = data.get("profile", {})
            saved_at = data.get("saved_at", "")[:10]
            col_info, col_btn = st.columns([3, 1])
            with col_info:
                st.write(f"**{name}** | 主题: {profile.get('topic', '未设置')} | 保存于: {saved_at}")
            with col_btn:
                if st.button("加载", key=f"load_{name}"):
                    st.session_state.student_profile = profile
                    st.session_state.profiling_complete = True
                    st.session_state.subject_category = profile.get("subject_category", st.session_state.subject_category or "programming")
                    st.session_state.step = 2
                    st.rerun()

# Step 2: Conversational Student Profiling
elif st.session_state.step == 2:
    st.header("第二步：构建你的学习画像")
    st.subheader(f"学科类别：{category_display.get(st.session_state.subject_category, st.session_state.subject_category)}")

    # Initialize handler for profiling if not exists
    if not st.session_state.handler:
        st.session_state.handler = StudyAssistantHandler(
            topic="",
            subject_category=st.session_state.subject_category,
            knowledge_level="",
            learning_goal="",
            time_available="",
            learning_style="",
            model_name=selected_model,
            provider=provider
        )

    # Initialize profiling conversation with initial message
    if not st.session_state.profiling_messages:
        initial_msg = st.session_state.handler.get_profiling_initial_message()
        st.session_state.profiling_messages.append({
            "role": "assistant",
            "content": initial_msg
        })

    # Display current profile summary in sidebar
    with st.sidebar:
        st.divider()
        st.subheader("📋 当前画像")
        if st.session_state.student_profile:
            key_display = {
                "topic": "学习主题",
                "knowledge_level": "知识水平",
                "learning_goal": "学习目标",
                "learning_style": "学习风格",
                "time_available": "可用时间",
                "weak_points": "薄弱环节",
                "motivation": "学习动机",
                "prerequisites": "前置知识",
                "learning_pace": "学习节奏"
            }
            for key, value in st.session_state.student_profile.items():
                display_key = key_display.get(key, key.replace('_', ' '))
                translated = translate_profile_value(key, value)
                st.write(f"**{display_key}:** {translated}")
        else:
            st.write("*尚未收集信息*")

    # Chat interface
    chat_container = st.container()
    with chat_container:
        for msg in st.session_state.profiling_messages:
            with st.chat_message(msg["role"]):
                st.write(msg["content"])

    # Auto-scroll to show latest messages
    auto_scroll()

    # Chat input
    if not st.session_state.profiling_complete:
        if prompt := st.chat_input("请输入你的回复..."):
            # Add user message
            st.session_state.profiling_messages.append({
                "role": "user",
                "content": prompt
            })

            # Process with profiler agent
            with st.chat_message("user"):
                st.write(prompt)

            with st.chat_message("assistant"):
                with st.spinner("思考中..."):
                    result = st.session_state.handler.profile_conversation(
                        student_message=prompt,
                        conversation_history=st.session_state.profiling_messages,
                        current_profile=st.session_state.student_profile
                    )

                    # Update profile with extracted info
                    if result.get("extracted_info"):
                        st.session_state.student_profile.update(result["extracted_info"])

                    # Display response
                    response = result.get("response_to_student", "正在处理你的回复...")
                    st.write(response)

                    # Add assistant message to history
                    st.session_state.profiling_messages.append({
                        "role": "assistant",
                        "content": response
                    })

                    # Check if profiling is complete
                    if result.get("profile_complete", False):
                        st.session_state.profiling_complete = True
                        # Save profile automatically
                        save_profile_to_file(st.session_state.student_profile)
                        st.rerun()

            st.rerun()

    # Show confirmation when profiling is complete
    if st.session_state.profiling_complete:
        st.divider()
        st.success("✅ 画像收集完成！")

        # Display collected profile
        st.subheader("📊 你的学习画像")
        profile = st.session_state.student_profile

        col1, col2 = st.columns(2)
        with col1:
            st.write(f"**🎯 学习主题：** {profile.get('topic', '未设置')}")
            st.write(f"**📚 知识水平：** {translate_profile_value('knowledge_level', profile.get('knowledge_level', '未设置'))}")
            st.write(f"**🏆 学习目标：** {profile.get('learning_goal', '未设置')}")
            st.write(f"**⏰ 可用时间：** {profile.get('time_available', '未设置')}")
        with col2:
            st.write(f"**🧠 学习风格：** {translate_profile_value('learning_style', profile.get('learning_style', '未设置'))}")
            st.write(f"**⚠️ 薄弱环节：** {profile.get('weak_points', '未设置')}")
            st.write(f"**💡 学习动机：** {profile.get('motivation', '未设置')}")
            st.write(f"**📖 前置知识：** {profile.get('prerequisites', '未设置')}")
            st.write(f"**🚀 学习节奏：** {translate_profile_value('learning_pace', profile.get('learning_pace', '未设置'))}")

        # Auto-scroll to show the completion section
        auto_scroll()

        col_back, col_next = st.columns([1, 5])
        with col_back:
            if st.button("← 返回", type="secondary"):
                st.session_state.step = 1
                st.rerun()
        with col_next:
            col_confirm, col_edit = st.columns(2)
            with col_confirm:
                if st.button("✅ 确认并开始学习", type="primary"):
                    # Set the profile data for the handler
                    st.session_state.topic = profile.get('topic', '')
                    st.session_state.knowledge_level = profile.get('knowledge_level', 'beginner')
                    st.session_state.learning_goal = profile.get('learning_goal', '')
                    st.session_state.time_available = profile.get('time_available', '每周3-5小时')
                    st.session_state.learning_style = profile.get('learning_style', 'mixed')
                    # Reinitialize handler with complete profile
                    st.session_state.handler = StudyAssistantHandler(
                        topic=st.session_state.topic,
                        subject_category=st.session_state.subject_category,
                        knowledge_level=st.session_state.knowledge_level,
                        learning_goal=st.session_state.learning_goal,
                        time_available=st.session_state.time_available,
                        learning_style=st.session_state.learning_style,
                        model_name=selected_model,
                        provider=provider
                    )
                    st.session_state.step = 3
                    st.rerun()
            with col_edit:
                if st.button("✏️ 修改画像"):
                    st.session_state.profiling_complete = False
                    st.session_state.profiling_messages.append({
                        "role": "assistant",
                        "content": "好的！你想修改哪些方面？请告诉我需要更新的内容。"
                    })
                    st.rerun()

# Step 3: Generate Analysis and Roadmap
elif st.session_state.step == 3:
    st.header("正在创建你的个性化学习计划")
    st.subheader(f"学习主题：{st.session_state.topic}")

    # Initialize handler
    if not st.session_state.handler:
        st.session_state.handler = StudyAssistantHandler(
            topic=st.session_state.topic,
            subject_category=st.session_state.subject_category,
            knowledge_level=st.session_state.knowledge_level,
            learning_goal=st.session_state.learning_goal,
            time_available=st.session_state.time_available,
            learning_style=st.session_state.learning_style,
            model_name=selected_model,
            provider=provider
        )

    # Analyze student with streaming display
    if not st.session_state.student_analysis:
        with st.status("正在分析你的学习需求...", expanded=True) as status:
            status.update(label="正在创建学生画像...", state="running")
            analysis_placeholder = st.empty()
            full_analysis = ""
            for chunk in st.session_state.handler.analyze_student_stream():
                full_analysis += chunk
                analysis_placeholder.markdown(full_analysis)
            status.update(label="分析完成！", state="complete")

    # Create roadmap
    if st.session_state.student_analysis and not st.session_state.learning_roadmap:
        roadmap_results = st.session_state.handler.create_roadmap(
            st.session_state.student_analysis
        )

    # Find resources
    if st.session_state.learning_roadmap and not st.session_state.learning_resources:
        resource_results = st.session_state.handler.find_resources()

    # Move to dashboard when complete
    if (st.session_state.student_analysis and
        st.session_state.learning_roadmap and
        st.session_state.learning_resources):
        st.session_state.step = 4
        st.rerun()

# Step 4: Learning Dashboard
elif st.session_state.step == 4:
    st.header("🎯 你的学习仪表盘")

    # Display profile in sidebar
    with st.sidebar:
        st.divider()
        st.subheader("📋 你的画像")
        profile = st.session_state.student_profile
        if profile:
            st.write(f"**🎯 主题：** {profile.get('topic', st.session_state.topic)}")
            st.write(f"**📚 水平：** {translate_profile_value('knowledge_level', profile.get('knowledge_level', st.session_state.knowledge_level))}")
            st.write(f"**🧠 风格：** {translate_profile_value('learning_style', profile.get('learning_style', st.session_state.learning_style))}")
            st.write(f"**🚀 节奏：** {translate_profile_value('learning_pace', profile.get('learning_pace', '未设置'))}")
            if st.button("✏️ 更新画像"):
                st.session_state.step = 2
                st.session_state.profiling_complete = False
                st.rerun()

    # Create tabs for different features
    tab1, tab2, tab3, tab4, tab5, tab6, tab7, tab8, tab9 = st.tabs([
        "📋 学习路线",
        "📚 学习资源",
        "🎯 资源工坊",
        "❓ 智能测验",
        "🤖 AI辅导",
        "📄 文档问答",
        "📊 学习评估",
        "🧠 复习系统",
        "⏱️ 番茄钟"
    ])
    
    # Tab 1: Learning Roadmap
    with tab1:
        st.subheader("你的个性化学习路线")

        col1, col2 = st.columns([3, 1])
        with col1:
            level_cn = translate_profile_value('knowledge_level', st.session_state.knowledge_level)
            style_cn = translate_profile_value('learning_style', st.session_state.learning_style)
            st.info(f"**主题：** {st.session_state.topic} | **水平：** {level_cn} | **风格：** {style_cn}")
        with col2:
            if st.button("🔄 重新生成路线"):
                st.session_state.learning_roadmap = None
                st.session_state.learning_roadmap_text = None
                roadmap_results = st.session_state.handler.create_roadmap(
                    st.session_state.student_analysis
                )
                st.rerun()

        # Display structured roadmap if available
        roadmap_data = st.session_state.get("learning_roadmap")
        roadmap_text = st.session_state.get("learning_roadmap_text")

        if roadmap_data and isinstance(roadmap_data, dict):
            # Structured display with beautiful cards
            st.markdown(f"### {roadmap_data.get('roadmap_title', '学习路线')}")

            # Overview section
            col_overview1, col_overview2 = st.columns([2, 1])
            with col_overview1:
                st.markdown(f"**总时长：** {roadmap_data.get('total_duration', '未设置')}")
                overview_text = roadmap_data.get('overview', '')
                if overview_text:
                    st.markdown(f"> {overview_text}")
            with col_overview2:
                total_phases = len(roadmap_data.get('phases', []))
                st.metric("学习阶段", f"{total_phases} 个")

            st.divider()

            # Display phases with styled cards
            phase_colors = ["#0077b6", "#0096c7", "#00b4d8", "#48cae4", "#90e0ef", "#ade8f4", "#caf0f8"]
            phase_icons = ["foundation", "building", "rocket", "trophy", "star", "diamond", "crown"]

            for i, phase in enumerate(roadmap_data.get('phases', [])):
                phase_num = phase.get('phase_number', i + 1)
                phase_title = phase.get('title', '未命名')
                phase_desc = phase.get('description', '')
                est_time = phase.get('estimated_time', '未设置')
                color = phase_colors[i % len(phase_colors)]

                # Phase card HTML
                objectives_html = ""
                if phase.get('objectives'):
                    obj_items = "".join(f"<li>{obj}</li>" for obj in phase['objectives'])
                    objectives_html = f"<div style='margin-top:10px;'><strong>🎯 学习目标：</strong><ul class='obj-list' style='margin:4px 0;'>{obj_items}</ul></div>"

                concepts_html = ""
                if phase.get('key_concepts'):
                    concept_items = "".join(f"<li>{c}</li>" for c in phase['key_concepts'])
                    concepts_html = f"<div style='margin-top:8px;'><strong>📌 核心概念：</strong><ul class='obj-list' style='margin:4px 0;'>{concept_items}</ul></div>"

                milestone_html = ""
                if phase.get('milestone'):
                    milestone_html = f"<div style='margin-top:10px;'><span class='milestone-badge'>🏆 {phase['milestone']}</span></div>"

                practice_html = ""
                if phase.get('practice_suggestions'):
                    practice_items = "".join(f"<li>{p}</li>" for p in phase['practice_suggestions'])
                    practice_html = f"<div style='margin-top:8px;'><strong>✏️ 练习建议：</strong><ul class='obj-list' style='margin:4px 0;'>{practice_items}</ul></div>"

                resources_html = ""
                if phase.get('recommended_resources'):
                    res_items = ""
                    for res in phase['recommended_resources'][:3]:
                        res_type = res.get('type', '资源').upper()
                        res_desc = res.get('description', '')
                        res_items += f"<li><strong>[{res_type}]</strong> {res_desc}</li>"
                    resources_html = f"<div style='margin-top:8px;'><strong>📚 推荐资源：</strong><ul class='obj-list' style='margin:4px 0;'>{res_items}</ul></div>"

                st.markdown(f"""
                <div class="phase-card" style="border-left-color: {color};">
                    <h4 style="color: {color};">阶段 {phase_num}：{phase_title}</h4>
                    <p class="phase-desc">{phase_desc}</p>
                    <div class="phase-meta">
                        <span>⏱️ {est_time}</span>
                        {f'<span>📌 {len(phase.get("objectives", []))} 个目标</span>' if phase.get('objectives') else ''}
                        {f'<span>📖 {len(phase.get("key_concepts", []))} 个概念</span>' if phase.get('key_concepts') else ''}
                    </div>
                    {objectives_html}
                    {concepts_html}
                    {milestone_html}
                    {practice_html}
                    {resources_html}
                </div>
                """, unsafe_allow_html=True)

            # Weekly schedule - enhanced display
            weekly = roadmap_data.get('weekly_schedule')
            if weekly:
                st.divider()
                st.markdown("### 📅 每周学习计划")

                # Parse weekly schedule for better display
                if isinstance(weekly, str):
                    # Try to parse structured weekly schedule
                    lines = [l.strip() for l in weekly.split('\n') if l.strip()]
                    current_week = ""
                    week_tasks = []

                    for line in lines:
                        # Check if it's a week header
                        if any(kw in line.lower() for kw in ['周', 'week', '第', 'weekend']) or line.startswith('#') or line.startswith('**'):
                            if current_week and week_tasks:
                                tasks_html = "".join(f"<li>{t}</li>" for t in week_tasks)
                                st.markdown(f"""
                                <div class="week-card">
                                    <h5>📅 {current_week}</h5>
                                    <ul style="margin:4px 0;">{tasks_html}</ul>
                                </div>
                                """, unsafe_allow_html=True)
                            current_week = line.replace('#', '').replace('*', '').strip()
                            week_tasks = []
                        elif line.startswith('-') or line.startswith('•') or line.startswith('*'):
                            week_tasks.append(line.lstrip('-•* '))
                        elif line:
                            week_tasks.append(line)

                    # Last week
                    if current_week and week_tasks:
                        tasks_html = "".join(f"<li>{t}</li>" for t in week_tasks)
                        st.markdown(f"""
                        <div class="week-card">
                            <h5>📅 {current_week}</h5>
                            <ul style="margin:4px 0;">{tasks_html}</ul>
                        </div>
                        """, unsafe_allow_html=True)
                    elif not current_week and week_tasks:
                        # No week headers found, display as-is in a card
                        tasks_html = "".join(f"<li>{t}</li>" for t in week_tasks)
                        st.markdown(f"""
                        <div class="week-card">
                            <h5>📅 每周计划</h5>
                            <ul style="margin:4px 0;">{tasks_html}</ul>
                        </div>
                        """, unsafe_allow_html=True)
                    else:
                        st.markdown(weekly)
                else:
                    st.markdown(str(weekly))

            # Checkpoints - enhanced display
            checkpoints = roadmap_data.get('checkpoints')
            if checkpoints:
                st.divider()
                st.markdown("### 🎯 学习检查点")
                st.write("完成以下检查点，确保学习进度：")

                cp_icons = ["✅", "📋", "🔬", "📝", "🏆", "⭐", "🎯", "💡"]
                for i, checkpoint in enumerate(checkpoints):
                    icon = cp_icons[i % len(cp_icons)]
                    st.markdown(f"""
                    <div class="checkpoint-item">
                        <span class="cp-icon">{icon}</span>
                        <span class="cp-text">{checkpoint}</span>
                    </div>
                    """, unsafe_allow_html=True)

            # Today's Recommendation
            st.divider()
            st.markdown("### 🌟 今日推荐")
            phases = roadmap_data.get('phases', [])
            if phases:
                first_phase = phases[0]
                col_rec1, col_rec2 = st.columns([2, 1])
                with col_rec1:
                    st.markdown(f"**从这里开始：** {first_phase.get('title', '第一阶段')}")
                    st.markdown(f"**重点：** {first_phase.get('description', '')}")
                    if first_phase.get('objectives'):
                        st.markdown("**今日目标：**")
                        for obj in first_phase['objectives'][:3]:
                            st.markdown(f"- {obj}")
                with col_rec2:
                    if first_phase.get('estimated_time'):
                        st.metric("预计时长", first_phase['estimated_time'])
                    if first_phase.get('recommended_resources'):
                        st.markdown("**推荐资源：**")
                        for res in first_phase['recommended_resources'][:2]:
                            st.markdown(f"- [{res.get('type', '资源').upper()}] {res.get('description', '')}")
        elif roadmap_text:
            # Fallback to text display
            st.markdown(roadmap_text)
        else:
            st.warning("尚未生成学习路线。点击'重新生成路线'按钮创建。")

        with st.expander("📊 查看学生分析"):
            st.markdown(st.session_state.student_analysis)

        # Download button
        download_content = roadmap_text if roadmap_text else json.dumps(roadmap_data, ensure_ascii=False, indent=2) if roadmap_data else "暂无路线数据"
        st.download_button(
            label="📥 下载学习路线",
            data=f"# 学习路线: {st.session_state.topic}\n\n{download_content}",
            file_name=f"roadmap_{st.session_state.topic.replace(' ', '_')}.md",
            mime="text/markdown"
        )

    # Tab 2: Resources
    with tab2:
        st.subheader("推荐学习资源")

        if st.button("🔄 查找新资源"):
            st.session_state.learning_resources = None
            resource_results = st.session_state.handler.find_resources()
            st.rerun()

        st.markdown(st.session_state.learning_resources)

        st.download_button(
            label="📥 下载资源列表",
            data=f"# 学习资源: {st.session_state.topic}\n\n{st.session_state.learning_resources}",
            file_name=f"resources_{st.session_state.topic.replace(' ', '_')}.md",
            mime="text/markdown"
        )

    # Tab 3: Resource Workshop (Multi-modal Resource Generation)
    with tab3:
        st.subheader("🎯 资源工坊")
        st.write("生成各种类型的个性化学习材料")

        # Resource type cards
        col1, col2, col3 = st.columns(3)

        with col1:
            # Mind Map Card
            with st.container():
                st.markdown("### 🗺️ 知识思维导图")
                st.write("生成可视化思维导图，梳理知识结构")
                focus_area = st.text_input("重点领域（可选）", key="mindmap_focus",
                                          placeholder="例如：核心概念")
                if st.button("生成思维导图", key="gen_mindmap", use_container_width=True):
                    with st.spinner("正在生成思维导图..."):
                        mindmap_result = st.session_state.handler.generate_mindmap(focus_area)
                        st.session_state.current_mindmap = mindmap_result["mindmap"]
                        st.rerun()

        with col2:
            # Code Case Card
            with st.container():
                st.markdown("### 💻 代码实操案例")
                st.write("生成带注释的编程练习和解释")
                language = st.selectbox("编程语言",
                                       ["Python", "Java", "C++", "JavaScript"],
                                       key="code_lang")
                if st.button("生成代码案例", key="gen_code", use_container_width=True):
                    with st.spinner("正在生成代码案例..."):
                        code_result = st.session_state.handler.generate_code_case(language)
                        st.session_state.current_code_case = code_result["code_case"]
                        st.rerun()

        with col3:
            # PPT Card
            with st.container():
                st.markdown("### 📊 学习PPT")
                st.write("生成结构化的演示文稿内容")
                num_slides = st.slider("幻灯片数量", 5, 20, 10, key="ppt_slides")
                if st.button("生成PPT内容", key="gen_ppt", use_container_width=True):
                    with st.spinner("正在生成演示文稿..."):
                        ppt_result = st.session_state.handler.generate_ppt_content(num_slides)
                        st.session_state.current_ppt = ppt_result["ppt_content"]
                        st.session_state.current_ppt_bytes = ppt_result.get("ppt_bytes")
                        st.rerun()

        st.divider()

        # Display generated content
        if "current_mindmap" in st.session_state and st.session_state.current_mindmap:
            st.subheader("🗺️ 生成的思维导图")
            st.code(st.session_state.current_mindmap, language="mermaid")
            st.info("复制上面的Mermaid代码，粘贴到Mermaid渲染器中可视化。")
            if st.button("清除思维导图"):
                st.session_state.current_mindmap = None
                st.rerun()

        if "current_code_case" in st.session_state and st.session_state.current_code_case:
            st.subheader("💻 生成的代码案例")
            st.markdown(st.session_state.current_code_case)

            st.divider()
            st.subheader("🧪 代码实操区")
            st.write("在下方编辑代码并运行查看结果")

            # Extract code from the generated case for pre-filling
            import re
            code_blocks = re.findall(r'```(?:python|py)?\n(.*?)```', st.session_state.current_code_case, re.DOTALL)
            default_code = code_blocks[0].strip() if code_blocks else "# 在这里编写你的代码\nprint('Hello, World!')"

            run_lang = st.selectbox("运行语言", ["Python"], key="run_lang", index=0)

            code_editor = st.text_area(
                "编辑代码",
                value=default_code,
                height=250,
                key="code_editor"
            )

            col_run, col_clear = st.columns([1, 1])
            with col_run:
                if st.button("▶️ 运行代码", type="primary", key="run_code"):
                    if run_lang == "Python":
                        import subprocess
                        import tempfile
                        with st.spinner("正在运行..."):
                            try:
                                # Write code to temp file
                                with tempfile.NamedTemporaryFile(mode='w', suffix='.py', delete=False, encoding='utf-8') as f:
                                    f.write(code_editor)
                                    temp_path = f.name

                                result = subprocess.run(
                                    ['python', temp_path],
                                    capture_output=True,
                                    text=True,
                                    timeout=10,
                                    encoding='utf-8'
                                )

                                os.remove(temp_path)

                                if result.stdout:
                                    st.success("运行输出：")
                                    st.code(result.stdout, language="text")
                                if result.stderr:
                                    st.error("错误输出：")
                                    st.code(result.stderr, language="text")
                                if not result.stdout and not result.stderr:
                                    st.info("代码运行完成，无输出。")
                            except subprocess.TimeoutExpired:
                                st.error("运行超时（10秒限制）。请检查是否有死循环。")
                            except Exception as e:
                                st.error(f"运行失败：{str(e)}")
                    else:
                        st.warning("目前仅支持 Python 代码在线运行。")

            with col_clear:
                if st.button("🗑️ 清除代码案例", key="clear_code"):
                    st.session_state.current_code_case = None
                    st.rerun()

        if "current_ppt" in st.session_state and st.session_state.current_ppt:
            st.subheader("📊 生成的演示文稿")
            if "current_ppt_bytes" in st.session_state and st.session_state.current_ppt_bytes:
                st.download_button(
                    label="📥 下载PPT文件",
                    data=st.session_state.current_ppt_bytes,
                    file_name=f"学习PPT_{st.session_state.topic.replace(' ', '_')}.pptx",
                    mime="application/vnd.openxmlformats-officedocument.presentationml.presentation"
                )
                with st.expander("查看PPT内容详情"):
                    st.markdown(st.session_state.current_ppt)
            else:
                st.markdown(st.session_state.current_ppt)
            if st.button("清除演示文稿"):
                st.session_state.current_ppt = None
                st.session_state.current_ppt_bytes = None
                st.rerun()

    # Tab 4: Quiz Generator
    with tab4:
        st.subheader("生成练习测验")

        col1, col2, col3 = st.columns(3)
        with col1:
            difficulty = st.selectbox(
                "难度等级",
                ["beginner", "intermediate", "advanced"],
                index=1,
                format_func=lambda x: {"beginner": "初级", "intermediate": "中级", "advanced": "高级"}[x]
            )
        with col2:
            num_questions = st.slider("题目数量", 5, 20, 10)
        with col3:
            focus_areas = st.text_input(
                "重点领域（可选）",
                placeholder="例如：循环、函数"
            )

        if st.button("🎲 生成测验", type="primary"):
            with st.spinner("正在生成测验..."):
                quiz_results = st.session_state.handler.generate_quiz(
                    difficulty_level=difficulty,
                    focus_areas=focus_areas if focus_areas else "general",
                    num_questions=num_questions
                )
                st.session_state.current_quiz = quiz_results["quiz"]
                st.session_state.current_quiz_data = quiz_results.get("quiz_data")
                st.session_state.quiz_submitted = False
                st.session_state.quiz_answers = {}
            st.rerun()

        if "current_quiz" in st.session_state and st.session_state.current_quiz:
            quiz_data = st.session_state.get("current_quiz_data")

            if quiz_data and "questions" in quiz_data:
                st.markdown(f"### {quiz_data.get('quiz_title', '测验')}")

                # Show questions with radio buttons
                for q in quiz_data["questions"]:
                    q_num = q["number"]
                    st.markdown(f"**第{q_num}题：{q['question']}**")

                    if q["type"] in ["choice", "judgment"] and q.get("options"):
                        # Show as radio buttons
                        user_answer = st.radio(
                            f"选择答案：",
                            q["options"],
                            key=f"quiz_q_{q_num}",
                            index=None,
                            label_visibility="collapsed"
                        )
                        if user_answer:
                            st.session_state.quiz_answers[q_num] = user_answer
                    elif q["type"] == "short_answer":
                        # Show as text input
                        user_answer = st.text_input(
                            "你的答案：",
                            key=f"quiz_q_{q_num}",
                            placeholder="请输入你的答案"
                        )
                        if user_answer:
                            st.session_state.quiz_answers[q_num] = user_answer

                    st.divider()

                # Submit button
                if st.button("📝 提交测验", type="primary", key="submit_quiz"):
                    st.session_state.quiz_submitted = True
                    st.rerun()

                # Show results after submission
                if st.session_state.get("quiz_submitted", False):
                    st.markdown("---")
                    st.markdown("## 📊 测验结果")

                    correct_count = 0
                    total = len(quiz_data["questions"])

                    # First pass: evaluate all answers
                    quiz_results = []
                    for q in quiz_data["questions"]:
                        q_num = q["number"]
                        user_ans = st.session_state.quiz_answers.get(q_num, "")
                        correct_ans = q["correct_answer"]

                        is_correct = False
                        ai_feedback = ""
                        short_answer_score = None

                        if q["type"] == "choice":
                            if user_ans and len(user_ans) > 0:
                                user_letter = user_ans[0].upper()
                                is_correct = user_letter == correct_ans.upper()
                        elif q["type"] == "judgment":
                            is_correct = user_ans == correct_ans
                        elif q["type"] == "short_answer":
                            # Use AI-based semantic evaluation with 4-level scoring
                            short_answer_score = 0  # 0-3 scale
                            if user_ans:
                                with st.spinner(f"正在评估第{q_num}题答案..."):
                                    try:
                                        eval_agent = st.session_state.handler.agents.tutor_agent()
                                        eval_prompt = f"""请对以下简答题进行评分，不要追求逐字匹配，而是判断语义正确程度。

题目：{q['question']}
标准答案：{correct_ans}
学生答案：{user_ans}
参考解析：{q.get('explanation', '')}

评分标准：
3分：完全正确，核心要点都答到，表述清晰
2分：大部分正确，有小的遗漏或表述不够准确
1分：部分正确，有明显错误或重要遗漏
0分：完全错误、答非所问或未作答

请只回复以下JSON格式：
{{"score": 0, "feedback": "简短的评价（一句话）"}}

注意：
- score 只能是 0、1、2、3 中的一个整数
- 关注核心含义是否正确，不要因为表述方式不同扣分
- 如果学生答案包含了关键概念但有小遗漏，给2分"""
                                        eval_resp = eval_agent.run(eval_prompt, stream=False)
                                        eval_text = eval_resp.content
                                        # Parse JSON response
                                        json_match = re.search(r'\{[\s\S]*?\}', eval_text)
                                        if json_match:
                                            eval_result = json.loads(json_match.group())
                                            short_answer_score = eval_result.get("score", 0)
                                            short_answer_score = max(0, min(3, int(short_answer_score)))
                                            ai_feedback = eval_result.get("feedback", "")
                                        else:
                                            # Fallback to keyword matching
                                            short_answer_score = 3 if correct_ans.lower() in user_ans.lower() else 0
                                    except Exception:
                                        # Fallback to keyword matching
                                        short_answer_score = 3 if correct_ans.lower() in user_ans.lower() else 0
                            else:
                                short_answer_score = 0
                            is_correct = short_answer_score >= 2  # score 2 or 3 counts as correct

                        if is_correct:
                            correct_count += 1

                        quiz_results.append({
                            "q_num": q_num,
                            "question": q,
                            "user_ans": user_ans,
                            "correct_ans": correct_ans,
                            "is_correct": is_correct,
                            "ai_feedback": ai_feedback,
                            "short_answer_score": short_answer_score if q["type"] == "short_answer" else None
                        })

                    # Display results
                    score_labels = {3: "✅ 完全正确", 2: "🟡 大部分正确", 1: "🟠 部分正确", 0: "❌ 错误"}
                    for result in quiz_results:
                        q = result["question"]
                        q_num = result["q_num"]
                        is_correct = result["is_correct"]
                        sa_score = result.get("short_answer_score")

                        if q["type"] == "short_answer" and sa_score is not None:
                            label = score_labels.get(sa_score, "❌ 错误")
                            color = "quiz-result-correct" if sa_score >= 2 else "quiz-result-wrong"
                            st.markdown(f"""
                            <div class="{color}">
                                <strong>第{q_num}题：{label}（{sa_score}/3分）</strong>
                            </div>
                            """, unsafe_allow_html=True)
                        elif is_correct:
                            st.markdown(f"""
                            <div class="quiz-result-correct">
                                <strong>第{q_num}题：✅ 正确</strong>
                            </div>
                            """, unsafe_allow_html=True)
                        else:
                            st.markdown(f"""
                            <div class="quiz-result-wrong">
                                <strong>第{q_num}题：❌ 错误</strong>
                            </div>
                            """, unsafe_allow_html=True)

                        st.markdown(f"- **题目：** {q['question']}")
                        if result["user_ans"]:
                            st.markdown(f"- **你的答案：** {result['user_ans']}")
                        else:
                            st.markdown(f"- **你的答案：** 未作答")
                        st.markdown(f"- **正确答案：** {result['correct_ans']}")
                        if result["ai_feedback"]:
                            st.info(f"**AI评价：** {result['ai_feedback']}")
                        st.markdown(f"- **解析：** {q['explanation']}")
                        st.markdown(f"- **核心概念：** {q['key_concept']}")
                        st.divider()

                    # Summary - calculate weighted score with partial credit for short answers
                    total_score = 0
                    for result in quiz_results:
                        if result.get("short_answer_score") is not None:
                            total_score += result["short_answer_score"] / 3  # 0-1 scale
                        elif result["is_correct"]:
                            total_score += 1
                    score = int(total_score / total * 100) if total > 0 else 0
                    st.success(f"### 总分：{score}% （{correct_count}/{total} 完全正确）")

                    # Save wrong answers to spaced repetition system
                    wrong_count = 0
                    for result in quiz_results:
                        q = result["question"]
                        sa_score = result.get("short_answer_score")
                        # For short answers: save if score < 2 (partially wrong or completely wrong)
                        # For other types: save if incorrect
                        should_save = (sa_score is not None and sa_score < 2) if q["type"] == "short_answer" else not result["is_correct"]
                        if should_save:
                            wrong_count += 1
                            st.session_state.handler.add_wrong_answer_to_review(
                                question=q["question"],
                                answer=result["correct_ans"],
                                explanation=q.get("explanation", "")
                            )

                    if wrong_count > 0:
                        st.info(f"已将 {wrong_count} 道错题加入记忆复习系统，可在「复习系统」标签页中复习。")

                    # Auto-save quiz result
                    import time as _time
                    st.session_state.handler.record_quiz_result(
                        score=score,
                        total_questions=total,
                        correct_answers=correct_count,
                        time_taken=0,
                        difficulty=difficulty
                    )
                    st.info("测验结果已自动保存到学习评估中。")

                # Download button
                st.download_button(
                    label="📥 下载测验题目",
                    data=f"# 测验: {st.session_state.topic}\n\n{st.session_state.current_quiz}",
                    file_name=f"quiz_{st.session_state.topic.replace(' ', '_')}.md",
                    mime="text/markdown"
                )

                # Reset quiz button
                if st.button("🔄 重新生成测验", key="reset_quiz"):
                    st.session_state.current_quiz = None
                    st.session_state.current_quiz_data = None
                    st.session_state.quiz_submitted = False
                    st.session_state.quiz_answers = {}
                    st.rerun()

            else:
                # Fallback: show raw text if JSON parsing failed
                st.markdown(st.session_state.current_quiz)
                st.warning("测验数据解析失败，已显示原始文本。")
                st.download_button(
                    label="📥 下载测验",
                    data=f"# 测验: {st.session_state.topic}\n\n{st.session_state.current_quiz}",
                    file_name=f"quiz_{st.session_state.topic.replace(' ', '_')}.md",
                    mime="text/markdown"
                )

    # Tab 5: AI Tutor (Multi-turn Conversation)
    with tab5:
        st.subheader("向AI导师提问")
        st.write("获取个性化解答，包含图表、代码示例和追问支持。")

        # Initialize tutor conversation history
        if "tutor_messages" not in st.session_state:
            st.session_state.tutor_messages = []

        # Display conversation history
        for msg in st.session_state.tutor_messages:
            with st.chat_message(msg["role"]):
                st.markdown(msg["content"])

        # Chat input
        if prompt := st.chat_input("在这里输入你的问题..."):
            # Display user message
            with st.chat_message("user"):
                st.markdown(prompt)
            st.session_state.tutor_messages.append({"role": "user", "content": prompt})

            # Get tutor response with streaming
            with st.chat_message("assistant"):
                response_placeholder = st.empty()
                full_response = ""
                for chunk in st.session_state.handler.get_tutoring_stream(
                    student_question=prompt,
                    context="",
                    conversation_history=st.session_state.tutor_messages
                ):
                    full_response += chunk
                    response_placeholder.markdown(full_response + "▌")
                response_placeholder.markdown(full_response)
            st.session_state.tutor_messages.append({"role": "assistant", "content": full_response})

        # Clear conversation button
        if st.session_state.tutor_messages:
            if st.button("🗑️ 清除对话", key="clear_tutor"):
                st.session_state.tutor_messages = []
                st.rerun()

    # Tab 6: Document Q&A (RAG)
    with tab6:
        st.subheader("上传学习材料并提问")
        st.write("上传PDF或文本文件，使用RAG技术提问。")

        # File upload section
        col1, col2 = st.columns([2, 1])
        with col1:
            uploaded_files = st.file_uploader(
                "上传学习材料（PDF或TXT）",
                type=["pdf", "txt"],
                accept_multiple_files=True
            )

        with col2:
            if st.session_state.handler:
                doc_count = st.session_state.handler.get_document_count()
                st.metric("已加载文档", doc_count)

                if doc_count > 0 and st.button("🗑️ 清除所有文档"):
                    st.session_state.handler.clear_documents()
                    st.session_state.uploaded_files_count = 0
                    st.success("文档已清除！")
                    st.rerun()
        
        # Process uploaded files
        if uploaded_files:
            for uploaded_file in uploaded_files:
                # Save file temporarily
                temp_path = f"./temp_{uploaded_file.name}"
                with open(temp_path, "wb") as f:
                    f.write(uploaded_file.getbuffer())
                
                # Add to RAG
                file_type = "pdf" if uploaded_file.name.endswith(".pdf") else "text"
                success = st.session_state.handler.add_document_to_rag(temp_path, file_type)
                
                if success:
                    st.success(f"✅ 已加载: {uploaded_file.name}")
                    st.session_state.uploaded_files_count += 1
                else:
                    st.error(f"❌ 加载失败: {uploaded_file.name}")
                
                # Clean up temp file
                if os.path.exists(temp_path):
                    os.remove(temp_path)
        
        st.divider()
        
        # Question answering section
        if st.session_state.handler and st.session_state.handler.get_document_count() > 0:
            st.markdown("### 💡 关于文档提问")

            doc_question = st.text_area(
                "你想了解什么？",
                placeholder="例如：第3章的核心概念是什么？",
                height=100,
                key="doc_question"
            )

            if st.button("🔍 搜索文档", type="primary", disabled=not doc_question):
                with st.spinner("正在搜索文档..."):
                    answer = st.session_state.handler.query_documents(doc_question)
                    st.session_state.rag_answer = answer

            if "rag_answer" in st.session_state and st.session_state.rag_answer:
                st.markdown("### 📖 文档回答：")
                st.markdown(st.session_state.rag_answer)
        else:
            st.info("📤 请上传文档以开始提问！")

    # Tab 7: Learning Evaluation
    with tab7:
        st.subheader("📊 学习评估仪表盘")
        st.write(f"当前学习主题：**{st.session_state.topic}**")
        st.write("以下数据仅显示当前主题的学习记录")

        # Get evaluation statistics (filtered by current topic)
        if st.session_state.handler:
            stats = st.session_state.handler.get_learning_statistics()

            # Quiz Statistics
            st.markdown("### 📝 测验表现")
            quiz_stats = stats.get("quiz_statistics", {})
            col1, col2, col3, col4 = st.columns(4)
            with col1:
                st.metric("测验总数", quiz_stats.get("total_quizzes", 0))
            with col2:
                st.metric("平均分", f"{quiz_stats.get('average_score', 0):.1f}%")
            with col3:
                st.metric("最高分", f"{quiz_stats.get('best_score', 0):.1f}%")
            with col4:
                st.metric("正确率", f"{quiz_stats.get('accuracy_rate', 0):.1f}%")

            # Topic Mastery
            st.markdown("### 🎯 知识掌握度")
            topic_mastery = stats.get("topic_mastery", {})
            if topic_mastery:
                for topic, mastery in topic_mastery.items():
                    with st.expander(f"{topic} - 平均分: {mastery.get('average_score', 0):.1f}%"):
                        st.write(f"尝试次数: {mastery.get('attempts', 0)}")
                        st.write(f"最高分: {mastery.get('best_score', 0):.1f}%")
                        progress = mastery.get('average_score', 0) / 100
                        st.progress(progress)
            else:
                st.info("暂无测验数据。完成一些测验以查看掌握度！")

            # Weak Points
            st.markdown("### ⚠️ 需要改进的领域")
            weak_points = stats.get("weak_points", [])
            if weak_points:
                for wp in weak_points:
                    st.write(f"- {wp}")
            else:
                st.success("尚未发现薄弱环节！")

            # Learning Progress
            st.markdown("### 📈 学习进度")
            progress = stats.get("learning_progress", {})
            col1, col2, col3 = st.columns(3)
            with col1:
                st.metric("学习次数", progress.get("total_sessions", 0))
            with col2:
                st.metric("学习时长", f"{progress.get('total_learning_time_hours', 0):.1f} 小时")
            with col3:
                st.metric("已完成资源", progress.get("resources_completed", 0))

            st.divider()

            # Generate Evaluation Report
            st.markdown("### 📋 详细评估报告")
            if st.button("生成评估报告", type="primary"):
                with st.spinner("正在分析你的学习数据..."):
                    report = st.session_state.handler.get_evaluation_report()
                    st.session_state.evaluation_report = report
                    st.rerun()

            if "evaluation_report" in st.session_state and st.session_state.evaluation_report:
                st.markdown(st.session_state.evaluation_report)

            st.divider()

            # Clear data buttons
            col_clear1, col_clear2 = st.columns(2)
            with col_clear1:
                if st.button("🗑️ 清除当前主题数据"):
                    st.session_state.handler.evaluator.clear_topic_data(st.session_state.topic)
                    st.session_state.evaluation_report = None
                    st.success(f"已清除「{st.session_state.topic}」的评估数据！")
                    st.rerun()
            with col_clear2:
                if st.button("🗑️ 清除所有评估数据"):
                    st.session_state.handler.clear_evaluation_data()
                    st.session_state.evaluation_report = None
                    st.success("所有评估数据已清除！")
                    st.rerun()

    # Tab 8: Review System (复习系统)
    with tab8:
        st.subheader("🧠 复习系统")
        st.write("基于艾宾浩斯遗忘曲线，在最佳时间点复习，强化记忆。")

        review_sub1, review_sub2, review_sub3 = st.tabs(["间隔重复", "智能闪卡", "自适应测验"])

        # ── Spaced Repetition ──
        with review_sub1:
            st.markdown("### 📅 间隔重复复习")
            st.write("系统会根据遗忘曲线，在最佳时间点提醒你复习。")

            review_stats = st.session_state.handler.get_review_stats()
            col1, col2, col3 = st.columns(3)
            with col1:
                st.metric("总卡片数", review_stats.get("total_cards", 0))
            with col2:
                st.metric("今日待复习", review_stats.get("due_count", 0))
            with col3:
                st.metric("已掌握", review_stats.get("mastered", 0))

            due_cards = st.session_state.handler.get_due_review_cards()

            if due_cards:
                st.markdown("---")
                st.markdown(f"### 📝 今日待复习（{len(due_cards)} 张）")

                # Initialize review state
                if "review_card_index" not in st.session_state:
                    st.session_state.review_card_index = 0
                if "show_answer" not in st.session_state:
                    st.session_state.show_answer = False

                idx = st.session_state.review_card_index
                if idx < len(due_cards):
                    card = due_cards[idx]
                    st.markdown(f"**卡片 {idx + 1}/{len(due_cards)}**")
                    st.info(f"**题目：** {card['question']}")

                    if st.button("🔄 显示答案", key="show_review_answer"):
                        st.session_state.show_answer = True
                        st.rerun()

                    if st.session_state.show_answer:
                        st.success(f"**答案：** {card['answer']}")
                        if card.get("explanation"):
                            st.write(f"**解析：** {card['explanation']}")

                        st.markdown("**你记得怎么样？**")
                        col1, col2, col3, col4 = st.columns(4)
                        with col1:
                            if st.button("😵 忘了", key="review_0"):
                                st.session_state.handler.submit_review_result(card["id"], 0)
                                st.session_state.review_card_index = idx + 1
                                st.session_state.show_answer = False
                                st.rerun()
                        with col2:
                            if st.button("😰 模糊", key="review_1"):
                                st.session_state.handler.submit_review_result(card["id"], 1)
                                st.session_state.review_card_index = idx + 1
                                st.session_state.show_answer = False
                                st.rerun()
                        with col3:
                            if st.button("😊 记得", key="review_2"):
                                st.session_state.handler.submit_review_result(card["id"], 2)
                                st.session_state.review_card_index = idx + 1
                                st.session_state.show_answer = False
                                st.rerun()
                        with col4:
                            if st.button("😎 很熟", key="review_3"):
                                st.session_state.handler.submit_review_result(card["id"], 3)
                                st.session_state.review_card_index = idx + 1
                                st.session_state.show_answer = False
                                st.rerun()
                else:
                    st.success("🎉 今日复习全部完成！")
                    if st.button("重新开始", key="restart_review"):
                        st.session_state.review_card_index = 0
                        st.session_state.show_answer = False
                        st.rerun()
            else:
                st.info("📭 今日暂无待复习卡片。做测验产生的错题会自动加入复习系统。")

        # ── Flashcards ──
        with review_sub2:
            st.markdown("### 🃏 智能闪卡")
            st.write("AI 自动生成知识点闪卡，支持标记掌握状态。")

            col1, col2 = st.columns([2, 1])
            with col1:
                flashcard_focus = st.text_input("重点领域（可选）", placeholder="例如：核心概念、公式", key="fc_focus")
            with col2:
                num_flashcards = st.slider("闪卡数量", 5, 20, 10, key="fc_num")

            if st.button("🎲 生成闪卡", type="primary", key="gen_flashcards"):
                with st.spinner("正在生成闪卡..."):
                    fc_result = st.session_state.handler.generate_flashcards(
                        num_cards=num_flashcards,
                        focus_area=flashcard_focus
                    )
                    st.session_state.flashcard_data = fc_result.get("flashcards", [])
                    st.session_state.flashcard_index = 0
                    st.session_state.show_fc_back = False
                st.rerun()

            fc_data = st.session_state.get("flashcard_data", [])
            if fc_data:
                # Also load saved flashcards
                saved_fcs = st.session_state.handler.evaluator.get_flashcards(topic=st.session_state.topic)

                # Show generated flashcards
                if "flashcard_index" not in st.session_state:
                    st.session_state.flashcard_index = 0
                if "show_fc_back" not in st.session_state:
                    st.session_state.show_fc_back = False

                idx = st.session_state.flashcard_index
                if idx < len(fc_data):
                    fc = fc_data[idx]
                    st.markdown(f"**闪卡 {idx + 1}/{len(fc_data)}** | 分类：{fc.get('category', '通用')}")

                    st.markdown(
                        f"<div style='background:#f0f2f6;padding:30px;border-radius:12px;text-align:center;margin:10px 0;'>"
                        f"<h3>{fc['front']}</h3></div>",
                        unsafe_allow_html=True
                    )

                    col1, col2, col3 = st.columns([1, 1, 1])
                    with col1:
                        if st.button("👁️ 翻转", key="flip_fc"):
                            st.session_state.show_fc_back = True
                            st.rerun()
                    with col2:
                        if st.button("❌ 未掌握", key="fc_not_mastered"):
                            st.session_state.handler.evaluator.add_flashcard(
                                topic=st.session_state.topic,
                                front=fc["front"], back=fc["back"],
                                category=fc.get("category", "通用")
                            )
                            # Also add to review system
                            st.session_state.handler.add_wrong_answer_to_review(
                                question=fc["front"], answer=fc["back"]
                            )
                            st.session_state.flashcard_index = idx + 1
                            st.session_state.show_fc_back = False
                            st.rerun()
                    with col3:
                        if st.button("✅ 已掌握", key="fc_mastered"):
                            st.session_state.flashcard_index = idx + 1
                            st.session_state.show_fc_back = False
                            st.rerun()

                    if st.session_state.show_fc_back:
                        st.markdown(
                            f"<div style='background:#d4edda;padding:20px;border-radius:12px;margin:10px 0;'>"
                            f"<p style='font-size:18px;'>{fc['back']}</p></div>",
                            unsafe_allow_html=True
                        )
                else:
                    st.success(f"🎉 全部 {len(fc_data)} 张闪卡已复习完！")
                    if st.button("重新生成", key="regen_fc"):
                        st.session_state.flashcard_data = []
                        st.session_state.flashcard_index = 0
                        st.rerun()
            else:
                st.info("点击「生成闪卡」开始。")

        # ── Adaptive Quiz ──
        with review_sub3:
            st.markdown("### 🎯 自适应难度测验")
            st.write("系统根据你的历史表现自动推荐最佳难度。")

            recommended = st.session_state.handler.get_adaptive_difficulty()
            diff_display = {"beginner": "初级", "intermediate": "中级", "advanced": "高级"}
            st.info(f"**推荐难度：** {diff_display.get(recommended, recommended)}")

            quiz_stats = st.session_state.handler.get_learning_statistics().get("quiz_statistics", {})
            if quiz_stats.get("total_quizzes", 0) > 0:
                col1, col2, col3 = st.columns(3)
                with col1:
                    st.metric("历史测验次数", quiz_stats.get("total_quizzes", 0))
                with col2:
                    st.metric("平均分", f"{quiz_stats.get('average_score', 0):.1f}%")
                with col3:
                    st.metric("最高分", f"{quiz_stats.get('best_score', 0):.1f}%")

            st.markdown("---")
            st.write("点击下方按钮，使用推荐难度直接开始测验：")

            if st.button("🚀 开始自适应测验", type="primary", key="start_adaptive"):
                with st.spinner("正在生成测验..."):
                    quiz_results = st.session_state.handler.generate_quiz(
                        difficulty_level=recommended,
                        focus_areas="general",
                        num_questions=10
                    )
                    st.session_state.current_quiz = quiz_results["quiz"]
                    st.session_state.current_quiz_data = quiz_results.get("quiz_data")
                    st.session_state.quiz_submitted = False
                    st.session_state.quiz_answers = {}
                st.info("测验已生成，请切换到「智能测验」标签页作答。")

    # Tab 9: Pomodoro Timer (番茄钟)
    with tab9:
        st.subheader("⏱️ 番茄钟学习计时器")
        st.write("专注学习，记录每次学习时长。")

        # Pomodoro stats
        pomo_stats = st.session_state.handler.get_pomodoro_stats()
        col1, col2, col3 = st.columns(3)
        with col1:
            st.metric("今日学习", f"{pomo_stats.get('today_time_minutes', 0)} 分钟")
        with col2:
            st.metric("今日次数", pomo_stats.get("today_sessions", 0))
        with col3:
            st.metric("连续学习", f"{pomo_stats.get('streak_days', 0)} 天")

        st.markdown("---")

        # Timer settings
        pomo_duration = st.selectbox(
            "选择时长",
            [25, 30, 45, 60],
            format_func=lambda x: f"{x} 分钟",
            key="pomo_duration"
        )

        # Timer state
        if "pomo_running" not in st.session_state:
            st.session_state.pomo_running = False
        if "pomo_start_time" not in st.session_state:
            st.session_state.pomo_start_time = None

        timer_placeholder = st.empty()
        progress_placeholder = st.empty()

        if not st.session_state.pomo_running:
            if st.button("▶️ 开始学习", type="primary", key="start_pomo"):
                st.session_state.pomo_running = True
                st.session_state.pomo_start_time = datetime.now()
                st.rerun()
        else:
            elapsed = (datetime.now() - st.session_state.pomo_start_time).total_seconds()
            total_seconds = pomo_duration * 60
            remaining = max(0, total_seconds - elapsed)
            minutes = int(remaining // 60)
            seconds = int(remaining % 60)

            timer_placeholder.markdown(
                f"<div style='text-align:center;font-size:72px;font-weight:bold;color:#ff4b4b;padding:30px;'>"
                f"{minutes:02d}:{seconds:02d}</div>",
                unsafe_allow_html=True
            )
            progress_placeholder.progress(min(elapsed / total_seconds, 1.0))

            if remaining <= 0:
                # Timer finished
                st.session_state.pomo_running = False
                st.session_state.handler.record_pomodoro(pomo_duration * 60, completed=True)
                st.success(f"🎉 {pomo_duration} 分钟学习完成！")

                # AI summary
                with st.spinner("AI 正在总结本次学习要点..."):
                    try:
                        summary_agent = st.session_state.handler.agents.tutor_agent()
                        summary_prompt = f"请用3-5句话总结学习{st.session_state.topic}时{pomo_duration}分钟的重点内容和建议。用中文回答。"
                        summary_resp = summary_agent.run(summary_prompt, stream=False)
                        st.markdown("### 📝 本次学习总结")
                        st.markdown(summary_resp.content)
                    except Exception:
                        pass

                st.session_state.pomo_start_time = None
                st.rerun()
            else:
                if st.button("⏹️ 停止", key="stop_pomo"):
                    st.session_state.pomo_running = False
                    actual = int(elapsed)
                    if actual > 60:
                        st.session_state.handler.record_pomodoro(actual, completed=False)
                        st.info(f"已记录 {actual // 60} 分钟学习时长。")
                    st.session_state.pomo_start_time = None
                    st.rerun()
                else:
                    # Auto-refresh every second
                    import time
                    time.sleep(1)
                    st.rerun()

    # Bottom navigation
    st.divider()
    if st.button("🏠 开始新的学习计划"):
        # Clear session state
        keys_to_clear = [k for k in st.session_state.keys() if k != "step"]
        for key in keys_to_clear:
            del st.session_state[key]
        st.session_state.step = 1
        st.rerun()

if __name__ == "__main__":
    pass