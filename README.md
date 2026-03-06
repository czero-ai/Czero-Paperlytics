# Paperlytics - Industrial Paper Manufacturing Monitor

Real-time monitoring and prediction system for paper manufacturing processes. Combines a **React dashboard** with **Machine Learning models** to predict and visualize key manufacturing metrics.

---

## Quick Start

```bash
# Clone the repository
git clone https://github.com/czdeveloper25/Paperlytics.git
cd Paperlytics

# Install dependencies
npm install

# Start development server
npm run dev
```

Open http://localhost:5173 in your browser.

---

## Project Structure

```
Paperlytics/
│
├── src/                          # React Dashboard Application
│   ├── components/               # UI Components
│   ├── context/                  # React Context (state management)
│   ├── services/                 # API & business logic
│   ├── hooks/                    # Custom React hooks
│   ├── data/                     # Static data & variable definitions
│   ├── config/                   # AWS Cognito configuration
│   ├── utils/                    # Helper functions
│   └── scripts/                  # Python scripts for data simulation
│
├── machine_speed_project/        # Machine Speed Prediction ML
│   ├── models/                   # Trained ML models (.joblib)
│   ├── docs/                     # Documentation
│   ├── results/                  # Analysis results & metrics
│   ├── visualizations/           # Model performance charts
│   └── PROJECT_GUIDE.md          # Detailed ML project guide
│
├── sct_prediction_project/       # SCT (Paper Strength) Prediction ML
│   ├── models/                   # Trained ML models (.joblib)
│   ├── notebooks/                # Jupyter analysis notebooks
│   ├── scripts/                  # Training scripts (Python)
│   ├── results/                  # Analysis results & metrics
│   ├── visualizations/           # Model performance charts
│   ├── docs/                     # Documentation
│   └── PROJECT_GUIDE.md          # Detailed ML project guide
│
├── public/                       # Static assets
├── DASHBOARD_GUIDE.md            # React dashboard documentation
└── [config files]                # Vite, Tailwind, ESLint configs
```

---

## What's Inside

### 1. React Dashboard (`src/`)

A real-time monitoring dashboard built with React + Vite + Tailwind CSS.

#### Components (`src/components/`)
| Component | Description |
|-----------|-------------|
| `Dashboard.jsx` | Main monitoring view with live metrics |
| `Analytics.jsx` | Detailed variable analysis & charts |
| `Login.jsx` | User authentication (AWS Cognito) |
| `SignUp.jsx` | User registration |
| `Sidebar.jsx` | Navigation sidebar |
| `GlobalHeader.jsx` | Top header with user info |
| `SCTCard.jsx` | Live SCT variable display card |
| `StaticVariableCard.jsx` | Process variable cards |
| `MiniChart.jsx` | Small inline charts (Recharts) |
| `SimpleMiniChart.jsx` | Lightweight chart variant |
| `Toast.jsx` | Notification toasts |
| `ActionItemsTabContent.jsx` | Alert/action items display |

#### State Management (`src/context/`)
| Context | Purpose |
|---------|---------|
| `SCTContext.jsx` | Live SCT data state |
| `ThemeContext.jsx` | Dark/light theme toggle |
| `SidebarContext.jsx` | Sidebar open/close state |
| `WishlistContext.jsx` | Favorite variables list |
| `VariableRefreshContext.jsx` | Auto-refresh configuration |

#### Services (`src/services/`)
| Service | Purpose |
|---------|---------|
| `authService.js` | AWS Cognito authentication |
| `variableService.js` | Fetch variable data |
| `sctService.js` | SCT-specific data operations |

#### Hooks (`src/hooks/`)
| Hook | Purpose |
|------|---------|
| `useSCTData.js` | Subscribe to live SCT data |
| `useVariableRefresh.js` | Auto-refresh logic |
| `useVariableAutoRefresh.js` | Enhanced refresh with intervals |

#### Data (`src/data/`)
| File | Purpose |
|------|---------|
| `processVariables.js` | 66 process variable definitions |
| `variableDefinitions.js` | Detailed variable specifications |
| `sctData.js` | SCT historical data |

#### Configuration (`src/config/`)
| File | Purpose |
|------|---------|
| `aws-exports.js` | AWS Cognito & API configuration |

---

### 2. Machine Speed Prediction (`machine_speed_project/`)

ML project to predict paper machine speed (DRV39) using process variables.

#### Key Files
| File/Folder | Description |
|-------------|-------------|
| `models/analysis_55_model_A_improved.joblib` | **Best model** - Gradient Boosting |
| `models/analysis_55_model_A_gb.joblib` | Original Model A |
| `models/analysis_55_model_B_gb.joblib` | Alternative Model B |
| `models/analysis_55_model_C_gb.joblib` | Alternative Model C |
| `results/analysis_55_model_a_46_variables.csv` | 46 selected features |
| `results/30min_feature_importance.csv` | Feature importance scores |
| `visualizations/` | Model performance plots |
| `docs/ANALYSIS_REPORT.md` | Detailed analysis findings |
| `PROJECT_GUIDE.md` | Complete project documentation |

#### Model Performance
- **Data Range:** Oct 2018 - Oct 2022 (4 years)
- **Variables:** 46 selected from 59 candidates
- **Prediction Resolution:** 30 minutes

---

### 3. SCT Prediction (`sct_prediction_project/`)

ML project to predict SCT (Short Span Compression Test) - paper edgewise strength.

#### Key Files
| File/Folder | Description |
|-------------|-------------|
| `models/sct_model_ultimate.joblib` | **Best model** (R²=0.7027) |
| `models/sct_final_model.joblib` | Simplified production model |
| `notebooks/analysis.ipynb` | Main analysis notebook |
| `scripts/part9_aggressive_fixes.py` | Best training script |
| `results/sct_shap_importance.csv` | Feature importance (SHAP) |
| `config/sct_production_config.json` | Production deployment config |
| `docs/backstory_sct.md` | Project background |
| `PROJECT_GUIDE.md` | Complete project documentation |

#### Model Performance
| Metric | Value |
|--------|-------|
| Test R² | 0.7027 |
| MAE | 0.88 lbs |
| Baseline R² | 0.398 |
| Target R² | 0.84 |

#### Top Features (SHAP Importance)
1. `lag90_Rush_Drag_Current` (0.571)
2. `prev_sct_90min` (0.476)
3. `roll60_mean_Now_BW` (0.363)
4. `lag90_Now_BW` (0.233)
5. `lag90_Machine_Speed` (0.216)

---

## Technology Stack

### Frontend
- **React 18** - UI framework
- **Vite** - Build tool & dev server
- **Tailwind CSS** - Styling
- **Recharts** - Data visualization
- **AWS Cognito** - Authentication

### Machine Learning
- **Python 3.x**
- **scikit-learn** - ML models (Gradient Boosting, Random Forest)
- **XGBoost / LightGBM** - Boosting models
- **pandas / numpy** - Data processing
- **SHAP** - Model interpretability
- **joblib** - Model serialization

### Deployment
- **AWS Amplify** - Hosting & CI/CD
- **GitHub Actions** - Automated deployment

---

## Getting Started for Developers

### Prerequisites
- Node.js 18+
- npm or yarn
- Python 3.8+ (for ML work)

### 1. Run the Dashboard

```bash
npm install
npm run dev
```

### 2. Build for Production

```bash
npm run build
```

### 3. Environment Variables

Copy `.env.example` to `.env` and configure:
```env
VITE_AWS_REGION=your-region
VITE_USER_POOL_ID=your-pool-id
VITE_USER_POOL_CLIENT_ID=your-client-id
```

### 4. Work with ML Models

```python
import joblib

# Load SCT model
model = joblib.load('sct_prediction_project/models/sct_model_ultimate.joblib')
scaler = joblib.load('sct_prediction_project/models/sct_scaler_ultimate.joblib')

# Load Machine Speed model
speed_model = joblib.load('machine_speed_project/models/analysis_55_model_A_improved.joblib')
```

---

## Key Documentation

| Document | Location | Purpose |
|----------|----------|---------|
| Dashboard Guide | `DASHBOARD_GUIDE.md` | React app documentation |
| SCT Project Guide | `sct_prediction_project/PROJECT_GUIDE.md` | SCT ML documentation |
| Speed Project Guide | `machine_speed_project/PROJECT_GUIDE.md` | Speed ML documentation |
| Analysis Report | `machine_speed_project/docs/ANALYSIS_REPORT.md` | ML analysis findings |
| AWS Deployment | `machine_speed_project/docs/AWS_DEPLOYMENT_PLAN.md` | Deployment guide |

---

## Data Files (Not in Repo)

Large data files are excluded from GitHub (`.gitignore`). They exist locally:

| File | Size | Location |
|------|------|----------|
| `merged_variables.csv` | 881MB | `sct_prediction_project/data/` |
| `selected_variables_merged.csv` | 438MB | `sct_prediction_project/data/` |
| `analysis_55_imputed_data_clean.csv` | 955MB | `machine_speed_project/data/` |
| `30min_full_predictions.csv` | 235MB | `machine_speed_project/data/` |

---

## Scripts

### Data Simulation
```bash
# Run SCT data simulation (for dashboard testing)
python src/scripts/dummysct.py
```

### ML Prediction
```bash
# Run machine speed prediction
python src/scripts/machine_speed_prediction.py
```

---

## Project Timeline

| Date | Milestone |
|------|-----------|
| Oct 2018 | Data collection started |
| Feb 2026 | ML model development |
| Feb 23 | Best models achieved (R²=0.7027) |
| Mar 2 | Dashboard deployment |
| Mar 6 | Repository organization |

---

## Contributing

1. Fork the repository
2. Create a feature branch (`git checkout -b feature/amazing-feature`)
3. Commit changes (`git commit -m 'Add amazing feature'`)
4. Push to branch (`git push origin feature/amazing-feature`)
5. Open a Pull Request

---

## License

Private repository - All rights reserved.

---

## Contact

- **Repository:** https://github.com/czdeveloper25/Paperlytics
- **Project:** Paperlytics Industrial Monitor
