# Industrial Monitor Dashboard - Quick Guide

> **Last Updated:** March 2026
> **Type:** React + Vite Web Application
> **Purpose:** Real-time monitoring dashboard for paper manufacturing

---

## Quick Start

### Run the Dashboard Locally:
```bash
cd /home/madhusoodhantg/Documents/Czero/industrial-monitor
npm install        # Install dependencies (creates node_modules/)
npm run dev        # Start development server
```
Then open: http://localhost:5173

### Build for Production:
```bash
npm run build      # Creates dist/ folder
```

---

## Project Structure

```
industrial-monitor/
│
├── src/                        # React source code
│   ├── components/             # UI components
│   │   ├── Dashboard.jsx       # Main dashboard view
│   │   ├── Analytics.jsx       # Detailed analytics
│   │   ├── Login.jsx           # Authentication
│   │   ├── SignUp.jsx          # Registration
│   │   ├── Sidebar.jsx         # Navigation
│   │   ├── GlobalHeader.jsx    # Top header
│   │   ├── SCTCard.jsx         # SCT variable display
│   │   └── [other components]
│   │
│   ├── context/                # React Context (state management)
│   │   ├── SCTContext.jsx      # Live data state
│   │   ├── ThemeContext.jsx    # Dark/light theme
│   │   └── [other contexts]
│   │
│   ├── services/               # API & business logic
│   │   ├── authService.js      # Cognito authentication
│   │   ├── variableService.js  # Variable data fetching
│   │   └── sctService.js       # SCT data service
│   │
│   ├── hooks/                  # Custom React hooks
│   ├── data/                   # Static data & definitions
│   ├── utils/                  # Helper functions
│   ├── config/                 # AWS configuration
│   │
│   ├── App.jsx                 # Main app component
│   ├── main.jsx                # Entry point
│   └── *.css                   # Styling
│
├── public/                     # Static assets
│
├── machine_speed_project/      # ML project (separate - see its guide)
│
└── [Config files in root]      # DO NOT MOVE THESE
    ├── package.json            # Dependencies
    ├── vite.config.js          # Build config
    ├── index.html              # Entry HTML
    ├── tailwind.config.js      # CSS framework
    └── amplify.yml             # AWS deployment
```

---

## What to Touch vs Not Touch

### Safe to Edit:
| Location | Purpose |
|----------|---------|
| `src/components/` | UI changes, new features |
| `src/context/` | State management |
| `src/services/` | API integrations |
| `src/data/` | Variable definitions |
| `src/*.css` | Styling |

### Do NOT Move or Delete:
| File | Reason |
|------|--------|
| `package.json` | npm needs it in root |
| `vite.config.js` | Vite needs it in root |
| `index.html` | App entry point |
| `tailwind.config.js` | CSS config |
| `src/` folder | All source code |
| `public/` folder | Static assets |

---

## Key Components

| Component | File | Purpose |
|-----------|------|---------|
| Dashboard | `src/components/Dashboard.jsx` | Main monitoring view |
| Analytics | `src/components/Analytics.jsx` | Detailed variable analysis |
| Login | `src/components/Login.jsx` | User authentication |
| SCTCard | `src/components/SCTCard.jsx` | Live SCT display |
| Sidebar | `src/components/Sidebar.jsx` | Navigation menu |

---

## Configuration Files

| File | Purpose | Edit When |
|------|---------|-----------|
| `package.json` | Dependencies | Adding new npm packages |
| `vite.config.js` | Build settings | Changing build behavior |
| `tailwind.config.js` | CSS theming | Changing colors/styles |
| `src/config/aws-exports.js` | AWS Cognito | Changing auth settings |
| `.env.example` | Environment template | Setting up new environment |
| `amplify.yml` | AWS Amplify | Changing deployment |

---

## Common Tasks

### Add a new dependency:
```bash
npm install package-name
```

### Update dependencies:
```bash
npm update
```

### Check for issues:
```bash
npm run lint
```

### Deploy to AWS Amplify:
Push to the connected Git repository - Amplify auto-deploys.

---

## After Long Break - Checklist

1. **Install dependencies** (if node_modules missing):
   ```bash
   npm install
   ```

2. **Check for updates**:
   ```bash
   npm outdated
   ```

3. **Run development server**:
   ```bash
   npm run dev
   ```

4. **If errors occur**, try:
   ```bash
   rm -rf node_modules
   npm install
   ```

---

## Related Projects

| Project | Location | Purpose |
|---------|----------|---------|
| Machine Speed ML | `machine_speed_project/` | ML predictions |
| SCT Prediction | `../sct_prediction_project/` | SCT predictions |

---

## Technology Stack

- **Framework:** React 18+
- **Build Tool:** Vite
- **CSS:** Tailwind CSS
- **Authentication:** AWS Cognito
- **Deployment:** AWS Amplify
- **Charts:** Recharts
