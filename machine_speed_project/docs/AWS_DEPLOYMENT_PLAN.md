# AWS Deployment Plan - Paperlytics Industrial Monitor

**Created:** 2026-02-27
**Status:** Planning Phase
**Current Hosting:** GitHub Pages
**Target Hosting:** AWS (Cognito + Amplify + API Gateway + Lambda + S3/SageMaker)

---

## Executive Summary

Migrate the Paperlytics Industrial Monitor from GitHub Pages to a secure AWS infrastructure with real-time sensor data capabilities and ML model integration.

---

## Current State Analysis

### Application Overview
| Aspect | Current Status |
|--------|----------------|
| **Frontend** | React 19 SPA deployed to GitHub Pages |
| **Data** | Mock/simulated - only SCT variable cycles through CSV data |
| **Backend** | None - all data is local/hardcoded |
| **Auth** | Client-side SHA-256 hashed passwords (not secure for production) |
| **Real-time** | Simulated via 4-second intervals from static CSV |

### Key Files That Need Modification
| File | Current Purpose | AWS Integration |
|------|-----------------|-----------------|
| `src/config/auth.js` | Client-side SHA-256 hashing | Replace with AWS Cognito |
| `src/services/variableService.js` | Mock random data generation | API Gateway + Lambda |
| `src/services/sctService.js` | Local CSV cycling (1440 points) | S3 + Lambda real-time |
| `vite.config.js` | GitHub Pages base path | Amplify configuration |

---

## Target Architecture

```
┌─────────────────────────────────────────────────────────────────────────────┐
│                         AWS ARCHITECTURE                                     │
├─────────────────────────────────────────────────────────────────────────────┤
│                                                                              │
│  ┌──────────┐    ┌─────────────┐    ┌─────────────┐    ┌────────────────┐  │
│  │  Users   │───▶│   Cognito   │───▶│   Amplify   │───▶│  React App     │  │
│  │          │    │  (Auth)     │    │  (Hosting)  │    │  (Your Code)   │  │
│  └──────────┘    └─────────────┘    └─────────────┘    └───────┬────────┘  │
│                                                                 │           │
│                                                                 ▼           │
│  ┌─────────────────────────────────────────────────────────────────────┐   │
│  │                         API Gateway (REST/WebSocket)                 │   │
│  └────────────────────────────────┬────────────────────────────────────┘   │
│                                   │                                         │
│           ┌───────────────────────┼───────────────────────┐                │
│           ▼                       ▼                       ▼                │
│  ┌──────────────┐       ┌──────────────┐       ┌──────────────────┐       │
│  │   Lambda     │       │   Lambda     │       │   Lambda         │       │
│  │  (Fetch CSV) │       │  (Real-time) │       │  (Predictions)   │       │
│  └──────┬───────┘       └──────┬───────┘       └────────┬─────────┘       │
│         │                      │                        │                  │
│         ▼                      ▼                        ▼                  │
│  ┌──────────────┐       ┌──────────────┐       ┌──────────────────┐       │
│  │     S3       │       │   DynamoDB   │       │   SageMaker      │       │
│  │ (CSV Files)  │       │ (Live Data)  │       │  (ML Models)     │       │
│  └──────────────┘       └──────────────┘       └──────────────────┘       │
│                                                                            │
└────────────────────────────────────────────────────────────────────────────┘
```

---

## Data Flow Options

### Option 1: Periodic Updates (Recommended to Start)
```
CSV Files (Your Machine) → S3 Bucket → Lambda (Triggered) → DynamoDB → API Gateway → React App
                          ↑
                    Scheduled Upload
                    (Every 1-5 min)
```

### Option 2: True Real-Time (WebSocket)
```
Sensors → AWS IoT Core → Lambda → DynamoDB → API Gateway (WebSocket) → React App
                                              ↓
                                         Push Updates
```

---

## CSV Files to Connect

| CSV File | Size | Purpose | Update Frequency |
|----------|------|---------|------------------|
| `sct_du_abnormal.csv` | Small | SCT sensor data (1440 points) | Real-time (minutes) |
| `30min_full_predictions.csv` | 235MB | ML predictions | Every 30 min |
| `30min_predictions_full_dataset.csv` | 165MB | Extended predictions | Every 30 min |
| `analysis_55_imputed_data_clean.csv` | 955MB | Cleaned analysis data | Periodic |
| `imputed_data.csv` | Large | Multi-sensor merged data | Periodic |
| `30min_correlations.csv` | 3.1KB | Feature correlation analysis | On-demand |
| `30min_feature_importance.csv` | 946B | ML model feature rankings | On-demand |

---

## Real-Time Data Options Comparison

| Option | Latency | Cost | Complexity | Best For |
|--------|---------|------|------------|----------|
| **Polling** (current approach) | 4-30 sec | Low | Low | Starting out |
| **WebSocket API Gateway** | ~100ms | Medium | Medium | Dashboard updates |
| **AWS IoT Core** | ~50ms | Medium | High | Direct sensor integration |

---

## Implementation Phases

### Phase 1: AWS Amplify + Cognito (Authentication & Hosting)
**Timeline:** Week 1

**Tasks:**
- [ ] Create AWS account and set up IAM roles
- [ ] Initialize AWS Amplify project
- [ ] Configure Cognito user pool
- [ ] Set up user groups (admin, user roles)
- [ ] Replace `src/config/auth.js` with Cognito integration
- [ ] Deploy React app to Amplify (auto CI/CD from GitHub)
- [ ] Configure custom domain (optional)

**AWS Services:**
- AWS Amplify
- Amazon Cognito
- AWS IAM

**Files to Create:**
- `amplify.yml` - Build settings
- `src/config/aws-exports.js` - Amplify configuration
- `src/services/authService.js` - Cognito auth methods

---

### Phase 2: API Gateway + Lambda for CSV Data
**Timeline:** Week 2

**Tasks:**
- [ ] Create S3 bucket for CSV storage
- [ ] Upload CSV files to S3
- [ ] Create Lambda functions for data retrieval
- [ ] Set up API Gateway REST endpoints
- [ ] Configure CORS for React app
- [ ] Modify `src/services/variableService.js` to call real APIs
- [ ] Add error handling and retry logic

**AWS Services:**
- Amazon S3
- AWS Lambda
- Amazon API Gateway

**API Endpoints to Create:**
```
GET  /api/variables              - List all variables
GET  /api/variables/{id}         - Get single variable data
POST /api/variables/batch        - Batch fetch multiple variables
GET  /api/sct/current            - Get current SCT value
GET  /api/sct/historical?count=N - Get historical SCT data
```

**Files to Create:**
- `lambda/getVariable.js` - Single variable Lambda
- `lambda/batchVariables.js` - Batch fetch Lambda
- `lambda/getSCTData.js` - SCT data Lambda
- `src/services/apiService.js` - API client

---

### Phase 3: Real-Time Updates (WebSocket)
**Timeline:** Week 3

**Tasks:**
- [ ] Create WebSocket API Gateway
- [ ] Create Lambda for WebSocket connections
- [ ] Create Lambda for pushing updates
- [ ] Set up S3 event triggers (new CSV upload → push to clients)
- [ ] Implement WebSocket client in React app
- [ ] Add reconnection logic
- [ ] Handle connection state in UI

**AWS Services:**
- Amazon API Gateway (WebSocket)
- AWS Lambda
- Amazon DynamoDB (connection tracking)

**Files to Create:**
- `lambda/wsConnect.js` - Handle WebSocket connections
- `lambda/wsDisconnect.js` - Handle disconnections
- `lambda/wsPushUpdate.js` - Push data to clients
- `src/services/websocketService.js` - WebSocket client
- `src/hooks/useRealtimeData.js` - React hook for real-time data

---

### Phase 4: SageMaker Integration (ML Predictions)
**Timeline:** Week 4

**Tasks:**
- [ ] Package ML models for SageMaker
- [ ] Deploy models to SageMaker endpoint
- [ ] Create Lambda to invoke SageMaker
- [ ] Add prediction API endpoint
- [ ] Integrate predictions into dashboard
- [ ] Set up model monitoring

**AWS Services:**
- Amazon SageMaker
- AWS Lambda
- Amazon CloudWatch (monitoring)

**Files to Create:**
- `lambda/getPrediction.js` - Invoke SageMaker endpoint
- `src/services/predictionService.js` - Prediction API client

---

## Cost Estimation (Monthly)

| Service | Estimated Cost | Notes |
|---------|----------------|-------|
| Amplify Hosting | $0-15 | Free tier covers most usage |
| Cognito | $0-5 | Free tier: 50,000 MAU |
| API Gateway | $3-10 | Per million requests |
| Lambda | $0-5 | Free tier: 1M requests/month |
| S3 | $5-20 | Depends on storage & transfers |
| DynamoDB | $0-10 | On-demand pricing |
| SageMaker | $50-200 | Depends on endpoint size |
| **Total** | **$60-270** | Varies with usage |

---

## Security Considerations

### Authentication
- [ ] Use Cognito for user authentication (replaces client-side hashing)
- [ ] Implement MFA for admin accounts
- [ ] Use JWT tokens for API authorization
- [ ] Set up proper IAM roles with least privilege

### Data Protection
- [ ] Enable S3 bucket encryption (SSE-S3 or SSE-KMS)
- [ ] Use HTTPS for all API endpoints
- [ ] Enable CloudTrail for audit logging
- [ ] Configure VPC for Lambda functions (if needed)

### API Security
- [ ] Enable API Gateway throttling
- [ ] Add request validation
- [ ] Use API keys for external access
- [ ] Configure CORS properly

---

## Rollback Plan

If issues arise during migration:
1. GitHub Pages deployment remains available
2. Can switch DNS back to GitHub Pages
3. All code changes in separate branch until verified
4. Gradual migration (auth first, then data, then real-time)

---

## Success Criteria

- [ ] Users can log in via Cognito
- [ ] Dashboard loads all 66 variables from API
- [ ] SCT data updates in real-time from S3
- [ ] ML predictions available via SageMaker
- [ ] Response time < 500ms for API calls
- [ ] WebSocket reconnection works reliably
- [ ] Zero downtime during migration

---

## Next Steps

1. **Immediate:** Set up AWS account and IAM roles
2. **This Week:** Start Phase 1 (Amplify + Cognito)
3. **Decision Needed:** Choose real-time approach (polling vs WebSocket)
4. **Decision Needed:** Determine sensor data upload mechanism

---

## Resources

- [AWS Amplify Documentation](https://docs.amplify.aws/)
- [Amazon Cognito Developer Guide](https://docs.aws.amazon.com/cognito/)
- [API Gateway WebSocket APIs](https://docs.aws.amazon.com/apigateway/latest/developerguide/apigateway-websocket-api.html)
- [SageMaker Deployment Guide](https://docs.aws.amazon.com/sagemaker/)

---

## Notes

_Add implementation notes and decisions here as the project progresses._

---

**Last Updated:** 2026-02-27
