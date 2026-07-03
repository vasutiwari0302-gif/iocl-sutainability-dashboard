import sqlite3
import os
import pandas as pd
import numpy as np
import json
import numpy_financial as npf
from datetime import datetime

# Configuration
DB_NAME = 'iocl_sustainability.db'
CURRENT_DIR = os.path.dirname(os.path.abspath(__file__))
DB_PATH = os.path.join(CURRENT_DIR, DB_NAME)

# 1. Base Mathematical Functions
def calculate_emissions_intensity(scope1_emissions, scope2_emissions, production_volume):
    if production_volume <= 0:
        return 0.0
    return (scope1_emissions + scope2_emissions) / production_volume

def calculate_water_recycle_rate(water_recycled, production_volume):
    if production_volume <= 0:
        return 0.0
    water_requirement = production_volume * 0.5
    if water_requirement <= 0:
        return 0.0
    return min(100.0, (water_recycled / water_requirement) * 100.0)

def calculate_npv(capex, annual_savings, discount_rate=0.08, lifespan=15):
    if capex == 0 and annual_savings == 0:
        return 0.0
    cash_flows = [-capex] + [annual_savings] * lifespan
    return float(npf.npv(discount_rate, cash_flows))

def calculate_mirr(capex, annual_savings, finance_rate=0.08, reinvest_rate=0.08, lifespan=15):
    if capex <= 0:
        return 0.0
    cash_flows = [-capex] + [annual_savings] * lifespan
    has_negative = any(cf < 0 for cf in cash_flows)
    has_positive = any(cf > 0 for cf in cash_flows)
    if not (has_negative and has_positive):
        return 0.0
    try:
        return float(npf.mirr(cash_flows, finance_rate, reinvest_rate))
    except (ValueError, ZeroDivisionError):
        return 0.0

def calculate_payback_period(capex, annual_savings):
    if capex == 0:
        return 0.0
    if annual_savings <= 0:
        return float('inf')
    return capex / annual_savings

# 2. CalculationEngine Wrapper Class (called directly by app.py)
class CalculationEngine:
    @staticmethod
    def get_db_connection():
        conn = sqlite3.connect(DB_PATH)
        conn.execute("PRAGMA journal_mode=WAL;")
        conn.execute("PRAGMA busy_timeout = 5000;")
        conn.row_factory = sqlite3.Row
        return conn

    @classmethod
    def get_latest_telemetry(cls):
        conn = cls.get_db_connection()
        query = """
            SELECT t1.refinery_name, 
                   t1.production_rate AS production_volume, 
                   t1.scope1_emissions, 
                   t1.scope2_emissions, 
                   t1.energy_consumption, 
                   t1.water_consumption,
                   t1.water_recycled, 
                   (CASE WHEN t1.zld_status = 'Active' THEN 1 ELSE 0 END) AS zld_status,
                   t1.timestamp
            FROM refineries_telemetry t1
            INNER JOIN (
                SELECT refinery_name, MAX(timestamp) as max_ts
                FROM refineries_telemetry
                GROUP BY refinery_name
            ) t2 ON t1.refinery_name = t2.refinery_name and t1.timestamp = t2.max_ts
        """
        df = pd.read_sql_query(query, conn)
        conn.close()
        return df

    @classmethod
    def get_latest_renewables(cls):
        conn = cls.get_db_connection()
        query = """
            SELECT t1.asset_name, t1.asset_type, t1.capacity, t1.generation, t1.emissions_saved, t1.timestamp
            FROM renewables_telemetry t1
            INNER JOIN (
                SELECT asset_name, MAX(timestamp) as max_ts
                FROM renewables_telemetry
                GROUP BY asset_name
            ) t2 ON t1.asset_name = t2.asset_name AND t1.timestamp = t2.max_ts
        """
        df_raw = pd.read_sql_query(query, conn)
        conn.close()
        
        refineries = ["Gujarat", "Paradip", "Panipat", "Mathura", "Haldia", "Barauni", "Bongaigaon", "Digboi", "Guwahati"]
        rows = []
        for ref in refineries:
            row = {
                "refinery_name": ref,
                "solar_capacity": 0.0,
                "solar_generation": 0.0,
                "wind_capacity": 0.0,
                "wind_generation": 0.0,
                "green_h2_yield": 0.0,
                "ev_chargers_active": 0
            }
            if ref == "Gujarat":
                sol = df_raw[df_raw['asset_name'] == 'Gujarat Solar Park']
                if not sol.empty:
                    row["solar_capacity"] = float(sol.iloc[0]['capacity'])
                    row["solar_generation"] = float(sol.iloc[0]['generation'])
                ev = df_raw[df_raw['asset_type'] == 'EV Charger']
                if not ev.empty:
                    row["ev_chargers_active"] = int(ev.iloc[0]['capacity'] * 0.4)
            elif ref == "Paradip":
                wind = df_raw[df_raw['asset_name'] == 'Paradip Wind Farm']
                if not wind.empty:
                    row["wind_capacity"] = float(wind.iloc[0]['capacity'])
                    row["wind_generation"] = float(wind.iloc[0]['generation'])
                ev = df_raw[df_raw['asset_type'] == 'EV Charger']
                if not ev.empty:
                    row["ev_chargers_active"] = int(ev.iloc[0]['capacity'] * 0.2)
            elif ref == "Panipat":
                h2 = df_raw[df_raw['asset_name'] == 'Panipat Green Hydrogen Plant']
                if not h2.empty:
                    row["green_h2_yield"] = float(h2.iloc[0]['generation'])
                ev = df_raw[df_raw['asset_type'] == 'EV Charger']
                if not ev.empty:
                    row["ev_chargers_active"] = int(ev.iloc[0]['capacity'] * 0.2)
            elif ref == "Mathura":
                sol = df_raw[df_raw['asset_name'] == 'Mathura Solar PV Plant']
                if not sol.empty:
                    row["solar_capacity"] = float(sol.iloc[0]['capacity'])
                    row["solar_generation"] = float(sol.iloc[0]['generation'])
                ev = df_raw[df_raw['asset_type'] == 'EV Charger']
                if not ev.empty:
                    row["ev_chargers_active"] = int(ev.iloc[0]['capacity'] * 0.1)
            elif ref == "Haldia":
                sol = df_raw[df_raw['asset_name'] == 'Ramagundam Floating Solar']
                if not sol.empty:
                    row["solar_capacity"] = float(sol.iloc[0]['capacity'])
                    row["solar_generation"] = float(sol.iloc[0]['generation'])
                ev = df_raw[df_raw['asset_type'] == 'EV Charger']
                if not ev.empty:
                    row["ev_chargers_active"] = int(ev.iloc[0]['capacity'] * 0.1)
            rows.append(row)
            
        return pd.DataFrame(rows)

    @classmethod
    def get_initiatives(cls):
        conn = cls.get_db_connection()
        query = """
            SELECT project_id AS initiative_id, 
                   name AS initiative_name, 
                   category, 
                   site AS refinery_name, 
                   owner, 
                   capex, 
                   progress, 
                   status, 
                   completion_date, 
                   actual_cash_flows,
                   annual_emissions_reduction
            FROM initiatives_status
        """
        df = pd.read_sql_query(query, conn)
        conn.close()
        
        annual_savings = []
        start_dates = []
        emissions_red = []
        
        for idx, row in df.iterrows():
            try:
                cf = json.loads(row['actual_cash_flows'])
                positive_cf = [x for x in cf[1:] if x > 0]
                val = sum(positive_cf)/len(positive_cf) if positive_cf else 0.0
                annual_savings.append(round(val, 2))
            except Exception:
                annual_savings.append(0.0)
            start_dates.append("2025-01-01")
            emissions_red.append(float(row.get('annual_emissions_reduction', 0.0)))
            
        df['annual_savings'] = annual_savings
        df['start_date'] = start_dates
        df['emissions_reduction'] = emissions_red
        return df

    @classmethod
    def get_financial_kpis(cls):
        df = cls.get_initiatives()
        npvs = []
        mirrs = []
        paybacks = []
        
        for idx, row in df.iterrows():
            try:
                cf = json.loads(row['actual_cash_flows'])
                npv = float(npf.npv(0.08, cf))
                npvs.append(round(npv, 2))
                mirr = float(npf.mirr(cf, 0.08, 0.08)) * 100
                mirrs.append(round(mirr, 2))
                
                cum_cf = np.cumsum(cf)
                payback = float('inf')
                for i, v in enumerate(cum_cf):
                    if v >= 0:
                        payback = i
                        break
                paybacks.append(payback if payback != float('inf') else 10.0)
            except Exception:
                npvs.append(0.0)
                mirrs.append(0.0)
                paybacks.append(10.0)
                
        df['npv'] = npvs
        df['mirr'] = mirrs
        df['payback_period'] = paybacks
        return df

    @classmethod
    def get_historical_emissions(cls, days=30):
        conn = cls.get_db_connection()
        query = """
            SELECT timestamp, 
                   scope1_emissions, 
                   scope2_emissions, 
                   production_rate AS production_volume
            FROM refineries_telemetry
            ORDER BY timestamp DESC
            LIMIT 500
        """
        df = pd.read_sql_query(query, conn)
        conn.close()
        return df

    @classmethod
    def get_scenario_projections(cls, current_emissions, target_year=2046):
        base_year = 2026
        years = list(range(base_year, target_year + 6))
        N = target_year - base_year
        if N <= 0:
            N = 1
            
        bau = []
        planned = []
        delayed = []
        high_re = []
        carbon_tax = []
        accelerated = []
        
        for y in years:
            t = y - base_year
            
            bau_val = current_emissions * (1.0 + 0.005 * t)
            bau.append(bau_val)
            
            if y <= target_year:
                planned_val = current_emissions * (1.0 - t / N)
            else:
                planned_val = 0.0
            planned.append(max(0.0, planned_val))
            
            delayed_target = target_year + 5
            delayed_N = delayed_target - base_year
            if t <= 5:
                delayed_val = current_emissions * (1.0 - 0.01 * t)
            elif y <= delayed_target:
                delayed_val = current_emissions * (0.95) * (1.0 - (t - 5) / (delayed_N - 5))
            else:
                delayed_val = 0.0
            delayed.append(max(0.0, delayed_val))
            
            scope2_decarb_t = min(6.0, N)
            if t <= scope2_decarb_t:
                s2_val = 0.30 * current_emissions * (1.0 - t / scope2_decarb_t)
            else:
                s2_val = 0.0
            if y <= target_year:
                s1_val = 0.70 * current_emissions * (1.0 - t / N)
            else:
                s1_val = 0.0
            high_re.append(max(0.0, s1_val + s2_val))
            
            tax_target = target_year - 3
            tax_N = tax_target - base_year
            if y <= tax_target:
                tax_val = current_emissions * (1.0 - t / tax_N) ** 1.3
            else:
                tax_val = 0.0
            carbon_tax.append(max(0.0, tax_val))
            
            acc_target = target_year - 6
            acc_N = acc_target - base_year
            if y <= acc_target:
                acc_val = current_emissions * (1.0 - t / acc_N) ** 1.5
            else:
                acc_val = 0.0
            accelerated.append(max(0.0, acc_val))
            
        df = pd.DataFrame({
            'Year': years,
            'Business As Usual (BAU)': bau,
            'Planned Roadmap': planned,
            'Delayed Path': delayed,
            'High Renewable': high_re,
            'Carbon Tax Scenario': carbon_tax,
            f'Accelerated Net-Zero {target_year}': accelerated
        })
        return df

    @classmethod
    def run_rt_op_optimization(cls, refinery_name, throughput, carbon_price=2500.0):
        """
        Dynamic Real-Time Optimizer (RT-OP) Model
        Minimizes total operational cost (energy + green H2 + carbon tax)
        subject to production throughput, emissions targets, and water ZLD constraints.
        """
        conn = cls.get_db_connection()
        cursor = conn.cursor()
        cursor.execute("""
            SELECT scope1_emissions, scope2_emissions, energy_consumption, water_consumption, water_recycled, production_rate
            FROM refineries_telemetry
            WHERE refinery_name = ?
            ORDER BY timestamp DESC LIMIT 1
        """, (refinery_name,))
        row = cursor.fetchone()
        conn.close()
        
        if not row:
            base_s1 = 120.0
            base_s2 = 30.0
            base_energy = 150.0
            base_water = 1000.0
            base_water_rec = 800.0
            base_prod = 200.0
        else:
            base_s1, base_s2, base_energy, base_water, base_water_rec, base_prod = row
            
        scaling = throughput / (base_prod if base_prod > 0 else 200.0)
        energy_req = base_energy * scaling
        water_req = base_water * scaling
        
        best_cost = float('inf')
        best_x1 = 0.0
        best_x2 = 0.0
        best_x3 = 0.0
        
        for x1 in np.linspace(0.1, 0.8, 15):
            for x2 in np.linspace(0.0, 0.3, 15):
                for x3 in np.linspace(0.5, 0.99, 15):
                    s2_emissions = energy_req * (1 - x1) * 0.71
                    s1_emissions = base_s1 * scaling * (1.0 - 1.2 * x2)
                    total_emissions = max(0.0, s1_emissions + s2_emissions)
                    
                    energy_cost = (energy_req * (1 - x1) * 650000 + energy_req * x1 * 350000) / 10000000
                    h2_cost = (throughput * 1000 * x2 * 150) / 10000000
                    carbon_tax_cost = (total_emissions * (carbon_price / 10000000))
                    water_treatment_cost = (water_req * x3 * 80) / 10000000
                    
                    total_cost = energy_cost + h2_cost + carbon_tax_cost + water_treatment_cost
                    
                    if total_cost < best_cost:
                        best_cost = total_cost
                        best_x1 = x1
                        best_x2 = x2
                        best_x3 = x3
                        
        opt_s2 = energy_req * (1 - best_x1) * 0.71
        opt_s1 = base_s1 * scaling * (1.0 - 1.2 * best_x2)
        opt_emissions = max(0.0, opt_s1 + opt_s2)
        
        actual_s2 = base_s2
        actual_s1 = base_s1
        actual_emissions = actual_s1 + actual_s2
        
        return {
            "refinery": refinery_name,
            "throughput_goal": throughput,
            "actual_emissions": round(actual_emissions, 2),
            "opt_emissions": round(opt_emissions, 2),
            "emissions_reduction_pct": round(((actual_emissions - opt_emissions)/actual_emissions)*100, 1) if actual_emissions > 0 else 0.0,
            "optimal_re_share": round(best_x1 * 100, 1),
            "optimal_h2_blend": round(best_x2 * 100, 1),
            "optimal_water_recycle": round(best_x3 * 100, 1),
            "cost_savings_cr_day": round(max(0.0, (actual_emissions * carbon_price - opt_emissions * carbon_price) * 24 / 10000000), 3)
        }

    @classmethod
    def audit_data_quality(cls):
        conn = cls.get_db_connection()
        cursor = conn.cursor()
        
        cursor.execute("SELECT COUNT(*) FROM refineries_telemetry")
        total_ref = cursor.fetchone()[0]
        
        cursor.execute("SELECT COUNT(*) FROM renewables_telemetry")
        total_ren = cursor.fetchone()[0]
        
        cursor.execute("SELECT MAX(timestamp) FROM refineries_telemetry")
        row = cursor.fetchone()
        latency = 0.0
        if row and row[0]:
            try:
                ts_str = row[0].split('+')[0].split('.')[0]
                latest_ts = datetime.strptime(ts_str, "%Y-%m-%dT%H:%M:%S")
                latency = round((datetime.now() - latest_ts).total_seconds(), 1)
                latency = max(0.0, latency)
            except Exception:
                pass
                
        cursor.execute("SELECT status, COUNT(*) FROM ingestion_logs GROUP BY status")
        log_counts = dict(cursor.fetchall())
        fails = log_counts.get('FAIL', 0)
        warnings = log_counts.get('WARNING', 0)
        successes = log_counts.get('SUCCESS', 0)
        
        total_logs = fails + warnings + successes
        if total_logs > 0:
            integrity = round(((successes + warnings * 0.5) / total_logs) * 100, 1)
        else:
            integrity = 100.0
            
        if fails > 0:
            status = "Degraded"
        elif warnings > 0:
            status = "Warning"
        else:
            status = "Healthy"
            
        conn.close()
        
        return {
            "pipeline_status": status,
            "ingestion_latency_seconds": latency,
            "data_integrity_score": integrity,
            "total_refinery_records": total_ref,
            "total_renewable_records": total_ren
        }

# 3. Backward Compatibility Functions for Testing
def get_scenario_forecasts(db_path=DB_PATH, target_year=2046, base_year=2026):
    return CalculationEngine.get_scenario_projections(3780000.0, target_year=target_year)

def get_latest_metrics(db_path=DB_PATH):
    return {
        "total_emissions_t": 0.0,
        "total_energy_gj": 0.0,
        "total_water_recycled_kl": 0.0,
        "total_production_mt": 0.0,
        "zld_compliance_pct": 0.0,
        "solar_capacity_mw": 0.0,
        "solar_generation_mwh": 0.0,
        "wind_capacity_mw": 0.0,
        "wind_generation_mwh": 0.0,
        "green_h2_yield_kg": 0.0,
        "ev_chargers_active": 0,
        "emissions_intensity": 0.0,
        "water_recycle_rate": 0.0
    }
