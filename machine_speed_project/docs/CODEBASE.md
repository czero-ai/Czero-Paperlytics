# Paperlytics Codebase Structure

## Project Overview
Paperlytics is an industrial monitoring system for paper manufacturing processes. Built with React + Vite, deployed on AWS Amplify with Cognito authentication.

---

## Directory Structure

```
industrial-monitor/
├── src/
│   ├── components/      # React UI components
│   ├── config/          # Configuration files
│   ├── context/         # React Context providers
│   ├── data/            # Static data and definitions
│   ├── hooks/           # Custom React hooks
│   ├── services/        # API and business logic
│   ├── utils/           # Utility functions
│   ├── App.jsx          # Main app with routing
│   ├── main.jsx         # Entry point
│   ├── index.css        # Global styles (Tailwind)
│   └── App.css          # App-specific styles
├── public/              # Static assets
├── amplify.yml          # AWS Amplify build config
├── vite.config.js       # Vite configuration
├── tailwind.config.js   # Tailwind CSS config
└── package.json         # Dependencies
```

---

## Components (`src/components/`)

| File | Purpose |
|------|---------|
| `Login.jsx` | Login page with Cognito authentication |
| `SignUp.jsx` | User registration with email verification |
| `Dashboard.jsx` | Main dashboard showing all process variables |
| `Analytics.jsx` | Detailed analytics page for individual variables |
| `Sidebar.jsx` | Navigation sidebar with links |
| `GlobalHeader.jsx` | Top header bar with user info, theme toggle |
| `SCTCard.jsx` | Main SCT (Sheet Caliper Thickness) display card |
| `MiniChart.jsx` | Small chart component using Recharts |
| `SimpleMiniChart.jsx` | Lightweight chart without Recharts |
| `StaticVariableCard.jsx` | Card displaying a single process variable |
| `SearchWithAutocomplete.jsx` | Search bar with autocomplete for variables |
| `ActionItemsTabContent.jsx` | Tab content showing action items/alerts |
| `Toast.jsx` | Toast notification component |
| `Icons.jsx` | SVG icon components |

---

## Configuration (`src/config/`)

| File | Purpose |
|------|---------|
| `aws-exports.js` | AWS configuration (Cognito, API Gateway, WebSocket) |
| `auth.js` | Local authentication config (legacy, backup) |

---

## Context Providers (`src/context/`)

| File | Purpose |
|------|---------|
| `ThemeContext.jsx` | Dark/light theme management |
| `SidebarContext.jsx` | Sidebar open/close state |
| `SCTContext.jsx` | SCT data state and updates |
| `WishlistContext.jsx` | User's favorited/watchlist variables |
| `VariableRefreshContext.jsx` | Auto-refresh intervals for variable data |

---

## Data (`src/data/`)

| File | Purpose |
|------|---------|
| `processVariables.js` | List of 66 process variables with metadata |
| `variableDefinitions.js` | Detailed definitions for each variable |
| `sctData.js` | SCT historical data and mock values |

---

## Hooks (`src/hooks/`)

| File | Purpose |
|------|---------|
| `useSCTData.js` | Hook for fetching/subscribing to SCT data |
| `useVariableRefresh.js` | Hook for auto-refreshing variable data |
| `useVariableAutoRefresh.js` | Enhanced auto-refresh with configurable intervals |

---

## Services (`src/services/`)

| File | Purpose |
|------|---------|
| `authService.js` | Cognito authentication (login, signup, logout) |
| `variableService.js` | Fetch variable data (currently mock, Phase 2: API) |
| `sctService.js` | SCT-specific data fetching |

---

## Utilities (`src/utils/`)

| File | Purpose |
|------|---------|
| `statusCalculator.js` | Calculate variable status (normal, warning, critical) |
| `actionInstructions.js` | Action instructions for different alert conditions |

---

## Key Files

### `src/App.jsx`
Main application component with:
- React Router setup
- Protected routes (authentication required)
- Context providers wrapper
- Lazy loading for Analytics page

### `src/main.jsx`
Entry point that renders App into DOM.

### `src/services/authService.js`
Handles all authentication:
- `login(username, password)` - Sign in via Cognito
- `signUp(username, email, password)` - Create new account
- `confirmSignUp(username, code)` - Verify email with code
- `logout()` - Sign out user
- `getAuthToken()` - Get JWT token for API calls
- `isAuthenticated()` - Check auth status

### `src/config/aws-exports.js`
AWS configuration:
```js
{
  region: 'us-east-2',
  Auth: {
    Cognito: {
      userPoolId: 'us-east-2_tEs8nS25e',
      userPoolClientId: '6ed6r31sgn80u7bscu3u5q6ndu'
    }
  },
  API: { /* Phase 2 - API Gateway */ },
  WebSocket: { /* Phase 3 - Real-time */ }
}
```

---

## Routing

| Path | Component | Auth Required |
|------|-----------|---------------|
| `/login` | Login | No |
| `/signup` | SignUp | No |
| `/dashboard` | Dashboard | Yes |
| `/analytics/:variableId` | Analytics | Yes |
| `/` | Redirects to `/login` | - |

---

## Styling

- **Tailwind CSS** for utility classes
- Custom colors defined in `tailwind.config.js`:
  - `success-green`: #00FF00
  - `warning-yellow`: #FFFF00
  - `warning-red`: #FF0000
  - `medium-purple`, `light-purple`: Theme accent colors
- Dark mode support via `ThemeContext`

---

## Build & Deploy

### Local Development
```bash
npm install
npm run dev
```

### Production Build
```bash
npm run build  # Output in dist/
```

### Deployment
- Automatic via AWS Amplify on push to `main` branch
- Build config in `amplify.yml`

---

## Environment Variables

Set in Amplify Console or `.env` file:

| Variable | Description |
|----------|-------------|
| `VITE_AWS_REGION` | AWS region (us-east-2) |
| `VITE_COGNITO_USER_POOL_ID` | Cognito User Pool ID |
| `VITE_COGNITO_CLIENT_ID` | Cognito App Client ID |
| `VITE_API_ENDPOINT` | API Gateway endpoint (Phase 2) |
| `VITE_WS_ENDPOINT` | WebSocket endpoint (Phase 3) |

---

## Data Flow

```
User Action
    ↓
Component (e.g., Dashboard.jsx)
    ↓
Service (e.g., variableService.js)
    ↓
API / Mock Data
    ↓
Context (e.g., SCTContext)
    ↓
Component Re-render
```

---

## Future Phases

| Phase | Feature | Files to Modify |
|-------|---------|-----------------|
| Phase 2 | API Gateway + Lambda | `variableService.js`, `aws-exports.js` |
| Phase 3 | WebSocket real-time | New `websocketService.js`, contexts |
| Phase 4 | IoT Core sensors | Backend only |
| Phase 5 | SageMaker ML | New analytics components |

---

## Quick Reference

**Add a new page:**
1. Create component in `src/components/`
2. Add route in `src/App.jsx`
3. Add link in `Sidebar.jsx`

**Add a new variable:**
1. Add to `src/data/processVariables.js`
2. Add definition in `src/data/variableDefinitions.js`

**Modify authentication:**
1. Edit `src/services/authService.js`
2. Update Cognito settings in AWS Console

**Change theme colors:**
1. Edit `tailwind.config.js`
