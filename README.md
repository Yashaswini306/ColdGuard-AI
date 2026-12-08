# ❄️ ColdGuard AI
### Real-Time Predictive Cold-Chain Control Room & Autonomous Highway Rescue System

[![Live Demo](https://img.shields.io/badge/Live_Demo-Vercel-000000?style=for-the-badge&logo=vercel)](https://cold-guard-ai-one.vercel.app)
[![Backend](https://img.shields.io/badge/Backend-FastAPI-009688?style=for-the-badge&logo=fastapi&logoColor=white)](https://fastapi.tiangolo.com/)
[![Frontend](https://img.shields.io/badge/Frontend-React_%2B_TypeScript-61DAFB?style=for-the-badge&logo=react&logoColor=black)](https://react.dev/)
[![ML Stack](https://img.shields.io/badge/AI_Engine-XGBoost_%7C_SHAP_%7C_Isolation_Forest-FF6F00?style=for-the-badge)](https://xgboost.readthedocs.io/)
[![Zero Paid APIs](https://img.shields.io/badge/External_APIs-100%25_Open_Source-2E7D32?style=for-the-badge)]()

> **Shifting cold-chain logistics from discovering spoiled cargo at delivery to rescuing it on the highway in real time.**

**ColdGuard AI** is an AI-powered logistics control-room web application engineered for high-density perishable and pharmaceutical corridors—starting with the **143.45 km Bengaluru–Mysuru Highway (NH-275)**. Unlike conventional trackers that trigger reactive alerts *after* temperatures breach safe thresholds, ColdGuard AI forecasts thermal drift **30 minutes ahead**, filters out faulty IoT sensors, calculates biological shelf-life potency using the **Arrhenius kinetic model**, and executes **one-click highway rescues** using 100% open-source routing.

---

## 🚨 The Problem & Research Gaps Solved

Conventional cold-chain telemetry systems suffer from five critical bottlenecks:
1. **Reactive Thresholds (`temp > 8°C`):** Alarms ring *after* vaccines or fresh produce have already suffered irreversible thermal damage.
2. **Sensor Noise & False Alarms ("Crying Wolf"):** Cheap IoT probes frequently spike or drop out, causing costly unnecessary truck diversions.
3. **Temperature-Only Blindness:** Cabin air temperature alone ignores biological decay rates—20 minutes at `9°C` ruins insulin (`2°C–8°C`), whereas Alphonso mangoes tolerate brief fluctuations.
4. **Black-Box AI:** Raw risk percentages without root-cause explanations leave dispatchers hesitant to reroute high-value shipments.
5. **Disconnected Rescue Workflows:** Operators must manually check maps, cold-storage distances, and compliance logs across separate tools during emergencies.

---

## 🧠 Four-Pillar Solution Architecture

```mermaid
flowchart LR
    A[("📡 Live IoT / CSV Telemetry\nTemp • Humidity • Compressor • GPS")] --> B

    subgraph P3["03 • Sensor Trust Layer"]
        B["Isolation Forest\n(0–100 Trust Score)"]
    end

    B -->|Faulty / Glitching| B1["⚠️ Flag Hardware Fault\n(Prevent False Alarm)"]
    B -->|Trusted Signal| C

    subgraph P1["01 • Early Horizon Forecaster"]
        C["XGBoost + ExtraTrees\n(30-Min Breach Prediction\n99.8% AUC | 0.40°C MAE)"]
    end

    subgraph P2["02 • Kinetic Hybrid Engine"]
        D["Arrhenius Shelf-Life Model\n(Cargo Potency % & Safe Minutes Left)"]
    end

    C --> D
    D --> E["SHAP TreeExplainer\n(Root-Cause Attribution Bars)"]

    subgraph P4["04 • One-Click Autonomous Rescue"]
        E --> F{"Hub ETA < Safe\nCooling Budget?"}
        F -->|YES: Mode A| G["🏭 Cold-Hub Diversion\n(Reroute to Nearest NH-275 Hub)"]
        F -->|NO: Mode B| H["🚛 Stranded Backup Plan\n• Door Lock + PCM Reserve (+3m)\n• 4.5T Relay Truck Cross-Dock\n• Auto-Quarantine Compromised Batch"]
    end

    G & H --> I["🔐 SHA-256 Compliance & ESG Ledger\n(QR Certificate • ₹ Saved • CO₂e • SLA Liability)"]

    style P1 fill:#1e1b4b,stroke:#6366f1,color:#fff
    style P2 fill:#1e1b4b,stroke:#06b6d4,color:#fff
    style P3 fill:#1e1b4b,stroke:#f59e0b,color:#fff
    style P4 fill:#1e1b4b,stroke:#10b981,color:#fff
flowchart TB
    subgraph T3["🌐 TIER 3: Presentation & Control Room (React & Leaflet Portal — Vercel)"]
        direction LR
        UI1["🗺️ NH-275 Corridor Map\n(Leaflet.js + OpenStreetMap)"]
        UI2["🧪 Thermal Digital Twin\n('What-If' Delay & Heat Sliders)"]
        UI3["🚨 One-Click Rescue Center\n(Mode A/B + SHAP Waterfall)"]
        UI4["📊 Dataset Analyzer & ESG Ledger\n(CSV Upload + QR/SHA-256)"]
        UI5["🔐 JWT Role-Based Auth\n(Manager & Admin RBAC)"]
    end

    subgraph T2["⚙️ TIER 2: Intelligence & API Engine (FastAPI & ML — Render)"]
        direction LR
        API1["⚡ FastAPI REST + WebSockets\n(Sub-100ms Live Telemetry Stream)"]
        API2["🌲 XGBoost + ExtraTrees\n(30-Min Thermal Forecasting)"]
        API3["🛡️ Isolation Forest + SHAP\n(Anomaly Detection & Explainability)"]
        API4["🧬 Arrhenius & OSRM Router\n(Shelf-Life Kinetics + Free Road ETAs)"]
    end

    subgraph T1["🗄️ TIER 1: Data & Feature Core (SQLite & Pandas Pipeline)"]
        direction LR
        DB1["💾 SQLite + SQLAlchemy ORM\n(Fleet State, Incidents & SHA-256 Logs)"]
        DB2["📈 Rolling 15m Trend Vectors\n(ΔT/Δt Slope, Rolling Std, Humidity Rate)"]
        DB3["🧹 CSV / Excel Normalizer\n(Auto-Schema Mapping for Kaggle Datasets)"]
    end

    T1 <==>|SQLAlchemy & Pandas Vectors| T2
    T2 <==>|WebSocket Stream & REST JSON| T3

    style T3 fill:#0f172a,stroke:#38bdf8,color:#f8fafc
    style T2 fill:#1e1b4b,stroke:#818cf8,color:#f8fafc
    style T1 fill:#064e3b,stroke:#34d399,color:#f8fafc

