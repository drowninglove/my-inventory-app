import streamlit as st
import pandas as pd
import plotly.graph_objects as go
from datetime import datetime

# 1. 페이지 설정 및 디자인
st.set_page_config(page_title="Unitron Inventory Intelligence", layout="wide")
st.title("🚗 Unitron Inventory Intelligence System")
st.markdown("---")

# 2. 파일 업로드 섹션
st.sidebar.header("📁 데이터 업로드")
uploaded_file = st.sidebar.file_uploader("엑셀 파일(inventory_db.xlsx)을 업로드하세요", type=['xlsx'])

if uploaded_file:
    # 데이터 로드
    master = pd.read_excel(uploaded_file, sheet_name='Master')
    stock = pd.read_excel(uploaded_file, sheet_name='Current_Stock')
    schedules = pd.read_excel(uploaded_file, sheet_name='Schedules')
    
    schedules['Date'] = pd.to_datetime(schedules['Date'])
    
    # 3. 데이터 분석 엔진
    analysis_results = []
    
    for _, item in master.iterrows():
        pn = item['PN']
        safety = item['Safety_Stock']
        on_hand = stock.loc[stock['PN'] == pn, 'On Hand'].values[0]
        
        # 해당 품번 일정 계산
        pn_sched = schedules[schedules['PN'] == pn].sort_values('Date').copy()
        pn_sched['Projected_Stock'] = on_hand + pn_sched['Qty'].cumsum()
        
        min_stock = pn_sched['Projected_Stock'].min() if not pn_sched.empty else on_hand
        
        # 발주 권고 로직 (안전재고 확보를 위한 부족분 계산)
        order_rec = 0
        if min_stock < safety:
            order_rec = safety - min_stock
            
        analysis_results.append({
            'PN': pn,
            'Vendor': item['Vendor'],
            '현재고': on_hand,
            '안전재고': safety,
            '최저예상재고': min_stock,
            '발주권고수량': int(order_rec) if order_rec > 0 else 0,
            '상태': "🔴 결품위험" if min_stock < 0 else ("🟡 발주필요" if min_stock < safety else "🟢 정상")
        })

    report_df = pd.DataFrame(analysis_results)

    # 4. 상단 요약 대시보드
    col1, col2, col3 = st.columns(3)
    col1.metric("총 관리 품번", len(report_df))
    col2.metric("결품 위험(🔴)", len(report_df[report_df['상태'] == "🔴 결품위험"]))
    col3.metric("발주 필요(🟡)", len(report_df[report_df['상태'] == "🟡 발주필요"]))

    # 5. 상세 분석 리스트
    st.subheader("📋 전체 품번 수급 진단 현황")
    st.dataframe(report_df.sort_values('최저예상재고'), use_container_width=True)

    # 6. 품번별 상세 타임라인 및 시각화
    st.markdown("---")
    st.subheader("📈 품번별 재고 시뮬레이션")
    selected_pn = st.selectbox("조회할 품번을 선택하세요", master['PN'].unique())
    
    pn_info = report_df[report_df['PN'] == selected_pn].iloc[0]
    pn_sched_detail = schedules[schedules['PN'] == selected_pn].sort_values('Date')
    
    # 누적 재고 그래프
    dates = [datetime.now()] + pn_sched_detail['Date'].tolist()
    stocks = [stock.loc[stock['PN'] == selected_pn, 'On Hand'].values[0]] + (stock.loc[stock['PN'] == selected_pn, 'On Hand'].values[0] + pn_sched_detail['Qty'].cumsum()).tolist()
    
    fig = go.Figure()
    fig.add_trace(go.Scatter(x=dates, y=stocks, mode='lines+markers', name='예상 재고'))
    fig.add_hline(y=pn_info['안전재고'], line_dash="dash", line_color="orange", annotation_text="안전재고 라인")
    fig.add_hline(y=0, line_color="red", annotation_text="결품 라인")
    
    st.plotly_chart(fig, use_container_width=True)

else:

    st.info("왼쪽 사이드바에서 엑셀 파일을 업로드하면 분석이 시작됩니다.")
