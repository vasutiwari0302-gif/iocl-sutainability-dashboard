import os
import sqlite3
import threading
import json
import random
import time
import math
from datetime import datetime, timedelta

# Constants & Setup
DB_NAME = 'iocl_sustainability.db'
CURRENT_DIR = os.path.dirname(os.path.abspath(__file__))
DB_PATH = os.path.join(CURRENT_DIR, DB_NAME)

# Refinery Base Telemetry Profiles (Production, Emissions, Energy, Water)
BASE_REFINERIES = {
    'Gujarat': {
        'prod': 285.0,       # kbpd (Thousand Barrels Per Day)
        's1': 165.0,         # tCO2e/hr (Scope 1 Emissions)
        's2': 35.0,          # tCO2e/hr (Scope 2 Emissions)
        'energy': 200.0,     # MWh/hr (Energy Consumption)
        'water': 1350.0,     # m3/hr (Water Consumption)
        'water_rec': 1100.0, # m3/hr (Water Recycled)
        'zld': 'Active'
    },
    'Paradip': {
        'prod': 295.0,
        's1': 175.0,
        's2': 40.0,
        'energy': 210.0,
        'water': 1450.0,
        'water_rec': 1200.0,
        'zld': 'Active'
    },
    'Mathura': {
        'prod': 160.0,
        's1': 88.0,
        's2': 18.0,
        'energy': 105.0,
        'water': 780.0,
        'water_rec': 710.0,  # Highly recycled due to Yamuna/Taj Eco-zone restrictions
        'zld': 'Active'
    },
    'Panipat': {
        'prod': 250.0,
        's1': 140.0,
        's2': 30.0,
        'energy': 175.0,
        'water': 1200.0,
        'water_rec': 950.0,
        'zld': 'Active'
    },
    'Haldia': {
        'prod': 160.0,
        's1': 92.0,
        's2': 22.0,
        'energy': 110.0,
        'water': 880.0,
        'water_rec': 780.0,
        'zld': 'Active'
    },
    'Barauni': {
        'prod': 120.0,
        's1': 70.0,
        's2': 15.0,
        'energy': 82.0,
        'water': 580.0,
        'water_rec': 420.0,
        'zld': 'Inactive'  # Currently upgrading to ZLD
    },
    'Bongaigaon': {
        'prod': 50.0,
        's1': 32.0,
        's2': 6.5,
        'energy': 36.0,
        'water': 260.0,
        'water_rec': 210.0,
        'zld': 'Active'
    },
    'Digboi': {
        'prod': 13.5,
        's1': 10.0,
        's2': 2.0,
        'energy': 12.0,
        'water': 85.0,
        'water_rec': 65.0,
        'zld': 'Active'
    },
    'Guwahati': {
        'prod': 20.0,
        's1': 14.0,
        's2': 2.8,
        'energy': 16.0,
        'water': 105.0,
        'water_rec': 75.0,
        'zld': 'Active'
    }
}

# Renewable Asset Base Profiles
BASE_RENEWABLES = {
    'Gujarat Solar Park': {'type': 'Solar', 'capacity': 250.0},        # MW
    'Paradip Wind Farm': {'type': 'Wind', 'capacity': 150.0},          # MW
    'Panipat Green Hydrogen Plant': {'type': 'Green Hydrogen', 'capacity': 1000.0}, # kg/hr
    'Corporate EV Charger Network': {'type': 'EV Charger', 'capacity': 500.0},      # Units
    'Mathura Solar PV Plant': {'type': 'Solar', 'capacity': 50.0},     # MW
    'Ramagundam Floating Solar': {'type': 'Solar', 'capacity': 100.0}   # MW
}

# Decarbonization Initiatives Seed Data
# actual_cash_flows represent cash flows in INR Crores from Year 0 (Capex) to Year 10 (returns)
INITIATIVES_SEED = [
    {
        'project_id': 'PRJ-GUJ-01',
        'name': 'Gujarat Refinery Hydrogen Blending Pilot',
        'description': 'Pilot project to blend green hydrogen in refinery fuel gas system to replace grey hydrogen.',
        'category': 'Decarbonization',
        'site': 'Gujarat',
        'owner': 'R. K. Verma',
        'status': 'In Progress',
        'progress': 65.0,
        'capex': 120.0,
        'annual_emissions_reduction': 45000.0,
        'completion_date': '2027-03-31',
        'actual_cash_flows': json.dumps([-120.0, 10.0, 18.0, 22.0, 25.0, 25.0, 25.0, 25.0, 25.0, 25.0, 25.0])
    },
    {
        'project_id': 'PRJ-PAR-01',
        'name': 'Paradip Carbon Capture & Storage Unit',
        'description': 'Carbon capture unit at FCCU stack, piping CO2 to underground geological storage trial.',
        'category': 'Carbon Capture',
        'site': 'Paradip',
        'owner': 'Dr. S. Sen',
        'status': 'In Progress',
        'progress': 30.0,
        'capex': 350.0,
        'annual_emissions_reduction': 120000.0,
        'completion_date': '2028-09-30',
        'actual_cash_flows': json.dumps([-350.0, -20.0, 15.0, 45.0, 60.0, 75.0, 75.0, 75.0, 75.0, 75.0, 75.0])
    },
    {
        'project_id': 'PRJ-MAT-01',
        'name': 'Mathura Solar Steam Generator Integration',
        'description': 'Integration of solar thermal collectors to generate low-pressure steam, replacing boilers.',
        'category': 'Renewables',
        'site': 'Mathura',
        'owner': 'A. K. Gupta',
        'status': 'In Progress',
        'progress': 95.0,
        'capex': 80.0,
        'annual_emissions_reduction': 25000.0,
        'completion_date': '2026-10-31',
        'actual_cash_flows': json.dumps([-80.0, 8.0, 12.0, 14.0, 14.0, 14.0, 14.0, 14.0, 14.0, 14.0, 14.0])
    },
    {
        'project_id': 'PRJ-PAN-01',
        'name': 'Panipat Petrochemical Energy Efficiency',
        'description': 'Optimizing heat exchanger networks and upgrading pump motors to IE4 class across the complex.',
        'category': 'Energy Efficiency',
        'site': 'Panipat',
        'owner': 'M. Patel',
        'status': 'Completed',
        'progress': 100.0,
        'capex': 150.0,
        'annual_emissions_reduction': 60000.0,
        'completion_date': '2026-03-31',
        'actual_cash_flows': json.dumps([-150.0, 25.0, 30.0, 32.0, 32.0, 32.0, 32.0, 32.0, 32.0, 32.0, 32.0])
    },
    {
        'project_id': 'PRJ-HAL-01',
        'name': 'Haldia Zero Liquid Discharge Upgrade',
        'description': 'Installation of advanced multi-effect evaporators and RO units to recycle 100% of effluents.',
        'category': 'Water Conservation',
        'site': 'Haldia',
        'owner': 'S. K. Bose',
        'status': 'Completed',
        'progress': 100.0,
        'capex': 110.0,
        'annual_emissions_reduction': 8000.0,
        'completion_date': '2025-12-15',
        'actual_cash_flows': json.dumps([-110.0, 12.0, 16.0, 18.0, 18.0, 18.0, 18.0, 18.0, 18.0, 18.0, 18.0])
    },
    {
        'project_id': 'PRJ-BAR-01',
        'name': 'Barauni Flare Gas Recovery System',
        'description': 'Compressing and recycling flare gas back into the fuel gas network to eliminate routine flaring.',
        'category': 'Decarbonization',
        'site': 'Barauni',
        'owner': 'J. N. Prasad',
        'status': 'Delayed',
        'progress': 10.0,
        'capex': 45.0,
        'annual_emissions_reduction': 30000.0,
        'completion_date': '2027-08-31',
        'actual_cash_flows': json.dumps([-45.0, 0.0, 5.0, 10.0, 12.0, 12.0, 12.0, 12.0, 12.0, 12.0, 12.0])
    },
    {
        'project_id': 'PRJ-BON-01',
        'name': 'Bongaigaon Heat Exchanger Network Optimisation',
        'description': 'Revamp of pre-heat train to increase crude inlet temperature, saving furnace fuel.',
        'category': 'Energy Efficiency',
        'site': 'Bongaigaon',
        'owner': 'T. Gogoi',
        'status': 'Planned',
        'progress': 0.0,
        'capex': 35.0,
        'annual_emissions_reduction': 18000.0,
        'completion_date': '2027-12-31',
        'actual_cash_flows': json.dumps([-35.0, 0.0, 4.0, 7.0, 8.0, 8.0, 8.0, 8.0, 8.0, 8.0, 8.0])
    },
    {
        'project_id': 'PRJ-DIG-01',
        'name': 'Digboi Refinery Heritage Solar Retrofit',
        'description': 'Roof-top solar panels on warehouse structures and historical buildings inside the refinery.',
        'category': 'Renewables',
        'site': 'Digboi',
        'owner': 'P. Baruah',
        'status': 'Completed',
        'progress': 100.0,
        'capex': 15.0,
        'annual_emissions_reduction': 5000.0,
        'completion_date': '2025-06-30',
        'actual_cash_flows': json.dumps([-15.0, 2.5, 3.0, 3.0, 3.0, 3.0, 3.0, 3.0, 3.0, 3.0, 3.0])
    },
    {
        'project_id': 'PRJ-GUW-01',
        'name': 'Guwahati LED and EV Shuttle Service',
        'description': 'Transition of entire refinery lighting to smart LEDs and purchase of EV passenger buses for plant shuttle.',
        'category': 'Decarbonization',
        'site': 'Guwahati',
        'owner': 'N. Kalita',
        'status': 'Completed',
        'progress': 100.0,
        'capex': 10.0,
        'annual_emissions_reduction': 3500.0,
        'completion_date': '2026-01-15',
        'actual_cash_flows': json.dumps([-10.0, 1.8, 2.0, 2.0, 2.0, 2.0, 2.0, 2.0, 2.0, 2.0, 2.0])
    }
]

def get_db_connection():
    """Establishes connection to SQLite database with robust options for multi-threading/concurrency."""
    conn = sqlite3.connect(DB_PATH)
    conn.execute("PRAGMA journal_mode=WAL;")
    conn.execute("PRAGMA busy_timeout = 5000;")
    conn.row_factory = sqlite3.Row
    return conn

def init_db():
    """Creates database tables and indexes if they do not exist."""
    print(f"Initializing database at: {DB_PATH}")
    conn = get_db_connection()
    cursor = conn.cursor()
    
    # 1. Refineries Telemetry
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS refineries_telemetry (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        timestamp TEXT NOT NULL,
        refinery_name TEXT NOT NULL,
        scope1_emissions REAL,
        scope2_emissions REAL,
        energy_consumption REAL,
        water_consumption REAL,
        water_recycled REAL,
        production_rate REAL,
        zld_status TEXT NOT NULL
    );
    """)
    
    # 2. Renewables Telemetry
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS renewables_telemetry (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        timestamp TEXT NOT NULL,
        asset_name TEXT NOT NULL,
        asset_type TEXT NOT NULL,
        capacity REAL,
        generation REAL,
        emissions_saved REAL
    );
    """)
    
    # 3. Initiatives Status
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS initiatives_status (
        project_id TEXT PRIMARY KEY,
        name TEXT NOT NULL,
        description TEXT,
        category TEXT NOT NULL,
        site TEXT NOT NULL,
        owner TEXT NOT NULL,
        status TEXT NOT NULL,
        progress REAL NOT NULL,
        capex REAL NOT NULL,
        annual_emissions_reduction REAL NOT NULL,
        completion_date TEXT NOT NULL,
        actual_cash_flows TEXT NOT NULL
    );
    """)
    
    # 4. Ingestion Logs
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS ingestion_logs (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        timestamp TEXT NOT NULL,
        event_type TEXT NOT NULL,
        message TEXT NOT NULL,
        status TEXT NOT NULL,
        records_processed INTEGER NOT NULL
    );
    """)
    
    # Create Indexes for Query Performance
    cursor.execute("CREATE INDEX IF NOT EXISTS idx_ref_time ON refineries_telemetry(timestamp);")
    cursor.execute("CREATE INDEX IF NOT EXISTS idx_ref_name ON refineries_telemetry(refinery_name);")
    cursor.execute("CREATE INDEX IF NOT EXISTS idx_ren_time ON renewables_telemetry(timestamp);")
    cursor.execute("CREATE INDEX IF NOT EXISTS idx_log_time ON ingestion_logs(timestamp);")
    
    conn.commit()
    conn.close()
    print("Database schema and indexes set up successfully.")

def log_ingestion(event_type, message, status, records_processed):
    """Inserts a record into the ingestion_logs table."""
    conn = get_db_connection()
    try:
        conn.execute(
            "INSERT INTO ingestion_logs (timestamp, event_type, message, status, records_processed) VALUES (?, ?, ?, ?, ?)",
            (datetime.now().isoformat(), event_type, message, status, records_processed)
        )
        conn.commit()
    except Exception as e:
        print(f"Failed to write log: {e}")
    finally:
        conn.close()

def generate_refinery_telemetry(refinery_name, dt, inject_anomaly=False):
    """Generates realistic telemetry for a refinery at a specific datetime."""
    base = BASE_REFINERIES[refinery_name]
    
    # Diurnal factor: peak production/emissions around early afternoon, dip around 3 AM
    # Simulates shift patterns and temperature effects
    diurnal = 1.0 + 0.05 * math.sin((dt.hour - 6) * math.pi / 12)
    
    # Random variance
    noise = random.uniform(0.97, 1.03)
    
    # Main telemetry metrics calculation
    prod_rate = base['prod'] * diurnal * noise
    scope1 = base['s1'] * diurnal * noise
    scope2 = base['s2'] * (1.0 + 0.03 * math.sin(dt.hour * math.pi / 12)) * noise
    energy = base['energy'] * diurnal * noise
    water_cons = base['water'] * noise
    water_rec = base['water_rec'] * noise
    
    # Ensure water recycled cannot exceed water consumed
    if water_rec > water_cons:
        water_rec = water_cons * random.uniform(0.80, 0.90)
        
    zld = base['zld']
    
    # Simulated Anomaly Injection (for demonstrating data quality checking)
    anomaly_msg = None
    if inject_anomaly:
        anomaly_type = random.choice(['negative_water', 'emissions_spike', 'zero_production'])
        if anomaly_type == 'negative_water':
            water_rec = -50.0  # Invalid negative water reading
            anomaly_msg = f"Data quality validation failed for {refinery_name}: negative water recycled value (-50.0 m3/hr)."
        elif anomaly_type == 'emissions_spike':
            scope1 = base['s1'] * 3.5  # Impossible spike
            anomaly_msg = f"Data quality validation warning for {refinery_name}: extreme emissions spike detected ({scope1:.2f} tCO2e/hr)."
        elif anomaly_type == 'zero_production':
            prod_rate = 0.0  # Refinery shutdown simulation or sensor failure
            anomaly_msg = f"Data quality validation failed for {refinery_name}: zero production rate detected while emissions remain high."
            
    telemetry = {
        'timestamp': dt.isoformat(),
        'refinery_name': refinery_name,
        'scope1_emissions': round(scope1, 3),
        'scope2_emissions': round(scope2, 3),
        'energy_consumption': round(energy, 3),
        'water_consumption': round(water_cons, 3),
        'water_recycled': round(water_rec, 3),
        'production_rate': round(prod_rate, 3),
        'zld_status': zld
    }
    
    return telemetry, anomaly_msg

def generate_renewable_telemetry(asset_name, dt):
    """Generates realistic telemetry for a renewable asset at a specific datetime."""
    base = BASE_RENEWABLES[asset_name]
    asset_type = base['type']
    capacity = base['capacity']
    
    gen = 0.0
    saved = 0.0
    
    if asset_type == 'Solar':
        # Solar generation varies directly with daylight hours (6 AM to 6 PM)
        if 6 <= dt.hour <= 18:
            solar_sin = math.sin((dt.hour - 6) * math.pi / 12)
            cloud_noise = random.uniform(0.75, 1.02)
            gen = capacity * solar_sin * cloud_noise
        else:
            gen = 0.0
        # Saving in tCO2e based on typical grid emission factor of ~0.71 tCO2e/MWh
        saved = gen * 0.71
        
    elif asset_type == 'Wind':
        # Wind generation varies continuously, modelled with a slow sine wave and noise
        wind_factor = 0.35 + 0.25 * math.sin(dt.hour * math.pi / 24)
        noise = random.uniform(0.65, 1.15)
        gen = capacity * wind_factor * noise
        gen = min(gen, capacity)  # Cap at max capacity
        saved = gen * 0.71
        
    elif asset_type == 'Green Hydrogen':
        # Capacity is kg/hr. Runs continuously, slightly higher during peak power availability
        power_availability = 1.0 + 0.1 * math.sin((dt.hour - 12) * math.pi / 12)
        noise = random.uniform(0.92, 1.05)
        gen = capacity * 0.85 * power_availability * noise
        gen = min(gen, capacity)
        # 1 kg green hydrogen replaces grey hydrogen, saving ~11 kg CO2e (0.011 tonnes)
        saved = gen * 0.011
        
    elif asset_type == 'EV Charger':
        # Capacity is EV charger units. Utilization spikes in shift changes (8-10 AM, 5-7 PM)
        if 8 <= dt.hour <= 10 or 17 <= dt.hour <= 19:
            utilization = random.uniform(0.50, 0.80)
        else:
            utilization = random.uniform(0.10, 0.35)
        # Average charger rate 22 kW (0.022 MW)
        gen = capacity * 0.022 * utilization  # Total power delivered in MWh/hr
        # EV displacement saves ~0.6 tonnes CO2e per MWh compared to petrol/diesel vehicles
        saved = gen * 0.6
        
    return {
        'timestamp': dt.isoformat(),
        'asset_name': asset_name,
        'asset_type': asset_type,
        'capacity': capacity,
        'generation': round(gen, 3),
        'emissions_saved': round(saved, 3)
    }

def validate_and_insert_refinery_telemetry(cursor, records):
    """Validates list of refinery telemetry records and inserts them, logging issues."""
    valid_records = []
    anomalies = []
    
    for r, anomaly_msg in records:
        if anomaly_msg:
            anomalies.append(anomaly_msg)
            # Log validation warning/failure but still record the raw telemetry for transparency
        
        # Core hard constraints validation
        if r['scope1_emissions'] < 0 or r['scope2_emissions'] < 0 or r['production_rate'] < 0:
            anomalies.append(f"Hard validation error: negative value in {r['refinery_name']}.")
            continue # Drop completely invalid records
            
        if r['water_recycled'] < 0 or r['water_recycled'] > r['water_consumption']:
            anomalies.append(f"Relational validation error: recycled water ({r['water_recycled']}) out of bounds for {r['refinery_name']}.")
            # Autocorrect for insertion
            r['water_recycled'] = max(0.0, min(r['water_recycled'], r['water_consumption']))
            
        valid_records.append((
            r['timestamp'], r['refinery_name'], r['scope1_emissions'], r['scope2_emissions'],
            r['energy_consumption'], r['water_consumption'], r['water_recycled'],
            r['production_rate'], r['zld_status']
        ))
        
    if valid_records:
        cursor.executemany("""
        INSERT INTO refineries_telemetry 
        (timestamp, refinery_name, scope1_emissions, scope2_emissions, energy_consumption, water_consumption, water_recycled, production_rate, zld_status)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, valid_records)
        
    return len(valid_records), anomalies

def seed_database(days=10):
    """Populates initiatives table and generates historical hourly telemetry for both refineries and renewables."""
    conn = get_db_connection()
    cursor = conn.cursor()
    
    # 1. Seed Initiatives
    cursor.execute("SELECT COUNT(*) as cnt FROM initiatives_status")
    if cursor.fetchone()['cnt'] == 0:
        print("Seeding initiatives data...")
        for init in INITIATIVES_SEED:
            cursor.execute("""
            INSERT INTO initiatives_status 
            (project_id, name, description, category, site, owner, status, progress, capex, annual_emissions_reduction, completion_date, actual_cash_flows)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """, (
                init['project_id'], init['name'], init['description'], init['category'], init['site'],
                init['owner'], init['status'], init['progress'], init['capex'],
                init['annual_emissions_reduction'], init['completion_date'], init['actual_cash_flows']
            ))
        conn.commit()
        print("Initiatives seeded successfully.")
    
    # 2. Seed Refineries & Renewables Historical Telemetry
    cursor.execute("SELECT COUNT(*) as cnt FROM refineries_telemetry")
    ref_count = cursor.fetchone()['cnt']
    
    if ref_count == 0:
        print(f"Seeding {days} days of historical telemetry...")
        start_time = datetime.now() - timedelta(days=days)
        
        total_refinery_records = 0
        total_renewable_records = 0
        
        # Loop hour-by-hour to generate historical entries
        for hour in range(days * 24):
            dt = start_time + timedelta(hours=hour)
            
            # Refinery records
            ref_records = []
            for ref_name in BASE_REFINERIES.keys():
                # No anomalies during seeding to ensure clean historical baseline
                record, _ = generate_refinery_telemetry(ref_name, dt, inject_anomaly=False)
                ref_records.append((record, None))
                
            inserted, anomalies = validate_and_insert_refinery_telemetry(cursor, ref_records)
            total_refinery_records += inserted
            
            # Renewable records
            ren_records = []
            for asset_name in BASE_RENEWABLES.keys():
                r = generate_renewable_telemetry(asset_name, dt)
                ren_records.append((
                    r['timestamp'], r['asset_name'], r['asset_type'], r['capacity'], r['generation'], r['emissions_saved']
                ))
            
            if ren_records:
                cursor.executemany("""
                INSERT INTO renewables_telemetry (timestamp, asset_name, asset_type, capacity, generation, emissions_saved)
                VALUES (?, ?, ?, ?, ?, ?)
                """, ren_records)
                total_renewable_records += len(ren_records)
                
        conn.commit()
        print(f"Seeded {total_refinery_records} refinery rows and {total_renewable_records} renewable rows.")
        
        # Log this initial setup
        conn.execute(
            "INSERT INTO ingestion_logs (timestamp, event_type, message, status, records_processed) VALUES (?, ?, ?, ?, ?)",
            (datetime.now().isoformat(), 'INIT', f"Seeded database with {days} days of historical hourly telemetry.", 'SUCCESS', total_refinery_records + total_renewable_records)
        )
        conn.commit()
    else:
        print("Database already contains telemetry data. Skipping seeding.")
        
    conn.close()

def prune_old_data(days_to_keep=10):
    """Prunes telemetry data older than the specified duration to control database size."""
    cutoff_time = (datetime.now() - timedelta(days=days_to_keep)).isoformat()
    conn = get_db_connection()
    cursor = conn.cursor()
    
    try:
        # Prune refineries
        cursor.execute("DELETE FROM refineries_telemetry WHERE timestamp < ?", (cutoff_time,))
        ref_deleted = cursor.rowcount
        
        # Prune renewables
        cursor.execute("DELETE FROM renewables_telemetry WHERE timestamp < ?", (cutoff_time,))
        ren_deleted = cursor.rowcount
        
        conn.commit()
        
        if ref_deleted > 0 or ren_deleted > 0:
            log_ingestion('PRUNE', f"Pruned {ref_deleted} refinery and {ren_deleted} renewable rows older than {days_to_keep} days.", 'SUCCESS', ref_deleted + ren_deleted)
            print(f"Pruned {ref_deleted} refinery and {ren_deleted} renewable rows older than {days_to_keep} days.")
    except Exception as e:
        print(f"Error during pruning: {e}")
        log_ingestion('PRUNE', f"Pruning failed: {e}", 'FAIL', 0)
    finally:
        conn.close()

def run_simulator_loop(interval_sec=5):
    """Background simulator loop updating telemetry data every interval_sec seconds."""
    print(f"Starting telemetry simulator loop. Updating every {interval_sec} seconds. Press Ctrl+C to exit.")
    
    # Counter to occasionally inject anomalies and prune old data
    cycle_count = 0
    
    while True:
        try:
            dt = datetime.now()
            conn = get_db_connection()
            cursor = conn.cursor()
            
            # 1. Generate & Insert Refinery Telemetry
            ref_records = []
            cycle_count += 1
            inject_anomaly = (cycle_count % 35 == 0) # Trigger anomaly occasionally
            
            for ref_name in BASE_REFINERIES.keys():
                record, anomaly_msg = generate_refinery_telemetry(ref_name, dt, inject_anomaly=inject_anomaly)
                ref_records.append((record, anomaly_msg))
                
            inserted, anomalies = validate_and_insert_refinery_telemetry(cursor, ref_records)
            
            # 2. Generate & Insert Renewables Telemetry
            ren_records = []
            for asset_name in BASE_RENEWABLES.keys():
                r = generate_renewable_telemetry(asset_name, dt)
                ren_records.append((
                    r['timestamp'], r['asset_name'], r['asset_type'], r['capacity'], r['generation'], r['emissions_saved']
                ))
                
            if ren_records:
                cursor.executemany("""
                INSERT INTO renewables_telemetry (timestamp, asset_name, asset_type, capacity, generation, emissions_saved)
                VALUES (?, ?, ?, ?, ?, ?)
                """, ren_records)
                
            conn.commit()
            conn.close()
            
            # Ingestion logging
            total_records = inserted + len(ren_records)
            if anomalies:
                log_msg = f"Telemetry ingested with {len(anomalies)} validation warnings: {'; '.join(anomalies[:2])}"
                log_ingestion('INGEST', log_msg, 'WARNING', total_records)
                print(f"[{dt.strftime('%H:%M:%S')}] Telemetry Ingestion completed (Warnings raised).")
            else:
                log_ingestion('INGEST', f"Ingested telemetry for {inserted} refineries and {len(ren_records)} renewable assets.", 'SUCCESS', total_records)
                print(f"[{dt.strftime('%H:%M:%S')}] Ingested {total_records} records successfully.")
            
            # 3. Periodically Prune Old Data
            if cycle_count % 120 == 0:
                prune_old_data(days_to_keep=10)
                
            time.sleep(interval_sec)
            
        except KeyboardInterrupt:
            print("\nStopping simulator loop. Exiting...")
            break
        except Exception as e:
            print(f"Error in simulator loop: {e}")
            log_ingestion('INGEST', f"Simulator loop error: {e}", 'FAIL', 0)
            time.sleep(interval_sec)

class TelemetrySimulator(threading.Thread):
    def __init__(self, interval_sec=3):
        super().__init__()
        self.interval_sec = interval_sec
        self.daemon = True
        self.name = 'TelemetrySimulator'
        self.running = True

    def run(self):
        run_simulator_loop(interval_sec=self.interval_sec)

# Immediately initialize schema and seed database when script is loaded or executed
init_db()
seed_database(days=10)

if __name__ == '__main__':
    run_simulator_loop(interval_sec=5)
