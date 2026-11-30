import streamlit as st
import requests
import json
import base64
import time
import pandas as pd
import re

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
        st.error(f"云端同步失败，请检查网络或密钥。")

st.title("🤝 志愿者智能工作台")
role = st.radio("身份切换", ["我是志愿者", "我是联络员"], horizontal=True)
st.divider()

# ==========================================
# 🧑‍🤝‍🧑 志愿者端
# ==========================================
if role == "我是志愿者":
    st.info("📢 **温馨提示：AI 生成内容须经志愿者本人确认后生效。**")
    
    vol_name = st.text_input("👤 请输入您的化名", placeholder="例如：岳同学")
    
    with st.form("log_form", clear_on_submit=True):
        st.subheader("📝 填写服务日志")
        
        col1, col2 = st.columns(2)
        with col1:
            date = st.date_input("日志时间")
            location = st.text_input("服务地点", placeholder="如：XX村/XX社区")
        with col2:
            service_type = st.selectbox("服务类型", ["支教", "助老", "文化服务", "基层治理"])
            duration = st.number_input("服务时长（小时）", min_value=0.5, step=0.5, value=1.0)
            
        target = st.text_input("服务对象（编号+化名）及人数", placeholder="如：C-001小刘，共3人")
        
        action = st.text_area("当日工作内容", placeholder="简述具体的行动...")
        observation = st.text_area("活动观察记录", placeholder="看到了什么具体的表现或现象...")
        reflection = st.text_area("活动总结反思", placeholder="今天有什么收获或需要改进的地方...")
        photos_note = st.text_input("当日精彩活动剪影（存放位置）", placeholder="如：已上传至群相册 / 见微信群")
        
        follow = st.text_area("待跟进事项", placeholder="下一步需要谁做什么...")
        
        st.write("⚠️ 风险检查")
        has_risk = st.checkbox("存在风险（如受伤、缺课、无成人看护等）")
        risk_detail = st.text_input("请描述具体风险（无则填“无”）")
        
        submit = st.form_submit_button("✅ 提交日志", use_container_width=True)
        
        if submit:
            if not (vol_name and target and action and location):
                st.error("请填写必填信息（化名、地点、对象、内容）")
            elif not re.search(r'[A-Za-z]+\d+', target):
                st.error("❌ 格式错误：【服务对象】必须使用【编号+化名】格式（如：C-001小刘），不能直接填写类别。")
            else:
                current_data, sha = get_data()
                new_log = {
                    "date": str(date),
                    "location": location,
                    "vol_name": vol_name,
                    "service_type": service_type,
                    "duration": duration,
                    "target": target,
                    "action": action,
                    "observation": observation,
                    "reflection": reflection,
                    "photos_note": photos_note,
                    "follow": follow,
                    "risk": risk_detail if has_risk else "无",
                    "is_risk": has_risk,
                    "submit_time": time.strftime("%Y-%m-%d %H:%M")
                }
                current_data.append(new_log)
                update_data(current_data, sha)
                st.success("提交成功！数据已同步至云端。")
                
                if has_risk:
                    st.error("🚨 **风险闭环提醒**：检测到风险信号，系统已将该记录标红并推送给联络员处理。")
                
                with st.spinner("AI 正在为您生成本次总结..."):
                    prompt = f"你是档案员。请根据以下单次服务记录，生成100字以内的个人小结。对象:{target}, 工作内容:{action}, 观察:{observation}, 反思:{reflection}, 风险:{risk_detail}"
                    headers = {"Authorization": f"Bearer {API_KEY}", "Content-Type": "application/json"}
                    res_data = {"model": "deepseek-chat", "messages": [{"role": "user", "content": prompt}]}
                    try:
                        res = requests.post("https://api.deepseek.com/chat/completions", headers=headers, json=res_data)
                        if res.status_code == 200:
                            st.info("👇 请核对以上内容，确认无误后点击右上角复制")
                            st.code(res.json()['choices'][0]['message']['content'], language="markdown")
                    except:
                        st.error("总结生成失败")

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
                    <div style='font-size:0.8rem; color:#666;'>{log.get('date', '')} | {log.get('location', '')} | {log.get('service_type', '')} | {log.get('duration', '')}小时</div>
                    <b>对象：</b>{log['target']}<br>
                    <b>内容：</b>{log['action']}<br>
                    <b>风险：</b>{log['risk']}
                    </div>""", 
                    unsafe_allow_html=True
                )
        else:
            st.info("暂无历史记录。")

# ==========================================
# 👑 联络员端
# ==========================================
elif role == "我是联络员":
    pwd = st.text_input("🔒 请输入联络员密码", type="password")
    if pwd != "admin123":
        st.warning("密码错误。")
        st.stop()
        
    st.success("联络员身份已确认")
    all_logs, _ = get_data()
    
    if all_logs:
        st.subheader("📊 全员活动记录")
        risk_count = sum(1 for log in all_logs if log.get('is_risk'))
        if risk_count > 0:
            st.error(f"🚨 风险闭环提醒：当前共有 {risk_count} 条风险记录需要您重点关注！")
            
        for log in reversed(all_logs):
            color = "#ffe6e6" if log.get('is_risk') else "#ffffff"
            border_color = "#ff4d4d" if log.get('is_risk') else "#e2e8f0"
            text_color = "#d32f2f" if log.get('is_risk') else "#333333"
            
            st.markdown(
                f"""<div style='background-color:{color}; border:1px solid {border_color}; padding:12px; border-radius:8px; margin-bottom:8px; color:{text_color};'>
                <div style='font-size:0.85rem; color:#666;'>{log.get('date', '')} | {log.get('location', '')} | <b>{log['vol_name']}</b> | {log.get('service_type', '')}</div>
                <b>对象：</b>{log['target']} | <b>时长：</b>{log.get('duration', '')}h<br>
                <b>内容：</b>{log['action']}<br>
                <b>观察：</b>{log.get('observation', '无')}<br>
                <b>反思：</b>{log.get('reflection', '无')}<br>
                <b>剪影：</b>{log.get('photos_note', '无')}<br>
                <b>风险：</b>{log['risk']}
                </div>""",
                unsafe_allow_html=True
            )
            
        st.divider()
        
        st.subheader("📥 按模板导出数据")
        risk_logs = [log for log in all_logs if log.get('is_risk') == True]
        safe_logs = [log for log in all_logs if log.get('is_risk') == False]
        
        # 🌟 完美契合你提供的 Word 模板表头
        rename_dict = {
            "location": "服务地点", 
            "date": "日志时间", 
            "action": "当日工作内容", 
            "target": "当日服务人数/对象", 
            "observation": "活动观察记录", 
            "reflection": "活动总结反思", 
            "photos_note": "当日精彩活动剪影",
            "follow": "待跟进事项",
            "risk": "风险提示",
            "vol_name": "志愿者化名",
            "service_type": "服务类型",
            "duration": "服务时长(小时)"
        }
        
        col1, col2 = st.columns(2)
        with col1:
            if risk_logs:
                df_risk = pd.DataFrame(risk_logs).rename(columns=rename_dict)
                # 根据模板顺序重新排列列
                cols_order = ["服务地点", "日志时间", "当日工作内容", "当日服务人数/对象", "活动观察记录", "活动总结反思", "当日精彩活动剪影", "待跟进事项", "风险提示", "志愿者化名", "服务类型", "服务时长(小时)"]
                df_risk = df_risk[[c for c in cols_order if c in df_risk.columns]]
                
                csv_risk = df_risk.to_csv(index=False).encode('utf-8-sig')
                st.download_button(
                    label=f"🚨 下载风险记录 ({len(risk_logs)}条)",
                    data=csv_risk, file_name=f'风险记录_{time.strftime("%Y%m%d")}.csv',
                    mime='text/csv', type="primary", use_container_width=True
                )
            else:
                st.info("暂无风险记录")
                
        with col2:
            if safe_logs:
                df_safe = pd.DataFrame(safe_logs).rename(columns=rename_dict)
                cols_order = ["服务地点", "日志时间", "当日工作内容", "当日服务人数/对象", "活动观察记录", "活动总结反思", "当日精彩活动剪影", "待跟进事项", "风险提示", "志愿者化名", "服务类型", "服务时长(小时)"]
                df_safe = df_safe[[c for c in cols_order if c in df_safe.columns]]
                
                csv_safe = df_safe.to_csv(index=False).encode('utf-8-sig')
                st.download_button(
                    label=f"🟢 下载常规记录 ({len(safe_logs)}条)",
                    data=csv_safe, file_name=f'常规记录_{time.strftime("%Y%m%d")}.csv',
                    mime='text/csv', use_container_width=True
                )
            else:
                st.info("暂无常规记录")
                
        st.divider()
        
        # 🤖 单页交接摘要生成（按人选，分开生成）
        st.subheader("🤖 单页交接摘要生成")
        
        volunteer_list = list(set([log.get("vol_name", "") for log in all_logs if log.get("vol_name")]))
        volunteer_list.insert(0, "--- 请选择志愿者 ---")
        
        selected_vol = st.selectbox("请选择要生成交接单的志愿者：", volunteer_list)
        
        if selected_vol != "--- 请选择志愿者 ---":
            if st.button(f"🔮 为【{selected_vol}】生成交接报告", type="primary", use_container_width=True):
                with st.spinner(f"AI 正在提取 {selected_vol} 的记录并生成单页交接报告..."):
                    target_logs = [log for log in all_logs if log.get("vol_name") == selected_vol]
                    data_text = "\n".join([f"时间:{l.get('date','')} 对象:{l['target']} 行动:{l['action']} 观察:{l.get('observation','')} 反思:{l.get('reflection','')} 跟进:{l['follow']} 风险:{l['risk']}" for l in target_logs])
                    
                    prompt = f"""你是专业的志愿服务档案交接员。请根据以下志愿者【{selected_vol}】的所有活动记录，为他/她生成一份清晰、专业的单页交接摘要。
必须严格按照以下四个模块输出，不要添加其他废话：

【对象基本情况】
（提炼该志愿者服务的所有对象基本信息，必须包含编号+化名）

【已完成事项】
（总结该志愿者已经做完的具体工作）

【待跟进事项】
（列出该志愿者下一步需要谁做什么）

【风险提示】
（总结该志愿者记录中的风险，提醒下一批志愿者注意事项）

数据如下：
{data_text}"""
                    
                    headers = {"Authorization": f"Bearer {API_KEY}", "Content-Type": "application/json"}
                    data = {"model": "deepseek-chat", "messages": [{"role": "user", "content": prompt}]}
                    try:
                        res = requests.post("https://api.deepseek.com/chat/completions", headers=headers, json=data)
                        if res.status_code == 200:
                            ai_text = res.json()['choices'][0]['message']['content']
                            st.success(f"✅ 【{selected_vol}】的交接报告已生成！您可以分别复制以下四个部分。")
                            
                            try:
                                part1 = re.search(r'【对象基本情况】\n*(.*?)(?=【已完成事项】|$)', ai_text, re.S).group(1).strip()
                                part2 = re.search(r'【已完成事项】\n*(.*?)(?=【待跟进事项】|$)', ai_text, re.S).group(1).strip()
                                part3 = re.search(r'【待跟进事项】\n*(?=【风险提示】|$)', ai_text, re.S).group(1).strip()
                                part4 = re.search(r'【风险提示】\n*(.*)', ai_text, re.S).group(1).strip()
                                
                                st.markdown("**1. 服务对象基本情况**")
                                st.code(part1, language="markdown")
                                st.markdown("**2. 已完成事项**")
                                st.code(part2, language="markdown")
                                st.markdown("**3. 待跟进事项**")
                                st.code(part3, language="markdown")
                                st.markdown("**4. 风险提示**")
                                st.code(part4, language="markdown")
                                
                            except Exception as e:
                                st.warning("AI 排版略有偏差，请直接复制全文：")
                                st.code(ai_text, language="markdown")
                    except Exception as e:
                        st.error("AI 生成失败，请稍后重试。")
    else:
        st.info("目前暂无任何志愿者的填报记录。")
