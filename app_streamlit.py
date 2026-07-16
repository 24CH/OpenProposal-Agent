"""
开题报告审查智能体 - Streamlit 可视化 Web 界面
基于 proposal_review_agent 后端引擎
"""
import streamlit as st
import plotly.graph_objects as go
import pandas as pd
import time, os, sys, json, tempfile
from pathlib import Path

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

st.set_page_config(page_title="开题报告审查智能体", page_icon="📋", layout="wide", initial_sidebar_state="expanded")

# CSS
st.markdown("""<style>
    .main-header { font-size: 2rem; font-weight: 700; margin-bottom: 0.5rem; }
    .stProgress > div > div > div > div { background: linear-gradient(90deg, #667eea, #764ba2); }
</style>""", unsafe_allow_html=True)

# ===== 侧边栏 =====
with st.sidebar:
    st.markdown("## ⚙️ 配置")
    api_key = st.text_input("SiliconFlow API Key",
        value=os.getenv("SILICONFLOW_API_KEY", ""), type="password")
    model = st.selectbox("模型", ["deepseek-ai/DeepSeek-V3.2", "deepseek-ai/DeepSeek-V3"], index=0)
    st.markdown("---")
    st.caption("OpenProposal-Agent | 多 Agent 协同审核")

# ===== 主页 =====
st.markdown('<p class="main-header">📋 开题报告审查智能体</p>', unsafe_allow_html=True)
st.caption("上传开题报告（PDF/DOCX），8 Agent 并行审查 | 严格对齐《开题报告总体要求》")

col_up, col_btn = st.columns([4, 1])
with col_up:
    uploaded_file = st.file_uploader("拖拽或点击上传", type=["pdf", "docx"], label_visibility="collapsed")
with col_btn:
    st.write("")
    start = st.button("🔍 开始审查", type="primary", use_container_width=True, disabled=not uploaded_file)

# ===== 执行审查 =====
if start and uploaded_file:
    if not api_key:
        st.error("❌ 请先填写 API Key")
    else:
        os.environ["SILICONFLOW_API_KEY"] = api_key
        os.environ["SILICONFLOW_MODEL"] = model

        with tempfile.NamedTemporaryFile(delete=False, suffix=Path(uploaded_file.name).suffix) as tmp:
            tmp.write(uploaded_file.getvalue())
            tmp_path = tmp.name

        with st.spinner("🔍 正在执行 8 Agent 并行审查..."):
            start_time = time.time()
            try:
                from proposal_review_agent.graph.workflow import run_review
                result = run_review(tmp_path)
                data = result.get("json_output", {})
                elapsed = round(time.time() - start_time, 1)
            except Exception as e:
                st.error(f"审查失败: {e}")
                import traceback; st.code(traceback.format_exc())
                data = None
            finally:
                os.unlink(tmp_path)

        if data:
            scores = data.get("dimension_scores", {})
            total = data.get("total_score", 0)
            total_10 = round(total / 10, 1)
            level = data.get("score_level", "")
            conclusion = data.get("review_conclusion", "")
            risk = data.get("overall_risk", "")
            details = data.get("agent_details", {})

            dim_names = ["结构完整性", "内容质量", "参考文献", "创新性", "可行性", "格式规范"]
            dim_keys = ["structure", "content", "reference", "innovation", "feasibility", "format"]
            dim_values = [scores.get(k, 0) for k in dim_keys]
            dim_values_10 = [round(v / 10, 1) for v in dim_values]
            colors_score = ['#27ae60' if v >= 85 else '#f39c12' if v >= 60 else '#e74c3c' for v in dim_values]

            st.markdown("---")

            # ===== 第一行：仪表盘 + 信息 =====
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
                student = data.get("proposal_info", {}).get("student_name", "")
                sid = data.get("proposal_info", {}).get("student_id", "")
                st.markdown(f"#### 📄 {title}")
                if student:
                    st.markdown(f"**{student}** | {sid} | {data.get('proposal_info',{}).get('major','')}")
                emoji = "⭐" if total >= 85 else "🟢" if total >= 70 else "🟡" if total >= 60 else "🔴"
                st.markdown(f"### 综合得分：{total}/100 — {emoji} {level}")
                st.markdown(f"**审核结论：{conclusion}** | 风险：{'🟢低' if risk == 'low' else '🟡中' if risk == 'medium' else '🔴高'}")
                if data.get("advisor_opinion"):
                    with st.expander("📝 导师评审意见摘要", expanded=False):
                        st.markdown(data["advisor_opinion"][:500] + "...")
                st.caption(f"⏱️ 耗时 {elapsed}秒 | {data.get('proposal_info',{}).get('reference_count',0)}篇文献 | 🕐 {time.strftime('%H:%M:%S')}")

            # ===== 第二行：雷达图 + 柱状图 =====
            st.markdown("---")
            col_radar, col_bar = st.columns([1, 1])

            with col_radar:
                st.markdown("### 🎯 六维评分雷达图")
                vals_closed = dim_values_10 + [dim_values_10[0]]
                names_closed = dim_names + [dim_names[0]]
                fig_radar = go.Figure()
                fig_radar.add_trace(go.Scatterpolar(r=vals_closed, theta=names_closed, fill='toself', name='得分',
                    line=dict(color='#667eea', width=3), fillcolor='rgba(102,126,234,0.2)'))
                fig_radar.add_trace(go.Scatterpolar(r=[6]*7, theta=names_closed, name='合格线(6分)',
                    line=dict(color='rgba(243,156,18,0.4)', width=2, dash='dash')))
                fig_radar.update_layout(polar=dict(radialaxis=dict(range=[0, 10])),
                    height=380, margin=dict(l=30, r=30, t=20, b=20), legend=dict(orientation="h", y=-0.1))
                st.plotly_chart(fig_radar, use_container_width=True)

            with col_bar:
                st.markdown("### 📊 各维度得分")
                colors_bar = ['#27ae60' if v >= 8.5 else '#f39c12' if v >= 6 else '#e74c3c' for v in dim_values_10]
                fig_bar = go.Figure(go.Bar(x=dim_values_10, y=dim_names, orientation='h',
                    marker_color=colors_bar, text=[f"{v:.1f}" for v in dim_values_10], textposition='outside'))
                fig_bar.update_layout(xaxis=dict(range=[0, 10], dtick=2),
                    yaxis=dict(autorange="reversed"), height=380, margin=dict(l=20, r=40, t=10, b=10), showlegend=False)
                fig_bar.add_vline(x=6, line_dash="dash", line_color="rgba(243,156,18,0.4)", line_width=2)
                st.plotly_chart(fig_bar, use_container_width=True)

            # ===== 第三行：规则检查清单 =====
            st.markdown("---")
            st.markdown("### ✅ 学校要求合规清单")
            all_rules = []
            for key, detail in details.items():
                if isinstance(detail, dict):
                    for r in detail.get("rule_checks", []):
                        all_rules.append(r)

            if all_rules:
                cols = st.columns(3)
                for i, r in enumerate(all_rules):
                    with cols[i % 3]:
                        ok = r.get("pass", False)
                        bg = "#d5f5e3" if ok else "#fadbd8"
                        border = "#27ae60" if ok else "#e74c3c"
                        icon = "✅" if ok else "❌"
                        rule_text = r.get("rule") or r.get("section") or ""
                        detail_text = r.get("detail", "")[:80]
                        st.markdown(f"""
                        <div style="background:{bg}; border-left:4px solid {border};
                                    border-radius:8px; padding:10px 14px; margin:4px 0;">
                            <div style="font-size:1.1rem; font-weight:700;">{icon} [{r.get('rule_id','?')}]</div>
                            <div style="font-size:0.82rem; font-weight:600;">{rule_text}</div>
                            <div style="font-size:0.76rem; color:#555;">{detail_text}</div>
                        </div>""", unsafe_allow_html=True)

            # ===== 第四行：维度详情 Tabs =====
            st.markdown("---")
            st.markdown("### 📝 各维度详细审查意见")
            dim_labels = {
                "structure_check": ("🏗️ 结构完整性", "structure"),
                "content_quality": ("🎓 内容质量", "content"),
                "format_check": ("📐 格式规范", "format"),
                "reference_check": ("📚 参考文献", "reference"),
                "innovation": ("💡 创新性评估", "innovation"),
                "feasibility": ("🔍 可行性分析", "feasibility"),
            }
            tab_names = [v[0] for v in dim_labels.values()]
            tab_keys = list(dim_labels.keys())
            tabs = st.tabs(tab_names)

            for tab, key in zip(tabs, tab_keys):
                with tab:
                    detail = details.get(key, {})
                    if not isinstance(detail, dict):
                        st.warning("无数据")
                        continue
                    score = detail.get("score", "?")
                    st.metric("评分", f"{score}/100" if isinstance(score, (int, float)) else str(score))
                    if detail.get("summary"):
                        st.info(detail["summary"])
                    issues = detail.get("issues") or detail.get("weaknesses") or detail.get("concerns") or []
                    for issue in issues:
                        st.markdown(f"- ⚠️ {issue}")
                    for s in detail.get("suggestions", []):
                        st.markdown(f"- 💡 {s}")

            # ===== 导师评审意见 =====
            st.markdown("---")
            st.markdown("### 📝 导师评审意见")
            advisor = data.get("advisor_opinion", "")
            if advisor:
                st.markdown(f"""
                <div style="background:linear-gradient(135deg,#faf5ff,#f0f4ff);padding:24px;border-radius:12px;
                            border-left:4px solid #667eea;line-height:2;font-size:14px;color:#475569;white-space:pre-wrap;">
                {advisor}
                </div>""", unsafe_allow_html=True)
            # 关键建议
            suggestions = data.get("key_suggestions", [])
            if suggestions:
                st.markdown("#### 🔑 关键修改建议")
                for i, s in enumerate(suggestions):
                    st.markdown(f"{i+1}. {s}")

            # ===== 下载 =====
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
                st.download_button("📥 下载报告 (Markdown)", data=report_md,
                    file_name=f"{Path(uploaded_file.name).stem}_审查报告.md",
                    mime="text/markdown", use_container_width=True)
            with col_dl2:
                st.download_button("📊 下载数据 (JSON)", data=json.dumps(data, ensure_ascii=False, indent=2),
                    file_name=f"{Path(uploaded_file.name).stem}_审查数据.json",
                    mime="application/json", use_container_width=True)

else:
    # 空状态
    st.markdown("---")
    c1, c2 = st.columns(2)
    with c1:
        st.markdown("""
        ### 🚀 快速开始
        1. 在左侧配置 API Key
        2. 上传你的开题报告文件
        3. 点击「开始审查」
        4. 等待约 15 秒获取报告

        > 支持 PDF / DOCX 格式
        """)
    with c2:
        st.markdown("""
        ### 📋 审查维度
        | 维度 | 权重 | Agent |
        |------|------|-------|
        | 🎓 内容质量 | 30% | ContentQuality |
        | 🏗️ 结构完整性 | 20% | Structure |
        | 📚 参考文献 | 15% | Reference |
        | 💡 创新性 | 15% | Innovation |
        | 🔍 可行性 | 10% | Feasibility |
        | 📐 格式规范 | 10% | Format |
        """)
