# Paperlytics

**Real-time Industrial Monitoring System for Paper Manufacturing**

A comprehensive solution combining a **React-based dashboard** with **Machine Learning prediction models** to monitor, analyze, and predict key manufacturing metrics in paper production facilities.

![React](https://img.shields.io/badge/React-18.x-61DAFB?logo=react)
![Vite](https://img.shields.io/badge/Vite-5.x-646CFF?logo=vite)
![TailwindCSS](https://img.shields.io/badge/Tailwind-3.x-06B6D4?logo=tailwindcss)
![AWS](https://img.shields.io/badge/AWS-Amplify-FF9900?logo=amazonaws)
![Python](https://img.shields.io/badge/Python-3.8+-3776AB?logo=python)

---

## Table of Contents

- [Overview](#overview)
- [Features](#features)
- [Quick Start](#quick-start)
- [Project Structure](#project-structure)
- [Dashboard Application](#dashboard-application)
- [Machine Learning Models](#machine-learning-models)
- [Technology Stack](#technology-stack)
- [Configuration](#configuration)
- [Deployment](#deployment)
- [Documentation](#documentation)
- [Development Guide](#development-guide)

---

## Overview

Paperlytics is an industrial monitoring platform designed for paper manufacturing facilities. It provides:

1. **Real-time Dashboard** - Monitor 66+ process variables with live updates
2. **SCT Prediction** - Predict paper strength (Short Span Compression Test) with R²=0.7027
3. **Machine Speed Prediction** - Forecast machine speed using 46 optimized features
4. **User Authentication** - Secure access via AWS Cognito
5. **Responsive Design** - Works on desktop, tablet, and mobile devices

---

## Features

### Dashboard
- Live monitoring of process variables
- Interactive charts and visualizations
- Customizable watchlist for favorite variables
- Dark/Light theme support
- Action items and alerts panel
- Auto-refresh with configurable intervals

### Machine Learning
- **SCT Prediction Model**: Gradient Boosting with 360+ engineered features
- **Machine Speed Model**: Optimized model with 46 selected variables
- Pre-trained models ready for inference
- SHAP-based feature importance analysis

### Security
- AWS Cognito user authentication
- Email verification for new users
- Session management

---

## Quick Start

### Prerequisites

- **Node.js 18+** and npm
- **Python 3.8+** (for ML work)
- **Git**

### Installation

```bash
# 1. Clone the repository
git clone https://github.com/czdeveloper25/Paperlytics.git
cd Paperlytics

# 2. Install dependencies
npm install

# 3. Start development server
npm run dev
```

Open **http://localhost:5173** in your browser.

### Default Login

Contact the administrator for login credentials, or create a new account via the Sign Up page.

---

## Project Structure

```
Paperlytics/
│
├── src/                              # React Dashboard Application
│   ├── components/                   # UI Components (14 files)
│   │   ├── Dashboard.jsx             # Main monitoring dashboard
│   │   ├── Analytics.jsx             # Detailed variable analysis
│   │   ├── Login.jsx                 # User login page
│   │   ├── SignUp.jsx                # User registration
│   │   ├── Sidebar.jsx               # Navigation sidebar
│   │   ├── GlobalHeader.jsx          # Top header bar
│   │   ├── SCTCard.jsx               # SCT variable display
│   │   ├── StaticVariableCard.jsx    # Process variable cards
│   │   ├── MiniChart.jsx             # Inline charts (Recharts)
│   │   ├── SimpleMiniChart.jsx       # Lightweight charts
│   │   ├── SearchWithAutocomplete.jsx# Variable search
│   │   ├── ActionItemsTabContent.jsx # Alerts display
│   │   ├── Toast.jsx                 # Notifications
│   │   └── Icons.jsx                 # SVG icons
│   │
│   ├── context/                      # React Context Providers
│   │   ├── SCTContext.jsx            # Live SCT data state
│   │   ├── ThemeContext.jsx          # Dark/light theme
│   │   ├── SidebarContext.jsx        # Sidebar state
│   │   ├── WishlistContext.jsx       # Favorite variables
│   │   └── VariableRefreshContext.jsx# Auto-refresh config
│   │
│   ├── services/                     # Business Logic
│   │   ├── authService.js            # AWS Cognito auth
│   │   ├── variableService.js        # Variable data fetching
│   │   └── sctService.js             # SCT data operations
│   │
│   ├── hooks/                        # Custom React Hooks
│   │   ├── useSCTData.js             # Live data subscription
│   │   ├── useVariableRefresh.js     # Refresh logic
│   │   └── useVariableAutoRefresh.js # Interval refresh
│   │
│   ├── data/                         # Static Data
│   │   ├── processVariables.js       # 66 variable definitions
│   │   ├── variableDefinitions.js    # Detailed specs
│   │   └── sctData.js                # SCT historical data
│   │
│   ├── config/                       # Configuration
│   │   └── aws-exports.js            # AWS Cognito config
│   │
│   ├── utils/                        # Utilities
│   │   ├── statusCalculator.js       # Status calculations
│   │   └── actionInstructions.js     # Alert instructions
│   │
│   ├── scripts/                      # Python Scripts
│   │   ├── dummysct.py               # SCT data simulation
│   │   └── machine_speed_prediction.py # ML prediction script
│   │
│   ├── App.jsx                       # Main app component
│   ├── main.jsx                      # Entry point
│   ├── App.css                       # App styles
│   └── index.css                     # Global styles
│
├── machine_speed_project/            # Machine Speed ML Project
│   ├── models/                       # Trained models (.joblib)
│   ├── docs/                         # Documentation
│   ├── results/                      # Analysis CSVs
│   ├── visualizations/               # Performance plots
│   ├── plots/                        # Standard ML plots
│   ├── model_comparison_plots/       # Model comparisons
│   └── PROJECT_GUIDE.md              # Complete guide
│
├── sct_prediction_project/           # SCT Prediction ML Project
│   ├── models/                       # Trained models (.joblib)
│   ├── notebooks/                    # Jupyter notebooks
│   ├── scripts/                      # Training scripts
│   ├── results/                      # Analysis results
│   ├── visualizations/               # Performance plots
│   ├── docs/                         # Documentation
│   ├── config/                       # Production config
│   └── PROJECT_GUIDE.md              # Complete guide
│
├── public/                           # Static assets
├── .github/workflows/                # CI/CD pipelines
│
├── package.json                      # npm dependencies
├── vite.config.js                    # Vite configuration
├── tailwind.config.js                # Tailwind CSS config
├── amplify.yml                       # AWS Amplify config
├── DASHBOARD_GUIDE.md                # Dashboard documentation
└── README.md                         # This file
```

---

## Dashboard Application

### Components Overview

| Component | Purpose | Key Features |
|-----------|---------|--------------|
| **Dashboard** | Main view | Live metrics, variable grid, status indicators |
| **Analytics** | Deep analysis | Historical charts, trend analysis, correlations |
| **Login/SignUp** | Authentication | AWS Cognito integration, email verification |
| **Sidebar** | Navigation | Collapsible, responsive, theme toggle |
| **SCTCard** | SCT display | Real-time value, status color, mini chart |
| **StaticVariableCard** | Variables | Process values, thresholds, trends |

### State Management

The app uses React Context for global state:

```jsx
// Available contexts
import { useSCT } from './context/SCTContext';           // Live SCT data
import { useTheme } from './context/ThemeContext';       // Theme toggle
import { useSidebar } from './context/SidebarContext';   // Sidebar state
import { useWishlist } from './context/WishlistContext'; // Favorites
```

### Authentication Flow

```
User → Login Page → AWS Cognito → JWT Token → Authenticated Session
                 ↓
          Sign Up → Email Verification → Account Created
```

---

## Machine Learning Models

### 1. SCT Prediction Model

Predicts **Short Span Compression Test** values - a measure of paper edgewise strength.

| Metric | Value |
|--------|-------|
| **Model Type** | Gradient Boosting |
| **Test R²** | 0.7027 |
| **MAE** | 0.88 lbs |
| **Features** | 360+ engineered |
| **Data Range** | May 2019 - Oct 2022 |

**Top Predictive Features:**
1. `lag90_Rush_Drag_Current` - 90-min lagged rush drag
2. `prev_sct_90min` - Previous SCT value
3. `roll60_mean_Now_BW` - 60-min rolling basis weight
4. `lag90_Now_BW` - 90-min lagged basis weight
5. `lag90_Machine_Speed` - 90-min lagged speed

**Usage:**
```python
import joblib

# Load model
model = joblib.load('sct_prediction_project/models/sct_model_ultimate.joblib')
scaler = joblib.load('sct_prediction_project/models/sct_scaler_ultimate.joblib')

# Make prediction
X_scaled = scaler.transform(X)
prediction = model.predict(X_scaled)
```

### 2. Machine Speed Prediction Model

Predicts **Machine Speed (DRV39)** - paper machine operating speed in FPM.

| Metric | Value |
|--------|-------|
| **Model Type** | Gradient Boosting |
| **Features** | 46 selected variables |
| **Data Range** | Oct 2018 - Oct 2022 |
| **Resolution** | 30 minutes |

**Usage:**
```python
import joblib

# Load model
model = joblib.load('machine_speed_project/models/analysis_55_model_A_improved.joblib')
metadata = joblib.load('machine_speed_project/models/analysis_55_model_A_improved_metadata.joblib')

# Make prediction
prediction = model.predict(X)
```

---

## Technology Stack

### Frontend
| Technology | Version | Purpose |
|------------|---------|---------|
| React | 18.x | UI Framework |
| Vite | 5.x | Build Tool |
| Tailwind CSS | 3.x | Styling |
| Recharts | 2.x | Charts |
| AWS Amplify | 6.x | Auth SDK |

### Backend / Infrastructure
| Technology | Purpose |
|------------|---------|
| AWS Cognito | User authentication |
| AWS Amplify | Hosting & CI/CD |
| GitHub Actions | Deployment automation |

### Machine Learning
| Technology | Purpose |
|------------|---------|
| Python 3.8+ | ML development |
| scikit-learn | Model training |
| XGBoost | Gradient boosting |
| SHAP | Feature importance |
| pandas/numpy | Data processing |
| joblib | Model serialization |

---

## Configuration

### AWS Cognito Setup

The app uses AWS Cognito for authentication. Configuration is in `src/config/aws-exports.js`:

```javascript
Auth: {
  Cognito: {
    userPoolId: 'us-east-2_XXXXXXXX',
    userPoolClientId: 'XXXXXXXXXXXXXXXXXXXXXXXXXX',
  }
}
```

### Environment Variables (Optional)

Create a `.env` file for custom configuration:

```env
VITE_AWS_REGION=us-east-2
VITE_COGNITO_USER_POOL_ID=us-east-2_XXXXXXXX
VITE_COGNITO_CLIENT_ID=XXXXXXXXXXXXXXXXXXXXXXXXXX
```

---

## Deployment

### AWS Amplify (Recommended)

The project is configured for AWS Amplify deployment:

1. Connect your GitHub repository to Amplify Console
2. Amplify will auto-detect the `amplify.yml` configuration
3. Each push to `main` triggers automatic deployment

### Manual Build

```bash
# Build for production
npm run build

# Output in dist/ folder
```

### Build Configuration

See `amplify.yml`:
```yaml
version: 1
frontend:
  phases:
    preBuild:
      commands:
        - npm ci
    build:
      commands:
        - npm run build
  artifacts:
    baseDirectory: dist
    files:
      - '**/*'
```

---

## Documentation

| Document | Description |
|----------|-------------|
| [DASHBOARD_GUIDE.md](./DASHBOARD_GUIDE.md) | React dashboard documentation |
| [SCT PROJECT_GUIDE.md](./sct_prediction_project/PROJECT_GUIDE.md) | SCT prediction ML guide |
| [Machine Speed PROJECT_GUIDE.md](./machine_speed_project/PROJECT_GUIDE.md) | Speed prediction ML guide |
| [ANALYSIS_REPORT.md](./machine_speed_project/docs/ANALYSIS_REPORT.md) | Detailed ML analysis |
| [AWS_DEPLOYMENT_PLAN.md](./machine_speed_project/docs/AWS_DEPLOYMENT_PLAN.md) | AWS deployment guide |

---

## Development Guide

### Running Locally

```bash
# Install dependencies
npm install

# Start dev server with hot reload
npm run dev

# Run linting
npm run lint

# Build for production
npm run build

# Preview production build
npm run preview
```

### Project Scripts

| Script | Command | Description |
|--------|---------|-------------|
| Dev Server | `npm run dev` | Start development server |
| Build | `npm run build` | Production build |
| Preview | `npm run preview` | Preview production build |
| Lint | `npm run lint` | Run ESLint |

### Adding New Components

1. Create component in `src/components/`
2. Follow existing naming conventions (PascalCase)
3. Use Tailwind CSS for styling
4. Add to appropriate route in `App.jsx`

### Working with ML Models

```bash
# Run SCT data simulation
python src/scripts/dummysct.py

# Run machine speed predictions
python src/scripts/machine_speed_prediction.py
```

---

## Data Files

Large data files are excluded from the repository (see `.gitignore`). Required data files:

| File | Size | Project |
|------|------|---------|
| `merged_variables.csv` | 881 MB | SCT Prediction |
| `selected_variables_merged.csv` | 438 MB | SCT Prediction |
| `analysis_55_imputed_data_clean.csv` | 955 MB | Machine Speed |
| `30min_full_predictions.csv` | 235 MB | Machine Speed |

Contact the project maintainer for access to data files.

---

## License

Private repository. All rights reserved.

---

## Support

For issues or questions, contact the project maintainer.
