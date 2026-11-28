import streamlit as st
import requests

st.set_page_config(page_title="志愿者工作台", layout="centered")

# 🌟 魔法代码：隐藏右上角的英文菜单、Fork按钮和底部的英文水印，让页面绝对干净！
hide_ui = """
<style>
#MainMenu {visibility: hidden;}
header {visibility: hidden;}
footer {visibility: hidden;}
.block-container {padding-top: 2rem; padding-bottom: 2rem;}
</style>
"""
st.markdown(hide_ui, unsafe_allow_html=True)

# 顶部标题
st.title("🤝 大学生志愿者工作台")
st.caption("✨ 填写日志后，AI 会自动为您生成交接摘要。")

API_KEY = st.secrets.get("DEEPSEEK_KEY", "")

# ==========================================
# 第一部分：填表区（直接放在主页面，不再隐藏）
# ==========================================
with st.form("log_form", clear_on_submit=True):
    st.subheader("📝 填写今日日志")
    date = st.date_input("日期")
    vol = st.text_input("志愿者化名", placeholder="例如：岳同学")
    target = st.text_input("服务对象", placeholder="例如：C-018 小宇")
    action = st.text_area("本次做了什么", placeholder="简述具体的行动...")
    follow = st.text_area("待跟进事项", placeholder="下一步需要谁做什么...")
    risk = st.text_input("风险信号", placeholder="无异常请填“无”")
    
    # 提交按钮（纯中文）
    submit = st.form_submit_button("✅ 提交并生成 AI 总结", use_container_width=True)
    
    if submit:
        if vol and target and action:
            if 'logs' not in st.session_state:
                st.session_state.logs = []
            log_text = f"【{date}】{vol} | 对象：{target} | 行动：{action} | 跟进：{follow} | 风险：{risk}"
            st.session_state.logs.append(log_text)
            st.success("提交成功！AI 正在总结...")
        else:
            st.error("请至少填写：化名、对象、做了什么")

st.divider() # 分割线

# ==========================================
# 第二部分：AI 总结与日志展示区（提交后显而易见）
# ==========================================
if 'logs' in st.session_state and st.session_state.logs:
    
    # 1. 优先展示 AI 总结
    st.subheader("🤖 AI 生成的交接摘要")
    
    if 'last_summary_count' not in st.session_state or st.session_state.last_summary_count != len(st.session_state.logs):
        with st.spinner("AI 正在阅读日志并总结..."):
            data_text = "\n".join(st.session_state.logs)
            prompt = f"""你是专业的志愿服务档案员。请根据以下日志，生成一份300字以内的【交接摘要】。
要求：分五段（对象画像、有效方法、已完成、待跟进、风险禁忌），严格基于事实，不编造。
日志数据：
{data_text}"""
            
            headers = {"Authorization": f"Bearer {API_KEY}", "Content-Type": "application/json"}
            data = {"model": "deepseek-chat", "messages": [{"role": "user", "content": prompt}]}
            
            try:
                res = requests.post("https://api.deepseek.com/chat/completions", headers=headers, json=data)
                if res.status_code == 200:
                    st.session_state.ai_summary = res.json()['choices'][0]['message']['content']
                    st.session_state.last_summary_count = len(st.session_state.logs)
                else:
                    st.error("AI 调用失败，请检查设置。")
            except Exception as e:
                st.error(f"网络出错：{e}")

    # 显示总结结果（自带一键复制功能）
    if 'ai_summary' in st.session_state:
        st.info("👇 点击下方框右上角的图标即可一键复制")
        st.code(st.session_state.ai_summary, language="markdown")

    st.divider()

    # 2. 展示原始日志汇总
    st.subheader("📋 原始服务日志")
    for log in st.session_state.logs:
        st.info(log)

else:
    # 初始状态提示
    st.info("等待第一条日志生成...请在顶部填写并提交。")
