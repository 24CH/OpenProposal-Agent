"""
本科毕业论文开题报告智能审核系统 - Streamlit 可视化界面
基于 proposal_review_agent 后端引擎
"""
import streamlit as st
import plotly.graph_objects as go
import time, os, sys, json, tempfile
from pathlib import Path

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

st.set_page_config(
    page_title="开题报告智能审核",
    page_icon="🎵",
    layout="wide",
    initial_sidebar_state="expanded",
)

st.markdown("""
<style>
    .main-header { font-size: 2rem; font-weight: 700; margin-bottom: 0.5rem; }
    .stProgress > div > div > div > div { background: linear-gradient(90deg, #667eea, #764ba2); }
    .pass-item { color: #27ae60; }
    .fail-item { color: #e74c3c; }
    .warn-item { color: #f39c12; }
</style>
""", unsafe_allow_html=True)

# ---- 侧边栏 ----
with st.sidebar:
    st.markdown("## ⚙️ 配置")
    api_key = st.text_input(
        "SiliconFlow API Key",
        value=os.getenv("SILICONFLOW_API_KEY", ""),
        type="password",
    )
    model = st.selectbox("模型", ["deepseek-ai/DeepSeek-V3.2", "deepseek-ai/DeepSeek-V3"], index=0)
    st.markdown("---")
    st.markdown("### 🎤️ 评分权重")
    st.markdown("""
    | 维度 | 权重 |
    |------|------|
    | 🎗 内容质量 | 30% |
    | 📐 结构完整性 | 20% |
    | 📎 参考文献 | 15% |
    | 💡 创新性 | 15% |
    | 🔳 可行性 | 10% |
    | 📻 格式规范 | 10% |
    """)
    st.markdown("---")
    st.caption("OpenProposal-Agent | 8 Agent 协同审核")

# ---- 主页 ----
st.markdown('<p class="main-header">🎵 本科毕业论文开题报告智能审核</p>', unsafe_allow_html=True)
st.caption("上传开题报告（PDF/DOCX），8 Agent 并行审核 | 严格对齐《开题报告总体要求》")

col_up, col_btn = st.columns([4, 1])
with col_up:
    uploaded_file = st.file_uploader(
        "拖拽或点击上传", type=["pdf", "docx"], label_visibility="collapsed"
    )
with col_btn:
    st.write("")
    start = st.button(
        "🔳 开始审核", type="primary", use_container_width=True, disabled=not uploaded_file
    )

# ---- 执行审核 ----
if start and uploaded_file:
    if not api_key:
        st.error("❌ 请先填写 API Key")
    else:
        os.environ["SILICONFLOW_API_KEY"] = api_key
        os.environ["SILICONFLOW_MODEL"] = model

        with tempfile.NamedTemporaryFile(delete=False, suffix=Path(uploaded_file.name).suffix) as tmp:
            tmp.write(uploaded_file.getvalue())
            tmp_path = tmp.name

        with st.spinner("🔳 正在执行 8 Agent 并行审核..."):
            start_time = time.time()
            try:
                from proposal_review_agent.graph.workflow import run_review
                result = run_review(tmp_path)
                data = result.get("json_output", {})
                elapsed = round(time.time() - start_time, 1)
            except Exception as e:
                st.error(f"审核失败: {e}")
                import traceback
                st.code(traceback.format_exc())
                data = None
            finally:
                try:
                    os.unlink(tmp_path)
                except Exception:
                    pass

        if data:
            scores = data.get("dimension_scores", {})
            total = data.get("total_score", 0)
            total_10 = round(total / 10, 1)
            level = data.get("score_level", "")
            conclusion = data.get("review_conclusion", "")
            risk = data.get("overall_risk", "")
            details = data.get("agent_details", {})

            dim_keys = ["structure", "content", "reference", "innovation", "feasibility", "format"]
            dim_names = ["结构完整性", "内容质量", "参考文献", "创新性", "可行性", "格式规范"]
            dim_values = [scores.get(k, 0) for k in dim_keys]

            st.markdown("---")
            # ---- 第一行：仪表盘 + 信息 ----
            col_gauge, col_info = st.columns([1, 2])
            with col_gauge:
                color = "#27ae60" if total >= 85 else "#f39c12" if total >= 60 else "#e74c3c"
                fig_gauge = go.Figure(go.Indicator(
                    mode="gauge+number", value=total_10,
                    number={"font": {"size": 52, "color": color}, "suffix": "/10"},
                    gauge={
                        "axis": {"range": [0, 10]}, "bar": {"color": color},
                        "steps": [
                            {"range": [0, 6], "color": "rgba(231,76,60,0.12)"},
                            {"range": [6, 8.5], "color": "rgba(243,156,18,0.12)"},
                            {"range": [8.5, 10], "color": "rgba(39,174,96,0.12)"},
                        ],
                    },
                ))
                fig_gauge.update_layout(height=240, margin=dict(l=10, r=10, t=5, b=5))
                st.plotly_chart(fig_gauge, use_container_width=True, config={"displayModeBar": False})

            with col_info:
                title = data.get("proposal_info", {}).get("title", uploaded_file.name)
                st.markdown(f"### 📄 {title}")
                conclusion_emoji = {"同意开题": "✅", "修改后开题": "📑", "重新开题": "🔧"}
                risk_emoji = {"low": "🟢 低", "medium": "🟡 中", "high": "🔴 高"}
                st.markdown(
                    f"**审核结论**: {conclusion_emoji.get(conclusion, '')} {conclusion} | "
                    f"**风险等级**: {risk_emoji.get(risk, risk)} | "
                    f"**耗时**: {elapsed}s"
                )
                info = data.get("proposal_info", {})
                st.markdown(
                    f"学生: {info.get('student_name', '未识别')} | "
                    f"专业: {info.get('major', '未识别')} | "
                    f"参考文献: {info.get('reference_count', 0)}篇"
                )

            # ---- 第二行：六维柱状图 ----
            st.markdown("### 📊 各维度得分")
            import plotly.express as px
            df_scores = [{"维度": name, "得分": v} for name, v in zip(dim_names, dim_values)]
            colors_bar = ["#27ae60" if v >= 85 else "#f39c12" if v >= 60 else "#e74c3c" for v in dim_values]
            fig_bar = px.bar(
                df_scores, x="维度", y="得分", text="得分",
                color_discrete_sequence=["#667eea"],
            )
            fig_bar.update_traces(texttemplate="%{text}", textposition="outside", marker_color=colors_bar)
            fig_bar.update_layout(yaxis_range=[0, 100], height=300, margin=dict(l=10, r=10, t=5, b=5))
            st.plotly_chart(fig_bar, use_container_width=True, config={"displayModeBar": False})

            # ---- 第三行：各维度详情 ----
            st.markdown("---")
            st.markdown("### 📑 各维度详细审核意见")
            dim_labels = {
                "structure_check": ("📐 结构完整性", "structure"),
                "content_quality": ("🎗 内容质量", "content"),
                "format_check": ("📻 格式规范", "format"),
                "reference_check": ("📎 参考文献", "reference"),
                "innovation": ("💡 创新性评估", "innovation"),
                "feasibility": ("🔳 可行性分析", "feasibility"),
            }
            tab_names = [v[0] for v in dim_labels.values()]
            tab_keys = list(dim_labels.keys())
            tabs = st.tabs(tab_names)
            for tab, key in zip(tabs, tab_keys):
                with tab:
                    detail = details.get(key, {})
                    if not isinstance(detail, dict):
                        st.warning("暂无数据")
                        continue
                    score = detail.get("score", "?")
                    st.metric("评分", f"{score}/100" if isinstance(score, (int, float)) else str(score))
                    if detail.get("summary"):
                        st.info(detail["summary"])
                    for issue in (detail.get("issues") or detail.get("weaknesses") or detail.get("concerns") or []):
                        st.markdown(f"- ⚠️ {issue}")
                    for s in detail.get("suggestions", []):
                        st.markdown(f"- 💡 {s}")

            # ---- 第四行：导师评审意见 ----
            st.markdown("---")
            st.markdown("### 📑 导师评审意见")
            advisor = data.get("advisor_opinion", "")
            if advisor:
                st.markdown(f"""
                <div style="background:linear-gradient(135deg,#faf5ff,#f0f4ff);padding:24px;border-radius:12px;
                            border-left:4px solid #667eea;line-height:2;font-size:14px;color:#475569;white-space:pre-wrap;">
                {advisor}
                </div>""", unsafe_allow_html=True)
            suggestions = data.get("key_suggestions", [])
            if suggestions:
                st.markdown("#### 🔽 关键修改建议")
                for i, s in enumerate(suggestions):
                    st.markdown(f"{i+1}. {s}")

            # ---- 下载按钮 ----
            st.markdown("---")
            col_dl1, col_dl2 = st.columns(2)
            with col_dl1:
                report_md = f"""# 开题报告审核报告
**论文题目：** {title}
**综合评分：** {total}/100 ({level})
**审核结论：** {conclusion}
**风险等级：** {risk}

{advisor}
"""
                st.download_button(
                    "📜 下载报告 (Markdown)", data=report_md,
                    file_name=f"{Path(uploaded_file.name).stem}_审核报告.md",
                    mime="text/markdown", use_container_width=True,
                )
            with col_dl2:
                st.download_button(
                    "📳 下载数据 (JSON)", data=json.dumps(data, ensure_ascii=False, indent=2),
                    file_name=f"{Path(uploaded_file.name).stem}_审核数据.json",
                    mime="application/json", use_container_width=True,
                )

else:
    # 空状态
    st.markdown("---")
    c1, c2 = st.columns(2)
    with c1:
        st.markdown("""
        ### 🚀 快速开始
        1. 在左侧配置 API Key
        2. 上传你的开题报告文件
        3. 点击「开始审核」
        4. 等待约 15 秒获取报告

        > 支持 PDF / DOCX 格式
        """)
    with c2:
        st.markdown("""
        ### 🎵 审核维度
        | 维度 | 权重 | Agent |
        |------|------|-------|
        | 🎗 内容质量 | 30% | ContentQuality |
        | 📐 结构完整性 | 20% | Structure |
        | 📎 参考文献 | 15% | Reference |
        | 💡 创新性 | 15% | Innovation |
        | 🔳 可行性 | 10% | Feasibility |
        | 📻 格式规范 | 10% | Format |
        """)
