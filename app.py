import streamlit as st
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import os
import matplotlib.pyplot as plt
from matplotlib.font_manager import FontProperties
import matplotlib

# ---------------------------------------------------------
# 1. 基礎設定與中文字型處理 (解決 Matplotlib 中文亂碼問題)
# ---------------------------------------------------------
st.set_page_config(
    page_title="房地產阿宥 - AI 比較系統",
    page_icon="🏠",
    layout="wide"
)

def configure_chinese_font():
    """
    設定 Matplotlib 的中文字型。
    方法：
    1. 嘗試使用系統內建的微軟正黑體或黑體 (Windows/Mac)。
    2. 若在 Linux (Streamlit Cloud) 環境，通常需要下載字型。
    為了確保相容性，本範例主要使用 Plotly 繪圖 (瀏覽器渲染，中文支援較好)，
    但保留 Matplotlib 的設定邏輯以符合需求。
    """
    # 針對 Linux 環境 (如 Streamlit Cloud) 下載字型的邏輯可以寫在這裡
    # 簡單設定通用字體
    plt.rcParams['font.sans-serif'] = ['Microsoft JhengHei', 'Heiti TC', 'SimHei', 'Arial Unicode MS'] 
    plt.rcParams['axes.unicode_minus'] = False # 解決負號顯示問題

configure_chinese_font()

# ---------------------------------------------------------
# 2. 資料讀取與快取 (Caching)
# ---------------------------------------------------------
@st.cache_data
def load_data(file):
    """
    讀取 CSV 檔案並進行基礎前處理。
    """
    try:
        # 嘗試讀取，常見編碼為 utf-8 或 cp950 (big5)
        try:
            df = pd.read_csv(file, encoding='utf-8')
        except UnicodeDecodeError:
            df = pd.read_csv(file, encoding='cp950')
        
        # 確保日期欄位格式正確
        if '交易日期_西元' in df.columns:
            df['交易日期_西元'] = pd.to_datetime(df['交易日期_西元'], errors='coerce')
        
        # 確保數值欄位格式正確 (移除可能的特殊字元)
        numeric_cols = ['單價', '總價']
        for col in numeric_cols:
            if col in df.columns:
                # 轉為數值，無法轉換變為 NaN
                df[col] = pd.to_numeric(df[col], errors='coerce')
                
        return df
    except Exception as e:
        st.error(f"資料讀取失敗: {e}")
        return pd.DataFrame()

# ---------------------------------------------------------
# 3. 側邊欄 (Sidebar)
# ---------------------------------------------------------
st.sidebar.header("📂 資料管理中心")
uploaded_file = st.sidebar.file_uploader("上傳實價登錄檔案 (CSV)", type=['csv'])

# 預設檔案路徑 (依照使用者提供的檔案名稱)
DEFAULT_FILE_PATH = "斗六市房價_已清洗完整版_含車位.csv"

data_source = None

if uploaded_file is not None:
    data_source = uploaded_file
    st.sidebar.success("已使用上傳的檔案")
elif os.path.exists(DEFAULT_FILE_PATH):
    data_source = DEFAULT_FILE_PATH
    st.sidebar.info(f"使用預設資料庫: {DEFAULT_FILE_PATH}")
else:
    st.sidebar.warning("請上傳 CSV 檔案以開始分析")

# ---------------------------------------------------------
# 4. 主程式邏輯
# ---------------------------------------------------------

if data_source:
    df = load_data(data_source)

    if not df.empty:
        # --- Dashboard Header ---
        st.title("🏠 斗六中古屋開價與實價登錄 AI 比較系統")
        st.markdown("**房地產阿宥** 為您提供的智能分析儀表板")
        st.divider()

        # --- Metrics ---
        col1, col2, col3 = st.columns(3)
        
        with col1:
            st.metric(label="📊 買賣實價登錄筆數", value=f"{len(df):,} 筆")
        
        with col2:
            last_update = df['交易日期_西元'].max().strftime('%Y-%m-%d') if '交易日期_西元' in df.columns else "N/A"
            st.metric(label="🕒 最後更新時間", value=last_update)
            
        with col3:
            avg_price = round(df['單價'].mean(), 2) if '單價' in df.columns else 0
            st.metric(label="💰 全區平均單價 (萬/坪)", value=f"{avg_price}")

        st.divider()

        # --- Core Function: AI 智能比較 ---
        st.subheader("🤖 AI 智能房價比較")
        
        with st.container(border=True):
            c1, c2, c3, c4 = st.columns([2, 1, 1, 1])
            with c1:
                address_input = st.text_input("輸入地址關鍵字", placeholder="例如：中山路、建成路...", value="中山路")
            with c2:
                price_type = st.radio("價格類型", ["單價 (萬/坪)", "總價 (萬)"], horizontal=True)
            with c3:
                expected_price = st.number_input("您的期望/開價", min_value=0.0, value=20.0, step=0.5)
            with c4:
                st.write("") # Spacer
                st.write("") 
                analyze_btn = st.button("🚀 開始 AI 智能比較", use_container_width=True, type="primary")

        # --- Result Section ---
        if analyze_btn:
            # 1. 資料篩選 logic
            filtered_df = df[df['地段位置或門牌'].str.contains(address_input, na=False)].copy()
            
            if filtered_df.empty:
                st.warning(f"找不到包含「{address_input}」的相關交易資料，請嘗試縮短關鍵字。")
            else:
                st.success(f"AI 已為您找到 {len(filtered_df)} 筆位於「{address_input}」的歷史交易資料！")
                
                # 2. 準備繪圖數據
                filtered_df = filtered_df.sort_values('交易日期_西元')
                
                # 決定 Y 軸欄位
                y_col = '單價' if "單價" in price_type else '總價'
                y_label = "成交單價 (萬/坪)" if "單價" in price_type else "成交總價 (萬元)"

                # --- 圖表 A: 時間軸 vs 價格 (互動式 Plotly) ---
                st.subheader(f"📈 {address_input} - {y_label} 歷史走勢")
                
                fig = go.Figure()

                # 加入歷史成交線
                fig.add_trace(go.Scatter(
                    x=filtered_df['交易日期_西元'], 
                    y=filtered_df[y_col],
                    mode='lines+markers',
                    name='歷史成交',
                    line=dict(color='#1f77b4', width=2),
                    hovertemplate='日期: %{x}<br>價格: %{y}<extra></extra>'
                ))

                # 加入使用者期望價格 (水平線或單點)
                # 這裡我們畫一條水平虛線代表使用者的開價水準
                fig.add_hline(y=expected_price, line_dash="dash", line_color="red", annotation_text="您的開價", annotation_position="top right")
                
                # 標示最高價與最低價點
                max_point = filtered_df.loc[filtered_df[y_col].idxmax()]
                min_point = filtered_df.loc[filtered_df[y_col].idxmin()]
                
                fig.add_trace(go.Scatter(
                    x=[max_point['交易日期_西元']], y=[max_point[y_col]],
                    mode='markers', marker=dict(color='green', size=12, symbol='triangle-up'),
                    name='歷史最高'
                ))
                fig.add_trace(go.Scatter(
                    x=[min_point['交易日期_西元']], y=[min_point[y_col]],
                    mode='markers', marker=dict(color='orange', size=12, symbol='triangle-down'),
                    name='歷史最低'
                ))

                fig.update_layout(
                    title=f"{address_input} 歷年 {y_label} 走勢圖",
                    xaxis_title="交易日期",
                    yaxis_title=y_label,
                    hovermode="x unified",
                    height=450
                )
                st.plotly_chart(fig, use_container_width=True)

                # AI 簡單點評
                current_max = filtered_df[y_col].max()
                current_min = filtered_df[y_col].min()
                
                comparison_msg = ""
                if expected_price > current_max:
                    comparison_msg = "⚠️ **分析警示**：您的開價 **高於** 該區段歷史最高價，建議重新評估或是屋況有特殊裝潢。"
                elif expected_price < current_min:
                    comparison_msg = "🔥 **分析亮點**：您的開價 **低於** 該區段歷史最低價，若屋況正常，這可能是一個秒殺物件！"
                else:
                    comparison_msg = "✅ **分析結果**：您的開價落在歷史成交區間內，屬於合理市場行情。"

                st.info(f"""
                **AI 價格分析報告：**
                - 該區段歷史最高價：{current_max}
                - 該區段歷史最低價：{current_min}
                - {comparison_msg}
                """)

                # --- 圖表 B: 總價 vs 單價 分佈 (Matplotlib 示範) ---
                # 雖然 Plotly 更好，但為了滿足需求 Spec 演示 Matplotlib 中文處理
                # 我們畫一張 總價 vs 單價 的散佈圖
                
                st.subheader("📊 價格結構分佈 (Matplotlib 靜態圖)")
                
                fig_mpl, ax = plt.subplots(figsize=(10, 5))
                # 使用 seaborn 風格讓 matplotlib 好看一點
                plt.style.use('ggplot') 
                
                sc = ax.scatter(filtered_df['單價'], filtered_df['總價'], alpha=0.7, c=filtered_df['交易日期_西元'].astype('int64'), cmap='viridis')
                ax.set_title(f"{address_input} - 單價 vs 總價 分佈矩陣", fontproperties="Microsoft JhengHei") # 強制指定字體以防全域設定失效
                ax.set_xlabel("單價 (萬/坪)", fontproperties="Microsoft JhengHei")
                ax.set_ylabel("總價 (萬元)", fontproperties="Microsoft JhengHei")
                ax.grid(True, linestyle='--', alpha=0.6)
                
                # 處理 Colorbar 日期格式
                cbar = plt.colorbar(sc, ax=ax)
                cbar.set_label('交易時間 (顏色越亮越近)', fontproperties="Microsoft JhengHei")
                
                st.pyplot(fig_mpl)

        # ---------------------------------------------------------
        # 5. AI 小幫手 (Data QA Chatbot)
        # ---------------------------------------------------------
        st.divider()
        st.subheader("💬 房地產 AI 小幫手")
        
        # 初始化聊天記錄
        if "messages" not in st.session_state:
            st.session_state.messages = [
                {"role": "assistant", "content": "您好！我是阿宥的小幫手。您可以問我像是「中山路最高價是多少？」或「最近一筆交易在哪裡？」等問題。"}
            ]

        # 顯示聊天記錄
        for msg in st.session_state.messages:
            st.chat_message(msg["role"]).write(msg["content"])

        # 處理使用者輸入
        if prompt := st.chat_input("請輸入您的問題..."):
            st.session_state.messages.append({"role": "user", "content": prompt})
            st.chat_message("user").write(prompt)

            # --- 簡單的關鍵字邏輯 (Simple Rule-based Logic) ---
            response = "抱歉，我還在學習中，不太理解您的問題。試試看問「最高價」、「最低價」或包含路名。"
            
            # 取得所有字串欄位作為搜尋標的
            search_target = df.copy()
            
            # 1. 偵測路名 (簡單假設輸入包含路名)
            detected_road = None
            for col in ['地段位置或門牌']:
                for val in search_target[col].dropna().unique():
                    # 這裡僅做簡單示範，實際可優化
                    # 為了效能，我們只檢查 prompt 是否包含路名的前幾個字
                    pass 
            
            # 為了演示，我們直接對全資料庫或過濾後的資料做回答
            # 關鍵字解析
            keyword_found = False
            
            target_metric = '單價' # 預設分析單價
            if '總價' in prompt:
                target_metric = '總價'

            if '最高' in prompt:
                max_row = df.loc[df[target_metric].idxmax()]
                response = f"根據資料庫，全區**{target_metric}最高**的物件位於「{max_row['地段位置或門牌']}」，金額為 {max_row[target_metric]}。"
                keyword_found = True
            
            elif '最低' in prompt:
                min_row = df.loc[df[target_metric].idxmin()]
                response = f"根據資料庫，全區**{target_metric}最低**的物件位於「{min_row['地段位置或門牌']}」，金額為 {min_row[target_metric]}。"
                keyword_found = True
                
            elif '平均' in prompt:
                avg_val = round(df[target_metric].mean(), 2)
                response = f"目前資料庫中，全區的**平均{target_metric}**約為 {avg_val}。"
                keyword_found = True
                
            elif '幾筆' in prompt or '數量' in prompt:
                response = f"目前資料庫總共有 {len(df)} 筆實價登錄資料。"
                keyword_found = True

            # 若使用者指定了路名 (這裡做簡單的模糊比對)
            if not keyword_found:
                # 嘗試尋找路名
                roads = df['地段位置或門牌'].astype(str).unique()
                matched_roads = [road for road in roads if road[:3] in prompt] # 簡單比對前三個字
                if matched_roads:
                    subset = df[df['地段位置或門牌'].str.contains(matched_roads[0][:3])]
                    avg = round(subset['單價'].mean(), 2)
                    response = f"我發現您在問「{matched_roads[0]}」附近的資料。該路段共有 {len(subset)} 筆交易，平均單價為 {avg} 萬/坪。"
                
            
            # 模擬 AI 回覆
            st.session_state.messages.append({"role": "assistant", "content": response})
            st.chat_message("assistant").write(response)

    else:
        st.info("等待資料載入中...")
else:
    st.header("歡迎使用房地產阿宥分析系統")
    st.write("請從左側側邊欄上傳您的實價登錄 CSV 檔案以開始使用。")