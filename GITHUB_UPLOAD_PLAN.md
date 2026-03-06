# GitHub Upload Plan - Paperlytics

> **Repo:** https://github.com/czdeveloper25/Paperlytics
> **Branch:** main
> **Created:** March 6, 2026

---

## Summary of Changes

You reorganized the project structure. Git sees:
- **9 files "deleted"** (actually moved to `machine_speed_project/`)
- **4 new items** to add (including new folder)

---

## DO NOT TOUCH - Amplify/Cognito Files

These files contain your AWS Amplify and Cognito configuration. **DO NOT modify or overwrite:**

| File | Reason |
|------|--------|
| `amplify.yml` | AWS Amplify build config |
| `.env.example` | Environment template |
| `src/config/aws-exports.js` | Cognito pool IDs & settings |
| `src/config/auth.js` | Auth configuration |
| `.github/workflows/deploy.yml` | CI/CD deployment workflow |
| `package.json` | May have Amplify dependencies |
| `package-lock.json` | Dependency lock |

---

## Files That Were MOVED (Git sees as "deleted")

These files are NOT deleted - they were moved to `machine_speed_project/`. You need to tell Git about the move:

| Original Location | New Location |
|-------------------|--------------|
| `BCVariable.csv` | `machine_speed_project/data/BCVariable.csv` |
| `CODEBASE.md` | `machine_speed_project/docs/CODEBASE.md` |
| `README.md` | `machine_speed_project/docs/README.md` |
| `RESPONSIVE_DESIGN.md` | `machine_speed_project/docs/RESPONSIVE_DESIGN.md` |
| `UPDATES.md` | `machine_speed_project/docs/UPDATES.md` |
| `dataplan.md` | `machine_speed_project/docs/dataplan.md` |
| `sct_du_abnormal.csv` | `machine_speed_project/data/sct_du_abnormal.csv` |
| `vinformation.csv` | `machine_speed_project/data/vinformation.csv` |
| `src/scripts/dummysct.py` | DELETED (was test file) |

---

## NEW Files to Add

| File/Folder | Size | Action |
|-------------|------|--------|
| `DASHBOARD_GUIDE.md` | 5KB | ADD to Git |
| `machine_speed_project/PROJECT_GUIDE.md` | 9.5KB | ADD to Git |
| `machine_speed_project/docs/` | ~150KB | ADD to Git |
| `machine_speed_project/results/` | ~80KB | ADD to Git |
| `machine_speed_project/models/` | 11MB | ADD to Git (small models only) |
| `machine_speed_project/visualizations/` | 9MB | ADD to Git |
| `machine_speed_project/plots/` | 900KB | ADD to Git |
| `machine_speed_project/model_comparison_plots/` | 5.5MB | ADD to Git |
| `machine_speed_project/notebooks/` | 6MB | OPTIONAL (large) |
| `src/scripts/machine_speed_prediction.py` | ~20KB | ADD to Git |

---

## LARGE FILES - Must Add to .gitignore

These files are TOO LARGE for GitHub (>100MB limit). Add them to `.gitignore`:

| File | Size | Location |
|------|------|----------|
| `analysis_55_imputed_data_clean.csv` | 1.0GB | machine_speed_project/data/ |
| `production_clean_data.csv` | 846MB | machine_speed_project/data/ |
| `prediction.csv` | 525MB | machine_speed_project/data/ |
| `primary_variables_cleaned.csv` | 314MB | machine_speed_project/data/ |
| `30min_full_predictions.csv` | 235MB | machine_speed_project/data/ |

---

## Step-by-Step Upload Instructions

### Step 1: Update .gitignore (add large files)

Add these lines to `.gitignore`:
```
# Large data files (too big for GitHub)
machine_speed_project/data/*.csv
machine_speed_project/data/*.xlsx
_TO_DELETE/

# Keep small reference CSVs in results/
!machine_speed_project/results/*.csv
```

### Step 2: Stage the moved files correctly

```bash
# Tell Git these files were moved, not deleted
git rm BCVariable.csv CODEBASE.md README.md RESPONSIVE_DESIGN.md UPDATES.md dataplan.md sct_du_abnormal.csv vinformation.csv
git rm src/scripts/dummysct.py
```

### Step 3: Add new files

```bash
# Add the new guide
git add DASHBOARD_GUIDE.md

# Add the ML project structure (excluding large data)
git add machine_speed_project/PROJECT_GUIDE.md
git add machine_speed_project/docs/
git add machine_speed_project/results/
git add machine_speed_project/models/
git add machine_speed_project/visualizations/
git add machine_speed_project/plots/
git add machine_speed_project/model_comparison_plots/

# Add the Python script
git add src/scripts/machine_speed_prediction.py

# OPTIONAL: Add notebooks (6MB - may be large)
# git add machine_speed_project/notebooks/
```

### Step 4: Verify what will be committed

```bash
git status
```

**Should show:**
- Deleted: 9 old files from root
- New files: machine_speed_project/*, DASHBOARD_GUIDE.md, src/scripts/machine_speed_prediction.py

**Should NOT show:**
- Any changes to amplify.yml, .env.example, src/config/*, .github/*
- Large CSV files

### Step 5: Commit

```bash
git commit -m "Reorganize project structure: move ML files to machine_speed_project/

- Move documentation to machine_speed_project/docs/
- Move data references to machine_speed_project/data/
- Add PROJECT_GUIDE.md and DASHBOARD_GUIDE.md
- Add visualizations, models, and results folders
- Remove dummysct.py (test file)
- Add machine_speed_prediction.py script

Note: Large data files (>100MB) excluded from repo"
```

### Step 6: Push

```bash
git push origin main
```

---

## What Stays the Same (Unchanged)

These files will NOT be modified:

```
✅ amplify.yml                    (Amplify config)
✅ .env.example                   (Env template)
✅ src/config/aws-exports.js      (Cognito config)
✅ src/config/auth.js             (Auth config)
✅ .github/workflows/deploy.yml   (CI/CD)
✅ package.json                   (Dependencies)
✅ package-lock.json              (Lock file)
✅ src/components/*               (React components)
✅ src/context/*                  (React contexts)
✅ src/services/*                 (API services)
✅ src/hooks/*                    (React hooks)
✅ src/data/*                     (Static data)
✅ index.html                     (Entry point)
✅ vite.config.js                 (Build config)
✅ tailwind.config.js             (CSS config)
✅ All other existing files
```

---

## Final Repository Structure

After upload, your repo will look like:

```
Paperlytics/
├── .github/workflows/         # CI/CD (unchanged)
├── src/                       # React app (unchanged)
│   ├── components/
│   ├── config/               # AWS/Cognito (unchanged)
│   ├── context/
│   ├── services/
│   ├── hooks/
│   ├── data/
│   └── scripts/
│       └── machine_speed_prediction.py  # NEW
│
├── machine_speed_project/     # NEW - ML work
│   ├── PROJECT_GUIDE.md
│   ├── docs/
│   ├── models/
│   ├── results/
│   ├── visualizations/
│   ├── plots/
│   └── model_comparison_plots/
│
├── DASHBOARD_GUIDE.md         # NEW
├── amplify.yml                # (unchanged)
├── package.json               # (unchanged)
└── [other config files]       # (unchanged)
```

---

## Verification Checklist

Before pushing, verify:

- [ ] `amplify.yml` is NOT in staged changes
- [ ] `src/config/aws-exports.js` is NOT in staged changes
- [ ] `.env.example` is NOT in staged changes
- [ ] Large CSV files are NOT in staged changes
- [ ] `_TO_DELETE/` is NOT in staged changes
- [ ] New `machine_speed_project/` folder IS in staged changes
- [ ] `DASHBOARD_GUIDE.md` IS in staged changes

---

## If Something Goes Wrong

### Undo all staged changes:
```bash
git reset HEAD
```

### Restore a deleted file:
```bash
git checkout HEAD -- <filename>
```

### Check what would be pushed:
```bash
git diff --stat origin/main
```
