import streamlit as st
import requests

st.set_page_config(page_title="志愿者动态交接系统", layout="wide")
st.title("🤝 大学生志愿者动态工作台")
st.caption("✨ 全自动模式：每当有新日志提交，AI 会在几秒内自动更新总结。")

API_KEY = st.secrets.get("DEEPSEEK_KEY", "")

with st.sidebar:
    st.header("📝 填写今日日志")
    with st.form("log_form"):
        date = st.date_input("日期")
        vol = st.text_input("志愿者化名")
        target = st.text_input("服务对象")
        action = st.text_area("本次做了什么")
        follow = st.text_area("待跟进事项")
        risk = st.text_input("风险信号（无则填无）")
        submit = st.form_submit_button("提交日志")
        
        if submit:
            if vol and target and action:
                if 'logs' not in st.session_state:
                    st.session_state.logs = []
                log_text = f"【{date}】{vol} | 对象：{target} | 行动：{action} | 跟进：{follow} | 风险：{risk}"
                st.session_state.logs.append(log_text)
                st.success("提交成功！AI 正在自动更新总结...")
            else:
                st.error("请填完必填项")

st.subheader("📋 全员服务日志汇总")
if 'logs' in st.session_state and st.session_state.logs:
    for log in st.session_state.logs:
        st.info(log)
else:
    st.warning("暂无日志，请在左侧填写。")

st.subheader("🤖 AI 自动生成的交接摘要")

if 'logs' in st.session_state and st.session_state.logs:
    if 'last_summary_count' not in st.session_state or st.session_state.last_summary_count != len(st.session_state.logs):
        with st.spinner("检测到新日志，AI 正在努力总结中..."):
            data_text = "\n".join(st.session_state.logs)
            prompt = f"""你是专业的志愿服务档案员。请根据以下所有人的日志，生成一份300字以内的【交接摘要】。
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
                    st.error("AI 调用失败，请检查云端 Key 设置。")
            except Exception as e:
                st.error(f"网络出错：{e}")

    if 'ai_summary' in st.session_state:
        st.success("✅ 总结已同步至最新状态！")
        st.info("👇 请点击下方代码框右上角的图标一键复制")
        st.code(st.session_state.ai_summary, language="markdown")
else:
    st.info("等待第一条日志生成...")
