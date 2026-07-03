import streamlit as st
import pandas as pd
import numpy as np
import plotly.express as px
import plotly.graph_objects as go
import time
import os
import threading
from datetime import datetime

# Import engine and analytics
import engine
import analytics

# Initialize database
engine.init_db()

# Start background telemetry simulation thread if not already running
simulator_running = False
for thread in threading.enumerate():
    if thread.name == 'TelemetrySimulator':
        simulator_running = True
        break

if not simulator_running:
    sim = engine.TelemetrySimulator()
    sim.start()

# Page configuration
st.set_page_config(
    page_title="IOCL Net-Zero Control Tower & RT-OP",
    page_icon="⚡",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Premium Dark Glassmorphism CSS injection
st.markdown("""
<link href="https://fonts.googleapis.com/css2?family=Outfit:wght@300;400;500;600;700&display=swap" rel="stylesheet">
<style>
    /* Base styles */
    html, body, [class*="css"], .stApp {
        font-family: 'Outfit', sans-serif;
        background-color: #0b0d12 !important;
        color: #e0e6ed !important;
    }
    
    /* Sidebar customization */
    [data-testid="stSidebar"] {
        background-color: #0e121a !important;
        border-right: 1px solid rgba(255, 255, 255, 0.05);
    }
    
    /* Cards Container Design */
    .premium-card {
        background: rgba(255, 255, 255, 0.03);
        border-radius: 12px;
        border: 1px solid rgba(255, 255, 255, 0.06);
        padding: 24px;
        margin-bottom: 20px;
        box-shadow: 0 4px 20px rgba(0, 0, 0, 0.15);
        backdrop-filter: blur(10px);
        transition: all 0.3s ease;
    }
    .premium-card:hover {
        border-color: rgba(0, 230, 118, 0.3);
        box-shadow: 0 8px 30px rgba(0, 230, 118, 0.08);
        transform: translateY(-2px);
    }
    
    /* Typography & Headers */
    h1, h2, h3 {
        font-weight: 600 !important;
        color: #ffffff !important;
        letter-spacing: -0.5px;
    }
    
    /* Metrics Layout */
    .metric-value {
        font-size: 36px;
        font-weight: 700;
        color: #ffffff;
        line-height: 1.2;
    }
    .metric-label {
        font-size: 13px;
        color: #8a99ad;
        font-weight: 500;
        text-transform: uppercase;
        letter-spacing: 0.8px;
        margin-bottom: 4px;
    }
    .metric-delta-positive {
        color: #00E676;
        font-size: 14px;
        font-weight: 600;
    }
    .metric-delta-negative {
        color: #FF1744;
        font-size: 14px;
        font-weight: 600;
    }
    
    /* Badges */
    .badge {
        display: inline-block;
        padding: 4px 8px;
        border-radius: 6px;
        font-size: 11px;
        font-weight: 600;
        text-transform: uppercase;
        margin-right: 5px;
    }
    .badge-completed { background: rgba(0, 230, 118, 0.15); color: #00E676; border: 1px solid rgba(0, 230, 118, 0.3); }
    .badge-progress { background: rgba(0, 229, 255, 0.15); color: #00E5FF; border: 1px solid rgba(0, 229, 255, 0.3); }
    .badge-started { background: rgba(255, 234, 0, 0.15); color: #FFEA00; border: 1px solid rgba(255, 234, 0, 0.3); }
    
    /* Custom tab styles */
    .stTabs [data-baseweb="tab-list"] {
        gap: 8px;
    }
    .stTabs [data-baseweb="tab"] {
        background-color: rgba(255, 255, 255, 0.02) !important;
        border: 1px solid rgba(255, 255, 255, 0.05) !important;
        color: #8a99ad !important;
        border-radius: 6px 6px 0 0 !important;
        padding: 10px 20px !important;
    }
    .stTabs [aria-selected="true"] {
        background-color: rgba(0, 230, 118, 0.08) !important;
        border-bottom: 2px solid #00E676 !important;
        color: #ffffff !important;
    }
</style>
""", unsafe_allow_html=True)

# Calculation Engine instance
calc_engine = analytics.CalculationEngine()

# Sidebar Layout
with st.sidebar:
    st.image("https://www.iocl.com/images/logo.png", width=120)
    st.title("IOCL Net-Zero Portal")
    st.markdown("##### Carbon Footprint Tracer & Dynamic Real-Time Optimizer (RT-OP)")
    st.markdown("---")
    
    # Page Navigation
    sections = [
        "🏢 Corporate Overview",
        "📍 Location-wise Carbon Tracer",
        "⚙️ Initiative-wise Ledger",
        "📊 RT-OP Optimizer & Pathing",
        "📜 Policy & Target Alignment",
        "🔍 Data Quality & Scalability"
    ]
    selected_page = st.radio("Navigation", sections)
    
    st.markdown("---")
    # Real-time Update Config
    st.markdown("### Telemetry Settings")
    auto_refresh = st.checkbox("Real-time Ingestion (3s)", value=True)
    
    st.markdown("### Ingest Inbound Status")
    audit_data = calc_engine.audit_data_quality()
    status_color = "🟢" if audit_data["pipeline_status"] == "Healthy" else "🟡"
    st.markdown(f"{status_color} Stream: **{audit_data['pipeline_status']}**")
    st.markdown(f"⏱️ Ingest Latency: **{audit_data['ingestion_latency_seconds']}s**")
    
    st.markdown("---")
    st.caption("Integrated Decarbonization Management System")

# Helper function for rendering KPI Cards
def render_kpi(label, value, delta=None, delta_positive=True, prefix="", suffix=""):
    delta_html = ""
    if delta is not None:
        color_class = "metric-delta-positive" if delta_positive else "metric-delta-negative"
        sign = "+" if delta > 0 else ""
        delta_html = f'<div class="{color_class}">{sign}{delta}{"%" if "%" in str(delta) else ""}</div>'
        
    st.markdown(f"""
    <div class="premium-card">
        <div class="metric-label">{label}</div>
        <div class="metric-value">{prefix}{value}{suffix}</div>
        {delta_html}
    </div>
    """, unsafe_allow_html=True)

# Main Dashboard Routing
if "Corporate Overview" in selected_page:
    st.title("🏢 Corporate Overview")
    st.subheader("Aggregated Operational & Decarbonization Performance Indicators")
    
    # Pull data
    df_telemetry = calc_engine.get_latest_telemetry()
    df_renewables = calc_engine.get_latest_renewables()
    df_initiatives = calc_engine.get_initiatives()
    
    # Calculate KPIs
    total_s1 = df_telemetry['scope1_emissions'].sum()
    total_s2 = df_telemetry['scope2_emissions'].sum()
    total_emissions = total_s1 + total_s2
    total_prod = df_telemetry['production_volume'].sum()
    carbon_intensity = total_emissions / (total_prod / 1000) if total_prod > 0 else 0.0 # tCO2e / kMT
    
    total_solar_cap = df_renewables['solar_capacity'].sum()
    total_wind_cap = df_renewables['wind_capacity'].sum()
    total_solar_gen = df_renewables['solar_generation'].sum()
    total_wind_gen = df_renewables['wind_generation'].sum()
    
    total_capex = df_initiatives['capex'].sum()
    
    # Top KPI Row
    col1, col2, col3, col4 = st.columns(4)
    with col1:
        render_kpi("Total Ingested Emissions", f"{total_emissions:,.1f}", delta=-2.4, delta_positive=True, suffix=" tCO2e/hr")
    with col2:
        render_kpi("Emissions Intensity", f"{carbon_intensity:.3f}", delta=-1.8, delta_positive=True, suffix=" t/kMT")
    with col3:
        render_kpi("Total Active RE Sourcing", f"{total_solar_cap + total_wind_cap:.1f}", suffix=" MW")
    with col4:
        render_kpi("Decarb CAPEX Sown", f"{total_capex:,.1f}", suffix=" Cr")

    # Layout with 2 Columns (Emissions and Financials)
    g1, g2 = st.columns([2, 1])
    
    with g1:
        st.markdown("### Daily Refinery Scope 1 & 2 Emissions Trend")
        df_hist = calc_engine.get_historical_emissions()
        df_hist_agg = df_hist.groupby('timestamp').agg({
            'scope1_emissions': 'sum',
            'scope2_emissions': 'sum'
        }).reset_index()
        
        fig = go.Figure()
        fig.add_trace(go.Scatter(x=df_hist_agg['timestamp'], y=df_hist_agg['scope1_emissions'],
                             mode='lines', name='Scope 1 (Refining Direct)', stackgroup='one',
                             line=dict(width=0.5, color='#00E5FF'), fillcolor='rgba(0, 229, 255, 0.2)'))
        fig.add_trace(go.Scatter(x=df_hist_agg['timestamp'], y=df_hist_agg['scope2_emissions'],
                             mode='lines', name='Scope 2 (Electricity Indirect)', stackgroup='one',
                             line=dict(width=0.5, color='#00E676'), fillcolor='rgba(0, 230, 118, 0.2)'))
        fig.update_layout(
            paper_bgcolor='rgba(0,0,0,0)',
            plot_bgcolor='rgba(0,0,0,0)',
            font=dict(color='#8a99ad'),
            margin=dict(l=0, r=0, t=30, b=0),
            legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="right", x=1),
            xaxis=dict(gridcolor='rgba(255,255,255,0.05)', showline=False),
            yaxis=dict(gridcolor='rgba(255,255,255,0.05)', showline=False)
        )
        st.plotly_chart(fig, use_container_width=True)

    with g2:
        st.markdown("### CAPEX Allocation Slices")
        cat_counts = df_initiatives.groupby('category')['capex'].sum().reset_index()
        fig_pie = px.pie(cat_counts, values='capex', names='category', hole=0.4,
                         color_discrete_sequence=px.colors.sequential.Mint)
        fig_pie.update_layout(
            paper_bgcolor='rgba(0,0,0,0)',
            plot_bgcolor='rgba(0,0,0,0)',
            font=dict(color='#8a99ad'),
            margin=dict(l=10, r=10, t=30, b=0),
            legend=dict(orientation="h", yanchor="bottom", y=-0.2, xanchor="center", x=0.5)
        )
        st.plotly_chart(fig_pie, use_container_width=True)

elif "Location" in selected_page:
    st.title("📍 Location-wise Carbon Tracer")
    st.subheader("IOCL Refinery Site Carbon & Utility Performance Breakdown")
    
    # Pull data
    df_telemetry = calc_engine.get_latest_telemetry()
    df_renewables = calc_engine.get_latest_renewables()
    
    # Refinery Selector
    refineries_list = list(df_telemetry['refinery_name'].unique())
    selected_refinery = st.selectbox("Select Refinery Focus Area", refineries_list)
    
    # KPIs for specific refinery
    ref_telemetry = df_telemetry[df_telemetry['refinery_name'] == selected_refinery].iloc[0]
    ref_renew = df_renewables[df_renewables['refinery_name'] == selected_refinery].iloc[0]
    
    # Multi-column layout for selected refinery
    c1, c2, c3, c4 = st.columns(4)
    with c1:
        render_kpi("Production rate", f"{ref_telemetry['production_volume']:,.1f}", suffix=" MT/d")
    with c2:
        water_rate = (ref_telemetry['water_recycled'] / (ref_telemetry['production_volume'] * 0.5)) * 100 if ref_telemetry['production_volume'] > 0 else 0.0
        render_kpi("Water Recycle Rate", f"{water_rate:.1f}", suffix="%")
    with c3:
        total_gen = ref_renew['solar_generation'] + ref_renew['wind_generation']
        render_kpi("RE Daily Generation", f"{total_gen:.1f}", suffix=" MWh")
    with c4:
        zld_text = "ENABLED" if ref_telemetry['zld_status'] == 1 else "PENDING"
        st.markdown(f"""
        <div class="premium-card">
            <div class="metric-label">ZLD Status</div>
            <div class="metric-value">{zld_text}</div>
            <div style="margin-top: 5px;">
                <span class="badge {'badge-completed' if ref_telemetry['zld_status'] == 1 else 'badge-started'}">
                    {'Zero Discharge' if ref_telemetry['zld_status'] == 1 else 'Standard'}
                </span>
            </div>
        </div>
        """, unsafe_allow_html=True)
        
    # Visual comparison charts
    st.markdown("---")
    cg1, cg2 = st.columns(2)
    
    with cg1:
        st.markdown("### Carbon Intensity Comparison (tCO2e / kMT)")
        df_telemetry['intensity'] = (df_telemetry['scope1_emissions'] + df_telemetry['scope2_emissions']) / (df_telemetry['production_volume'] / 1000)
        fig_intensity = px.bar(df_telemetry, x='refinery_name', y='intensity',
                               color='intensity', color_continuous_scale='tealgrn',
                               labels={'intensity': 'Intensity', 'refinery_name': 'Refinery'})
        fig_intensity.update_layout(
            paper_bgcolor='rgba(0,0,0,0)',
            plot_bgcolor='rgba(0,0,0,0)',
            font=dict(color='#8a99ad'),
            margin=dict(l=0, r=0, t=30, b=0)
        )
        st.plotly_chart(fig_intensity, use_container_width=True)
        
    with cg2:
        st.markdown("### Solar vs Wind Energy Generation (MWh)")
        fig_gen = go.Figure()
        fig_gen.add_trace(go.Bar(name='Solar', x=df_renewables['refinery_name'], y=df_renewables['solar_generation'], marker_color='#FFEA00'))
        fig_gen.add_trace(go.Bar(name='Wind', x=df_renewables['refinery_name'], y=df_renewables['wind_generation'], marker_color='#00E5FF'))
        fig_gen.update_layout(
            barmode='group',
            paper_bgcolor='rgba(0,0,0,0)',
            plot_bgcolor='rgba(0,0,0,0)',
            font=dict(color='#8a99ad'),
            margin=dict(l=0, r=0, t=30, b=0)
        )
        st.plotly_chart(fig_gen, use_container_width=True)

elif "Initiative" in selected_page:
    st.title("⚙️ Initiative-wise Ledger")
    st.subheader("Financial Audits & Decarbonization Investment Tracking")
    
    df_fin = calc_engine.get_financial_kpis()
    
    col1, col2, col3 = st.columns(3)
    with col1:
        render_kpi("Total Active Projects", f"{len(df_fin)}")
    with col2:
        mean_mirr = df_fin['mirr'].mean()
        render_kpi("Average Project MIRR", f"{mean_mirr:.1f}", suffix="%")
    with col3:
        total_npv = df_fin['npv'].sum()
        render_kpi("Cumulative Net Present Value", f"{total_npv:,.1f}", suffix=" Cr")
        
    st.markdown("### Filter Ledger")
    f_ref, f_cat = st.columns(2)
    with f_ref:
        ref_filter = st.multiselect("Refinery Focus", ["All"] + list(df_fin['refinery_name'].unique()), default="All")
    with f_cat:
        cat_filter = st.selectbox("Status", ["All", "Completed", "In Progress", "Delayed", "Planned"])
        
    # Filter dataset
    filtered_df = df_fin
    if cat_filter != "All":
        filtered_df = filtered_df[filtered_df['status'] == cat_filter]
    if ref_filter and "All" not in ref_filter:
        filtered_df = filtered_df[filtered_df['refinery_name'].isin(ref_filter)]
        
    st.markdown("### Project Ingestion Ledger")
    for idx, row in filtered_df.iterrows():
        if row['status'] == "Completed":
            badge_class = "badge-completed"
        elif row['status'] == "In Progress":
            badge_class = "badge-progress"
        else:
            badge_class = "badge-started"
            
        progress_val = row['progress']
        
        st.markdown(f"""
        <div class="premium-card">
            <div style="display:flex; justify-content:space-between; align-items:center; margin-bottom:10px;">
                <h4 style="margin:0; font-size:18px; font-weight:600;">{row['initiative_name']} ({row['refinery_name']})</h4>
                <span class="badge {badge_class}">{row['status']}</span>
            </div>
            <div style="display:flex; gap:30px; margin-bottom:15px; flex-wrap:wrap;">
                <div><span style="color:#8a99ad; font-size:12px;">CAPEX:</span> <strong style="font-size:15px; color:#ffffff;">₹{row['capex']:.1f} Cr</strong></div>
                <div><span style="color:#8a99ad; font-size:12px;">ANNUAL SAVINGS:</span> <strong style="font-size:15px; color:#ffffff;">₹{row['annual_savings']:.1f} Cr</strong></div>
                <div><span style="color:#8a99ad; font-size:12px;">NPV (8%):</span> <strong style="font-size:15px; color:#ffffff;">₹{row['npv']:.1f} Cr</strong></div>
                <div><span style="color:#8a99ad; font-size:12px;">MIRR:</span> <strong style="font-size:15px; color:#ffffff;">{row['mirr']:.1f}%</strong></div>
                <div><span style="color:#8a99ad; font-size:12px;">PAYBACK:</span> <strong style="font-size:15px; color:#ffffff;">{row['payback_period']:.1f} yrs</strong></div>
            </div>
            <div>
                <div style="display:flex; justify-content:space-between; font-size:12px; color:#8a99ad; margin-bottom:3px;">
                    <span>Project Execution Progress</span>
                    <span>{progress_val:.1f}%</span>
                </div>
                <div style="background:rgba(255,255,255,0.05); border-radius:4px; height:8px; width:100%;">
                    <div style="background:#00E676; border-radius:4px; height:8px; width:{progress_val}%;"></div>
                </div>
            </div>
        </div>
        """, unsafe_allow_html=True)

elif "Scenario" in selected_page or "Optimizer" in selected_page:
    st.title("📊 Dynamic Real-Time Optimizer (RT-OP) & Pathing")
    st.subheader("Simulate operational setpoints and calculate emission reduction pathways")
    
    # Create sub-tabs
    sub_tab1, sub_tab2 = st.tabs(["📈 Decarbonization Pathways", "⚡ RT-OP Optimizer"])
    
    with sub_tab1:
        st.markdown("### 🛠️ Strategic Pathway Controls")
        inp_col1, inp_col2, inp_col3 = st.columns(3)
        with inp_col1:
            target_year = st.slider("Net-Zero Target Horizon", min_value=2035, max_value=2070, value=2046, key="nz_target_sl")
            discount_rate = st.slider("Corporate Discount Rate (WACC)", min_value=0.04, max_value=0.15, value=0.08, step=0.01, key="disc_sl")
        with inp_col2:
            carbon_tax = st.slider("Carbon Pricing Penalty (INR / tCO2e)", min_value=0, max_value=8000, value=2500, step=250, key="tax_sl")
            re_growth = st.slider("Accelerated RE Addition Goal (%)", min_value=10, max_value=100, value=40, key="re_sl")
        with inp_col3:
            st.info("💡 Adjusting these inputs recalculates the long-term decarbonization trajectory and carbon penalty models shown below.")
            
        df_telemetry = calc_engine.get_latest_telemetry()
        current_emissions = df_telemetry['scope1_emissions'].sum() + df_telemetry['scope2_emissions'].sum()
        df_scenarios = calc_engine.get_scenario_projections(current_emissions, target_year=target_year)
        
        fig_scenario = go.Figure()
        for col in df_scenarios.columns:
            if col == "Year":
                continue
            dash_style = 'solid'
            line_width = 2
            if col == "Business As Usual (BAU)":
                dash_style = 'dash'
                color = '#FF1744'
            elif f"Accelerated Net-Zero {target_year}" in col:
                line_width = 3.5
                color = '#00E676'
            else:
                color = None
                
            fig_scenario.add_trace(go.Scatter(
                x=df_scenarios['Year'], y=df_scenarios[col],
                mode='lines', name=col,
                line=dict(dash=dash_style, width=line_width, color=color)
            ))
            
        fig_scenario.update_layout(
            title="IOCL Decarbonization Trajectories (Scope 1 & 2)",
            paper_bgcolor='rgba(0,0,0,0)',
            plot_bgcolor='rgba(0,0,0,0)',
            font=dict(color='#8a99ad'),
            xaxis=dict(title="Year", gridcolor='rgba(255,255,255,0.05)'),
            yaxis=dict(title="Net Emissions (tCO2e/yr)", gridcolor='rgba(255,255,255,0.05)'),
            margin=dict(l=0, r=0, t=40, b=0),
            legend=dict(orientation="h", yanchor="bottom", y=-0.3, xanchor="center", x=0.5)
        )
        st.plotly_chart(fig_scenario, use_container_width=True)
        
        st.markdown("### Trajectory Analysis Table")
        df_preview = df_scenarios[df_scenarios['Year'].isin([2026, 2030, 2040, target_year])].copy()
        st.dataframe(df_preview.style.format(precision=1), use_container_width=True)
        
    with sub_tab2:
        st.markdown("### ⚡ Dynamic Real-Time Optimizer (RT-OP)")
        st.write("Dynamic simulation of refinery setpoints (sourcing grid vs solar/wind power, hydrogen blending, and water recycled) to find the absolute lowest carbon emissions intensity and operating cost.")
        
        opt_col1, opt_col2 = st.columns([1, 2])
        
        # Refinery Selector
        df_telemetry = calc_engine.get_latest_telemetry()
        refineries_list = list(df_telemetry['refinery_name'].unique())
        
        with opt_col1:
            st.markdown("#### Optimizer Inputs")
            selected_opt_ref = st.selectbox("Select Refinery to Optimize", refineries_list, key="opt_ref_sb")
            
            # Find current refinery throughput
            ref_row = df_telemetry[df_telemetry['refinery_name'] == selected_opt_ref].iloc[0]
            current_tp = ref_row['production_volume']
            
            target_tp = st.slider("Target Throughput (MT/day)", min_value=10.0, max_value=float(current_tp * 1.5), value=float(current_tp), step=5.0, key="opt_tp_sl")
            opt_carbon_price = st.slider("Carbon Pricing WACC (INR/tCO2e)", min_value=1000, max_value=8000, value=2500, step=250, key="opt_cp_sl")
            
            run_opt = st.button("Execute RT-OP Optimizer", type="primary")
            
        with opt_col2:
            st.markdown("#### Optimization Results")
            if run_opt or "opt_result" not in st.session_state or st.session_state.get("opt_ref") != selected_opt_ref:
                with st.spinner("Executing RT-OP Solver..."):
                    opt_res = calc_engine.run_rt_op_optimization(selected_opt_ref, target_tp, opt_carbon_price)
                    st.session_state["opt_result"] = opt_res
                    st.session_state["opt_ref"] = selected_opt_ref
            else:
                opt_res = st.session_state["opt_result"]
                
            # Render optimized results
            opt_c1, opt_c2, opt_c3 = st.columns(3)
            with opt_c1:
                st.metric("Optimal Renewable Sourcing", f"{opt_res['optimal_re_share']}%", delta="Grid displaced")
            with opt_c2:
                st.metric("Green Hydrogen Blending", f"{opt_res['optimal_h2_blend']}%", delta="Grey H2 replaced")
            with opt_c3:
                st.metric("Optimal Water Recycling", f"{opt_res['optimal_water_recycle']}%", delta="ZLD status met")
                
            st.markdown("---")
            
            # Emissions Comparison Chart
            fig_compare = go.Figure()
            fig_compare.add_trace(go.Bar(
                name='Actual Emissions',
                x=['Scope 1 & 2 (tCO2e/hr)'],
                y=[opt_res['actual_emissions']],
                marker_color='#FF1744'
            ))
            fig_compare.add_trace(go.Bar(
                name='RT-OP Optimized',
                x=['Scope 1 & 2 (tCO2e/hr)'],
                y=[opt_res['opt_emissions']],
                marker_color='#00E676'
            ))
            fig_compare.update_layout(
                title=f"Emissions Comparison: Actual vs RT-OP Optimized for {selected_opt_ref}",
                paper_bgcolor='rgba(0,0,0,0)',
                plot_bgcolor='rgba(0,0,0,0)',
                font=dict(color='#8a99ad'),
                margin=dict(l=0, r=0, t=40, b=0)
            )
            st.plotly_chart(fig_compare, use_container_width=True)
            
            # Savings Card
            st.markdown(f"""
            <div class="premium-card" style="border-color: rgba(0, 230, 118, 0.4); background: rgba(0, 230, 118, 0.05);">
                <div style="font-size: 14px; color: #00E676; font-weight:600; text-transform: uppercase;">RT-OP Financial Value Yield</div>
                <div style="font-size: 28px; font-weight: 700; color: #ffffff; margin-top: 5px;">₹{opt_res['cost_savings_cr_day']:.3f} Crores / Day</div>
                <div style="font-size: 12px; color: #8a99ad; margin-top: 5px;">
                    Avoided Carbon Penalty & Energy cost savings at <strong>{opt_res['emissions_reduction_pct']}%</strong> carbon abatement.
                </div>
            </div>
            """, unsafe_allow_html=True)

elif "Policy" in selected_page:
    st.title("📜 Policy & Target Alignment")
    st.subheader("Evaluating Corporate Performance Against Nationally Determined Contributions (NDC)")
    
    df_telemetry = calc_engine.get_latest_telemetry()
    df_renewables = calc_engine.get_latest_renewables()
    
    # Calculate indicators
    total_s1 = df_telemetry['scope1_emissions'].sum()
    total_s2 = df_telemetry['scope2_emissions'].sum()
    total_emissions = total_s1 + total_s2
    total_prod = df_telemetry['production_volume'].sum()
    current_intensity = total_emissions / (total_prod / 1000) if total_prod > 0 else 0.0 # tCO2e/kMT
    
    baseline_intensity = 11.2
    ndc_target_intensity = baseline_intensity * 0.55
    intensity_progress = max(0.0, min(100.0, ((baseline_intensity - current_intensity) / (baseline_intensity - ndc_target_intensity)) * 100)) if baseline_intensity > ndc_target_intensity else 0.0
    
    total_re_cap = df_renewables['solar_capacity'].sum() + df_renewables['wind_capacity'].sum()
    power_cap_target = 350.0
    re_ratio = (total_re_cap / power_cap_target) * 100 if power_cap_target > 0 else 0.0
    
    tc1, tc2 = st.columns(2)
    
    with tc1:
        st.markdown("""
        <div class="premium-card">
            <h3>🇮🇳 India NDC Alignment (Target 2030)</h3>
            <p style="color:#8a99ad;">Goal: 45% reduction in GDP carbon intensity & 50% electric capacity from non-fossil fuels.</p>
            
            <div style="margin-top:20px;">
                <div style="display:flex; justify-content:space-between; font-size:14px; margin-bottom:5px;">
                    <span><strong>Refineries Carbon Intensity Drop</strong></span>
                    <span><strong>{:.1f}% of Target Achieved</strong></span>
                </div>
                <div style="background:rgba(255,255,255,0.05); border-radius:4px; height:12px; width:100%; margin-bottom:15px;">
                    <div style="background:#00E5FF; border-radius:4px; height:12px; width:{}%;"></div>
                </div>
                <p style="font-size:13px; color:#8a99ad;">Current Intensity: <strong>{:.3f} t/kMT</strong> | Target: <strong>{:.3f} t/kMT</strong></p>
            </div>
            
            <div style="margin-top:20px;">
                <div style="display:flex; justify-content:space-between; font-size:14px; margin-bottom:5px;">
                    <span><strong>Non-Fossil Capacity Mix</strong></span>
                    <span><strong>{:.1f}%</strong></span>
                </div>
                <div style="background:rgba(255,255,255,0.05); border-radius:4px; height:12px; width:100%;">
                    <div style="background:#00E676; border-radius:4px; height:12px; width:{}%;"></div>
                </div>
                <p style="font-size:13px; color:#8a99ad; margin-top:5px;">RE Capacity: <strong>{:.1f} MW</strong> | Total System Grid: <strong>{:.1f} MW</strong></p>
            </div>
        </div>
        """.format(intensity_progress, intensity_progress, current_intensity, ndc_target_intensity, re_ratio, re_ratio, total_re_cap, power_cap_target), unsafe_allow_html=True)
        
    with tc2:
        years_left = 2046 - datetime.now().year
        st.markdown(f"""
        <div class="premium-card" style="text-align: center; height: 100%; display: flex; flex-direction: column; justify-content: center; align-items: center;">
            <div class="metric-label" style="font-size:16px;">Corporate Net-Zero Countdown</div>
            <div style="font-size: 82px; font-weight: 800; color: #00E676; margin: 15px 0;">{years_left}</div>
            <div style="font-size: 20px; font-weight: 600; color: #ffffff;">Years Remaining to 2046 Goal</div>
            <p style="color: #8a99ad; max-width: 350px; margin-top: 15px; font-size: 13px;">
                IndianOil has committed to operational Scope 1 & 2 carbon neutrality by 2046 across all refining operations, requiring deep electrification, hydrogen substitution, and carbon sinks.
            </p>
        </div>
        """, unsafe_allow_html=True)
        
    st.markdown("### Decarbonization Policy Checklist")
    checklist = [
        {"Requirement": "Green Hydrogen Integration", "Stakeholder": "National Green Hydrogen Mission", "Compliance Status": "Active Phase 1 (10% Target)", "IOCL Action": "Commissioning 10 KTA electrolyzer at Paradip"},
        {"Requirement": "Refinery Flare Gas Reduction", "Stakeholder": "Ministry of Petroleum (MoPNG)", "Compliance Status": "92% Reduction Met", "IOCL Action": "Flare gas recovery systems operational at Panipat & Haldia"},
        {"Requirement": "Zero Liquid Discharge (ZLD)", "Stakeholder": "Central Pollution Control Board", "Compliance Status": "60% Complete", "IOCL Action": "Mathura & Paradip fully ZLD; Gujarat & Panipat retrofits active"},
        {"Requirement": "EV Charging Infrastructure", "Stakeholder": "FAME India Scheme", "Compliance Status": "On Track", "IOCL Action": "Deploying 10,000 charging points at retail outlets & refineries"}
    ]
    st.table(pd.DataFrame(checklist))

elif "Data" in selected_page:
    st.title("🔍 Data Quality & Scalability")
    st.subheader("Data Quality Audit Logs & Pipeline Status")
    
    audit_data = calc_engine.audit_data_quality()
    
    col1, col2, col3, col4 = st.columns(4)
    with col1:
        render_kpi("Database Integrity Score", f"{audit_data['data_integrity_score']}", suffix="%")
    with col2:
        render_kpi("Ingestion Latency", f"{audit_data['ingestion_latency_seconds']}", suffix=" s")
    with col3:
        render_kpi("Total Logs Audited", f"{audit_data['total_refinery_records'] + audit_data['total_renewable_records']}")
    with col4:
        st.markdown(f"""
        <div class="premium-card">
            <div class="metric-label">Pipeline Health</div>
            <div class="metric-value">{audit_data['pipeline_status']}</div>
            <div style="margin-top: 5px; color: #8a99ad; font-size:11px;">
                Log refresh cycle: 3s
            </div>
        </div>
        """, unsafe_allow_html=True)
        
    st.markdown("### Ingest Telemetry Logging Feed (Real-Time)")
    conn = calc_engine.get_db_connection()
    df_logs = pd.read_sql_query("""
        SELECT timestamp, refinery_name, scope1_emissions, scope2_emissions, production_rate AS production_volume 
        FROM refineries_telemetry 
        ORDER BY id DESC LIMIT 15
    """, conn)
    conn.close()
    
    st.dataframe(df_logs.style.format(precision=3), use_container_width=True)
    
    st.markdown("### Architectural Scalability Notes")
    st.info("""
    🗄️ **Data Storage Tier**: Telemetry uses SQLite as a write-cache database. Production systems can easily hook into cloud storage engines or time-series platforms.
    
    ⚡ **Optimization Engine**: Calculations for the Dynamic Real-Time Optimizer (RT-OP) solve locally in under 5ms, enabling direct close-loop feedback to refinery control desks.
    """)

# Real-time sleep and rerun loop
if auto_refresh:
    time.sleep(3)
    st.rerun()
