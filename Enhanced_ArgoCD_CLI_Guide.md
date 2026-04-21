# Enhanced ArgoCD CLI - Complete Usage Guide

The `enhanced_argocd.py` command provides a comprehensive CLI interface for ArgoCD operations with the enhanced dashboard functionality integrated as a subcommand.

## 🚀 Quick Start

```bash
# Enhanced dashboard with all features
python enhanced_argocd.py dashboard --interactive

# Check individual application status
python enhanced_argocd.py status my-app --namespace production

# Dashboard with filters and reports
python enhanced_argocd.py dashboard --health "Degraded,Progressing" --save-health-reports
```

## 📋 Available Commands

### 1. **dashboard** - Enhanced Dashboard
The flagship feature with comprehensive filtering and reporting capabilities.

```bash
# Basic dashboard
python enhanced_argocd.py dashboard --summary-only

# Interactive filter builder
python enhanced_argocd.py dashboard --interactive

# Filter by namespace
python enhanced_argocd.py dashboard --namespaces "prod,staging,dev"

# Filter by health status
python enhanced_argocd.py dashboard --health "Degraded,Unknown,Progressing"

# Filter by sync status
python enhanced_argocd.py dashboard --sync "OutOfSync,Unknown"

# Filter by project
python enhanced_argocd.py dashboard --projects "critical,production"

# Filter by name patterns
python enhanced_argocd.py dashboard --name-patterns "billing,payment,invoice"

# Combined filtering
python enhanced_argocd.py dashboard \
  --namespaces "production" \
  --health "Degraded" \
  --save-json critical_issues.json \
  --save-health-reports

# Watch mode - auto-refresh dashboard
python enhanced_argocd.py dashboard --watch-dashboard 30 --summary-only

# Limit output for large datasets
python enhanced_argocd.py dashboard --max-rows 20
```

#### Dashboard Report Generation
```bash
# JSON report with metadata
python enhanced_argocd.py dashboard --save-json full_report.json

# CSV for spreadsheet analysis
python enhanced_argocd.py dashboard --save-csv applications.csv

# Health-specific reports (separate files for each health status)
python enhanced_argocd.py dashboard --save-health-reports

# Combined reporting
python enhanced_argocd.py dashboard \
  --namespaces "production,staging" \
  --save-json prod_staging.json \
  --save-csv prod_staging.csv \
  --save-health-reports
```

### 2. **status** - Individual Application Status
Check detailed status of a specific application.

```bash
# Basic status check
python enhanced_argocd.py status my-app

# With namespace
python enhanced_argocd.py status my-app --namespace production

# Save status to file
python enhanced_argocd.py status my-app --save-json app_status.json
```

### 3. **history** - Sync History
View sync history for an application.

```bash
# View sync history
python enhanced_argocd.py history my-app --namespace production
```

### 4. **rollback** - Interactive Rollback
Rollback applications to previous versions.

```bash
# Interactive rollback menu
python enhanced_argocd.py rollback my-app --namespace production

# Rollback to specific revision
python enhanced_argocd.py rollback my-app --revision abc123def
```

### 5. **inspect** - Deep Resource Inspection
Detailed resource inspection and troubleshooting.

```bash
# Deep inspection
python enhanced_argocd.py inspect my-app --namespace production
```

### 6. **sync** - Trigger Sync Operations
Trigger application synchronization.

```bash
# Trigger sync
python enhanced_argocd.py sync my-app --namespace production

# Dry run
python enhanced_argocd.py sync my-app --dry-run

# Prune resources
python enhanced_argocd.py sync my-app --prune
```

### 7. **watch** - Continuous Monitoring
Legacy watchlist-based monitoring mode.

```bash
# Watch mode with existing watchlist
python enhanced_argocd.py watch --interval 60
```

### 8. **watchlist** - Manage Watchlists
Create and manage application watchlists.

```bash
# Interactive watchlist builder
python enhanced_argocd.py watchlist --interactive

# Auto-generate watchlist
python enhanced_argocd.py watchlist --auto --namespace production

# Create preset watchlists
python enhanced_argocd.py watchlist --presets
```

## 🎯 Common Use Cases

### 1. Daily Operations Dashboard
```bash
# Quick health overview
python enhanced_argocd.py dashboard --summary-only

# Check unhealthy applications
python enhanced_argocd.py dashboard --health "Degraded,Unknown" --max-rows 20
```

### 2. Production Environment Monitoring
```bash
# Production-only dashboard
python enhanced_argocd.py dashboard \
  --namespaces "production,prod-east,prod-west" \
  --save-json production_status.json

# Watch production health
python enhanced_argocd.py dashboard \
  --namespaces "production" \
  --watch-dashboard 60 \
  --summary-only
```

### 3. Issue Investigation
```bash
# Find all problematic applications
python enhanced_argocd.py dashboard \
  --health "Degraded,Unknown" \
  --sync "OutOfSync" \
  --save-health-reports

# Deep dive into specific application
python enhanced_argocd.py status my-problematic-app --namespace production
python enhanced_argocd.py inspect my-problematic-app --namespace production
```

### 4. Reporting and Analytics
```bash
# Comprehensive environment report
python enhanced_argocd.py dashboard \
  --save-json "environment_report_$(date +%Y%m%d).json" \
  --save-csv "environment_report_$(date +%Y%m%d).csv" \
  --save-health-reports

# Billing ecosystem analysis
python enhanced_argocd.py dashboard \
  --name-patterns "billing,payment,invoice,subscription" \
  --save-json billing_ecosystem.json
```

### 5. Team-Specific Views
```bash
# Frontend team applications
python enhanced_argocd.py dashboard \
  --name-patterns "ui,frontend,web,portal" \
  --save-csv frontend_apps.csv

# Database-related applications
python enhanced_argocd.py dashboard \
  --name-patterns "db,database,postgres,mysql,mongo" \
  --save-json database_apps.json
```

## 📊 Output Examples

### Dashboard Summary
```
🏥 ENHANCED ARGOCD DASHBOARD
=======================================================================
⏰ Generated: 2025-09-24 16:56:01

📊 OVERVIEW (758 applications)
──────────────────────────────────────────────────
Health Status:
  🔴 Degraded    :   3 (  0.4%)
  🟢 Healthy     : 749 ( 98.8%)
  🟡 Progressing :   6 (  0.8%)

Sync Status:
  ✅ Synced      : 757 ( 99.9%)
  ❌ Unknown     :   1 (  0.1%)

Top Namespaces:
  📁 production      : 643 ( 84.8%)
  📁 staging         :  88 ( 11.6%)
  📁 development     :  25 (  3.3%)
```

### Individual Status Check
```
📋 APPLICATION OVERVIEW
────────────────────────────────────────
Name                : my-application
Namespace           : production
Health Status       : Healthy
Sync Status         : Synced
Repository          : https://github.com/company/app.git
Last Sync           : 2025-09-24 10:30:15

📈 SYNC HISTORY (from status.history)
──────────────────────────────────────────────────
| ID | Initiated By    | Revision | Deployed At         |
|----|-----------------|----------|---------------------|
| 15 | john.doe        | abc123   | 2025-09-24 10:30:15 |
| 14 | jane.smith      | def456   | 2025-09-23 14:20:08 |
```

## 🔧 Advanced Features

### Interactive Mode
The `--interactive` flag provides a menu-driven interface for building complex filters:

```bash
python enhanced_argocd.py dashboard --interactive
```

This opens an interactive menu where you can:
1. Select namespaces from available options
2. Choose projects from your ArgoCD
3. Pick health/sync statuses
4. Enter name patterns
5. Preview and apply filters
6. Save results to files

### Watch Mode
Real-time monitoring with auto-refresh:

```bash
# Refresh every 30 seconds
python enhanced_argocd.py dashboard --watch-dashboard 30 --summary-only

# Watch specific namespaces
python enhanced_argocd.py dashboard \
  --namespaces "production" \
  --watch-dashboard 60 \
  --health "Degraded,Progressing"
```

### Report Generation
Multiple output formats for different use cases:

1. **JSON**: Structured data with metadata
2. **CSV**: Spreadsheet-compatible
3. **Health-specific**: Separate files per health status
4. **Terminal**: Color-coded visual output

## 🚀 Integration Examples

### CI/CD Pipeline Integration
```bash
#!/bin/bash
# deployment-health-check.sh

echo "Checking deployment health..."

# Get unhealthy applications
python enhanced_argocd.py dashboard \
  --namespaces "production" \
  --health "Degraded,Unknown" \
  --save-json issues.json

# Check if any issues found
if [ -s issues.json ] && [ "$(jq '.total_applications' issues.json)" -gt 0 ]; then
    echo "❌ Deployment issues found!"
    python enhanced_argocd.py dashboard --namespaces "production" --health "Degraded,Unknown"
    exit 1
else
    echo "✅ All applications healthy!"
    exit 0
fi
```

### Monitoring Script
```bash
#!/bin/bash
# daily-argocd-report.sh

DATE=$(date +%Y%m%d)

# Generate comprehensive report
python enhanced_argocd.py dashboard \
  --save-json "daily_report_${DATE}.json" \
  --save-csv "daily_report_${DATE}.csv" \
  --save-health-reports

# Check for critical issues
python enhanced_argocd.py dashboard \
  --health "Degraded,Unknown" \
  --save-json "critical_issues_${DATE}.json"

echo "Daily ArgoCD report generated!"
```

## 📈 Performance Tips

1. **Use summary-only for quick checks**: `--summary-only`
2. **Limit rows for large datasets**: `--max-rows 50`
3. **Filter early to reduce processing**: `--namespaces`, `--health`
4. **Use watch mode for monitoring**: `--watch-dashboard 60`

## 🛠️ Troubleshooting

### Common Issues
1. **Authentication Failed**: Check `.env` file configuration
2. **Permission Denied**: Verify RBAC permissions in ArgoCD
3. **No Applications Found**: Remove filters to see all applications first
4. **Large Dataset Issues**: Use `--max-rows` and `--summary-only`

---

**Enhanced ArgoCD CLI** - Your comprehensive GitOps monitoring and management solution! 🚀
