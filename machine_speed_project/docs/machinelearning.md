# Machine Learning & AI Analytics Integration

## Architecture Options

### Option 1: LLM Only (Simpler)
```
PostgreSQL → API → LLM (Claude/GPT) → Insights
```
- Feed raw/aggregated data directly to LLM
- LLM interprets patterns and generates insights
- **Pros:** Simple, no ML expertise needed
- **Cons:** Limited for complex pattern detection, can be expensive with large datasets

### Option 2: ML + LLM (Recommended)
```
PostgreSQL → ML Models → Pre-computed Metrics → LLM → Insights
```
- ML handles number-crunching (anomalies, forecasts, correlations)
- LLM interprets ML outputs and generates human-readable insights
- **Pros:** Best of both worlds, cost-effective
- **Cons:** More setup work

---

## Recommended ML Algorithms for Your Data

| Use Case | Algorithm | What It Does |
|----------|-----------|--------------|
| **Anomaly Detection** | Isolation Forest, Z-Score | Flag unusual values before they breach thresholds |
| **Forecasting** | Prophet, ARIMA, LSTM | Predict future values (e.g., "SCT will breach in 2 hours") |
| **Correlation Analysis** | Pearson/Spearman | Find relationships between variables |
| **Pattern Recognition** | K-Means Clustering | Group similar operating conditions |
| **Root Cause Analysis** | Decision Trees | Identify which variables cause warnings |

---

## Suggested Data Pipeline

```
┌─────────────┐     ┌─────────────┐     ┌─────────────┐
│  PostgreSQL │────▶│  ML Layer   │────▶│   LLM API   │
│  (Raw Data) │     │  (Python)   │     │  (Claude)   │
└─────────────┘     └─────────────┘     └─────────────┘
                           │
                    Pre-computed:
                    • Anomaly scores
                    • Trend direction
                    • Correlations
                    • Forecasts
                    • Statistics
```

---

## What to Store for LLM Context

Instead of sending raw time-series data (expensive), pre-compute and store:

```sql
-- Example analytics table
CREATE TABLE variable_analytics (
  variable_id INT,
  timestamp TIMESTAMPTZ,

  -- Statistics
  avg_1h FLOAT,
  avg_24h FLOAT,
  std_dev FLOAT,

  -- ML outputs
  anomaly_score FLOAT,
  trend_direction VARCHAR(10),  -- 'rising', 'falling', 'stable'
  forecast_1h FLOAT,
  breach_probability FLOAT,

  -- Correlations
  correlated_variables JSONB
);
```

---

## LLM Prompt Strategy

Send structured summaries, not raw data:

```javascript
const prompt = `
You are an industrial process analyst for a paper mill.

Current Status:
- SCT Avg: 10.2 lbs (Normal, within 7.4-13.0)
- Machine Speed: 2455 FPM (Normal)
- 3 variables in warning state

ML Insights:
- SCT trending upward (+0.3/hour), may breach in 4 hours
- Strong correlation detected: SCT ↔ Refiner kW/hr (r=0.85)
- Anomaly detected in Press Section (score: 0.92)

Provide actionable insights for the operator.
`;
```

---

## Implementation Roadmap

1. **Start with PostgreSQL + basic statistics** (avg, min, max, std dev)
2. **Add anomaly detection** (Isolation Forest is easy to implement)
3. **Add trend analysis** (simple linear regression)
4. **Then integrate LLM** with pre-computed metrics

---

## Technology Stack Recommendations

### Database
- **PostgreSQL** with TimescaleDB extension (optimized for time-series)

### ML Layer (Python)
- **scikit-learn** - Anomaly detection, clustering, basic ML
- **Prophet** (Facebook) - Time-series forecasting
- **pandas** - Data manipulation
- **NumPy** - Numerical computations

### API Layer
- **FastAPI** or **Flask** - Python backend to serve ML results
- **Node.js** - If you prefer JavaScript

### LLM Integration
- **Anthropic Claude API** - For natural language insights
- **OpenAI GPT API** - Alternative option

---

## Example Python ML Service

```python
from sklearn.ensemble import IsolationForest
import pandas as pd
import numpy as np

class VariableAnalytics:
    def __init__(self):
        self.anomaly_detector = IsolationForest(contamination=0.1)

    def compute_statistics(self, values):
        return {
            'mean': np.mean(values),
            'std': np.std(values),
            'min': np.min(values),
            'max': np.max(values),
            'trend': self.compute_trend(values)
        }

    def compute_trend(self, values):
        if len(values) < 2:
            return 'stable'
        slope = np.polyfit(range(len(values)), values, 1)[0]
        if slope > 0.1:
            return 'rising'
        elif slope < -0.1:
            return 'falling'
        return 'stable'

    def detect_anomaly(self, values):
        reshaped = np.array(values).reshape(-1, 1)
        self.anomaly_detector.fit(reshaped)
        scores = self.anomaly_detector.decision_function(reshaped)
        return scores[-1]  # Latest anomaly score
```

---

## Cost Considerations

| Component | Cost Factor |
|-----------|-------------|
| PostgreSQL | Low (self-hosted) or ~$15-50/mo (managed) |
| ML Processing | Low (runs on your server) |
| LLM API Calls | Pay per token - optimize by sending summaries |

**Tip:** Cache LLM responses for similar conditions to reduce API costs.
