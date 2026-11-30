import streamlit as st
import requests
import json
import base64
import time
import pandas as pd

st.set_page_config(page_title="志愿者智能工作台", layout="centered")

hide_ui = """
<style>
#MainMenu {visibility: hidden;} header {visibility: hidden;} footer {visibility: hidden;}
.block-container {padding-top: 2rem; padding-bottom: 2rem;}
</style>
"""
st.markdown(hide_ui, unsafe_allow_html=True)

API_KEY = st.secrets.get("DEEPSEEK_KEY", "")
GITHUB_TOKEN = st.secrets.get("GITHUB_TOKEN", "")

REPO_OWNER = "WmieSr"
REPO_NAME = "Volunteers"
FILE_PATH = "data.json"
GITHUB_API_URL = f"https://api.github.com/repos/{REPO_OWNER}/{REPO_NAME}/contents/{FILE_PATH}"
HEADERS = {"Authorization": f"token {GITHUB_TOKEN}", "Accept": "application/vnd.github.v3+json"}

def get_data():
    try:
        res = requests.get(GITHUB_API_URL, headers=HEADERS)
        if res.status_code == 200:
            content = base64.b64decode(res.json()['content']).decode('utf-8')
            return json.loads(content), res.json()['sha']
        return [], None
    except:
        return [], None

def update_data(new_data, sha):
    try:
        content_encoded = base64.b64encode(json.dumps(new_data, ensure_ascii=False).encode('utf-8')).decode('utf-8')
        data = {"message": "update log", "content": content_encoded, "sha": sha}
        requests.put(GITHUB_API_URL, headers=HEADERS, json=data)
    except Exception as e:
        st.error(f"云端同步失败，请检查Token或网络。")

st.title("🤝 志愿者智能工作台")
role = st.radio("身份切换", ["我是志愿者", "我是管理员"], horizontal=True)
st.divider()

# 🧑‍🤝‍🧑 志愿者端
if role == "我是志愿者":
    vol_name = st.text_input("👤 请输入您的化名", placeholder="例如：岳同学")
    
    with st.form("log_form", clear_on_submit=True):
        st.subheader("📝 填写今日日志")
        target = st.text_input("服务对象", placeholder="例如：C-018 小宇")
        action = st.text_area("本次做了什么", placeholder="简述具体的行动...")
        follow = st.text_area("待跟进事项", placeholder="下一步需要谁做什么...")
        
        st.write("⚠️ 风险检查")
        has_risk = st.checkbox("存在风险（如受伤、缺课、无成人看护等）")
        risk_detail = st.text_input("请描述具体风险（无则填“无”）")
        
        submit = st.form_submit_button("✅ 提交日志", use_container_width=True)
        
        if submit:
            if vol_name and target and action:
                current_data, sha = get_data()
                new_log = {
                    "time": time.strftime("%Y-%m-%d %H:%M"),
                    "vol_name": vol_name,
                    "target": target,
                    "action": action,
                    "follow": follow,
                    "risk": risk_detail if has_risk else "无",
                    "is_risk": has_risk
                }
                current_data.append(new_log)
                update_data(current_data, sha)
                st.success("提交成功！数据已同步至云端。")
                
                with st.spinner("AI 正在为您生成本次总结..."):
                    prompt = f"你是档案员。请根据以下单次服务记录，生成100字以内的个人小结。对象:{target}, 行动:{action}, 跟进:{follow}, 风险:{risk_detail}"
                    headers = {"Authorization": f"Bearer {API_KEY}", "Content-Type": "application/json"}
                    res_data = {"model": "deepseek-chat", "messages": [{"role": "user", "content": prompt}]}
                    try:
                        res = requests.post("https://api.deepseek.com/chat/completions", headers=headers, json=res_data)
                        if res.status_code == 200:
                            st.info("👇 点击框右上角复制本次小结")
                            st.code(res.json()['choices'][0]['message']['content'], language="markdown")
                    except:
                        st.error("总结生成失败")
            else:
                st.error("请填写完整信息")

    if vol_name:
        st.divider()
        st.subheader(f"📋 {vol_name} 的历史记录")
        all_logs, _ = get_data()
        my_logs = [log for log in all_logs if log.get("vol_name") == vol_name]
        if my_logs:
            for log in reversed(my_logs):
                color = "#ffcccc" if log.get('is_risk') else "#f0f2f6"
                text_color = "#cc0000" if log.get('is_risk') else "#333333"
                st.markdown(
                    f"""<div style='background-color:{color}; padding:15px; border-radius:8px; margin-bottom:10px; color:{text_color};'>
                    <div style='font-size:0.8rem; color:#666;'>{log.get('time', '')}</div>
                    <b>对象：</b>{log['target']}<br>
                    <b>行动：</b>{log['action']}<br>
                    <b>跟进：</b>{log['follow']}<br>
                    <b>风险：</b>{log['risk']}
                    </div>""", 
                    unsafe_allow_html=True
                )
        else:
            st.info("暂无历史记录。")

# 👑 管理员端
elif role == "我是管理员":
    pwd = st.text_input("🔒 请输入管理员密码", type="password")
    if pwd != "admin123":
        st.warning("密码错误。")
        st.stop()
        
    st.success("管理员身份已确认")
    all_logs, _ = get_data()
    
    if all_logs:
        st.subheader("📊 全员活动记录（风险标红）")
        for log in reversed(all_logs):
            color = "#ffe6e6" if log.get('is_risk') else "#ffffff"
            border_color = "#ff4d4d" if log.get('is_risk') else "#e2e8f0"
            text_color = "#d32f2f" if log.get('is_risk') else "#333333"
            
            st.markdown(
                f"""<div style='background-color:{color}; border:1px solid {border_color}; padding:12px; border-radius:8px; margin-bottom:8px; color:{text_color};'>
                <div style='font-size:0.85rem; color:#666;'>{log.get('time', '')} | <b>{log['vol_name']}</b></div>
                <b>对象：</b>{log['target']} | <b>行动：</b>{log['action']}<br>
                <b>待跟进：</b>{log['follow']} | <b>风险：</b>{log['risk']}
                </div>""",
                unsafe_allow_html=True
            )
            
        st.divider()
        
        st.subheader("📥 数据导出")
        risk_logs = [log for log in all_logs if log.get('is_risk') == True]
        safe_logs = [log for log in all_logs if log.get('is_risk') == False]
        
        col1, col2 = st.columns(2)
        
        with col1:
            if risk_logs:
                df_risk = pd.DataFrame(risk_logs)
                df_risk = df_risk.rename(columns={"time": "日期时间", "vol_name": "志愿者", "target": "服务对象", "action": "本次行动", "follow": "待跟进", "risk": "风险描述", "is_risk": "存在风险"})
                csv_risk = df_risk.to_csv(index=False).encode('utf-8-sig')
                st.download_button(
                    label=f"🚨 下载风险记录 ({len(risk_logs)}条)",
                    data=csv_risk,
                    file_name=f'风险记录_{time.strftime("%Y%m%d")}.csv',
                    mime='text/csv',
                    type="primary",
                    use_container_width=True
                )
            else:
                st.info("暂无风险记录")
                
        with col2:
            if safe_logs:
                df_safe = pd.DataFrame(safe_logs)
                df_safe = df_safe.rename(columns={"time": "日期时间", "vol_name": "志愿者", "target": "服务对象", "action": "本次行动", "follow": "待跟进", "risk": "风险描述", "is_risk": "存在风险"})
                csv_safe = df_safe.to_csv(index=False).encode('utf-8-sig')
                st.download_button(
                    label=f"🟢 下载常规记录 ({len(safe_logs)}条)",
                    data=csv_safe,
                    file_name=f'常规记录_{time.strftime("%Y%m%d")}.csv',
                    mime='text/csv',
                    use_container_width=True
                )
            else:
                st.info("暂无常规记录")
                
        st.divider()
        
        st.subheader("🤖 全局 AI 交接摘要")
        if st.button("🔮 生成全员交接摘要", type="primary", use_container_width=True):
            with st.spinner("AI 正在汇总所有数据..."):
                data_text = "\n".join([f"[{l['vol_name']}] 对象:{l['target']} 行动:{l['action']} 跟进:{l['follow']} 风险:{l['risk']}" for l in all_logs])
                prompt = f"你是专业档案员。请根据以下所有志愿者的活动记录，生成一份300字以内的交接摘要。分五段：①对象画像 ②有效方法 ③已完成 ④待跟进 ⑤风险禁忌。重点提炼风险点。\n数据：\n{data_text}"
                
                headers = {"Authorization": f"Bearer {API_KEY}", "Content-Type": "application/json"}
                data = {"model": "deepseek-chat", "messages": [{"role": "user", "content": prompt}]}
                try:
                    res = requests.post("https://api.deepseek.com/chat/completions", headers=headers, json=data)
                    if res.status_code == 200:
                        st.success("全局交接摘要生成完毕！")
                        st.code(res.json()['choices'][0]['message']['content'], language="markdown")
                except:
                    st.error("AI 生成失败")
    else:
        st.info("目前暂无任何志愿者的填报记录。")
