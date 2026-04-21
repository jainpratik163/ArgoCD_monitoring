# Enhanced ArgoCD Dashboard

A comprehensive dashboard solution for monitoring ArgoCD applications with advanced filtering, namespace support, and flexible reporting capabilities.

## 🚀 Features

### Core Capabilities
- **Namespace-based filtering**: Filter applications by specific namespaces
- **Health status monitoring**: Monitor application health (Healthy, Progressing, Degraded, Unknown)
- **Sync status tracking**: Track sync status (Synced, OutOfSync, Unknown)
- **Project-based filtering**: Filter by ArgoCD projects
- **Pattern matching**: Search applications by name patterns
- **Repository filtering**: Filter by source repository patterns

### Reporting Features
- **JSON reports**: Structured data export with metadata
- **CSV reports**: Spreadsheet-compatible exports
- **Health-specific reports**: Separate reports for each health status
- **Comprehensive statistics**: Detailed breakdowns and analytics
- **Interactive mode**: GUI-like filter builder

### Display Options
- **Summary mode**: High-level statistics only
- **Detailed tables**: Full application details with color coding
- **Row limiting**: Handle large datasets efficiently
- **Color-coded output**: Visual status indicators

## 📋 Requirements

```bash
pip install requests tabulate python-dotenv urllib3
```

## ⚙️ Configuration

Create a `.env` file in the ArgoCD directory:

```env
ARGOCD_SERVER=https://your-argocd-server.com
ARGOCD_USERNAME=admin
ARGOCD_PASSWORD=your-password
# Optional: Use JWT token instead
ARGOCD_TOKEN=your-jwt-token
```

## 🎯 Usage Examples

### Basic Usage

```bash
# Show dashboard summary for all applications
python enhanced_dashboard.py --summary-only

# Show detailed view with limited rows
python enhanced_dashboard.py --max-rows 20
```

### Filtering Examples

```bash
# Filter by namespace
python enhanced_dashboard.py --namespaces "production,staging"

# Filter by health status
python enhanced_dashboard.py --health "Degraded,Unknown,Progressing"

# Filter by sync status
python enhanced_dashboard.py --sync "OutOfSync"

# Filter by project
python enhanced_dashboard.py --projects "default,critical-apps"

# Filter by name patterns
python enhanced_dashboard.py --name-patterns "billing,payment,invoice"

# Filter by repository
python enhanced_dashboard.py --repositories "github.com,gitlab.com"

# Combined filtering
python enhanced_dashboard.py --namespaces "prod" --health "Degraded" --save-json critical_issues.json
```

### Report Generation

```bash
# Save to JSON with metadata
python enhanced_dashboard.py --save-json full_report.json

# Save to CSV for Excel
python enhanced_dashboard.py --save-csv applications.csv

# Generate health-specific reports
python enhanced_dashboard.py --save-health-reports

# Generate filtered reports
python enhanced_dashboard.py --health "Degraded,Progressing" --save-health-reports --save-json issues.json
```

### Interactive Mode

```bash
# Use interactive filter builder
python enhanced_dashboard.py --interactive
```

The interactive mode provides a menu-driven interface to:
1. Select namespaces from available options
2. Choose projects from your ArgoCD
3. Pick health/sync statuses
4. Enter name patterns
5. Preview and apply filters
6. Save results to files

## 📊 Output Examples

### Summary Output
```
🏥 ENHANCED ARGOCD DASHBOARD
=======================================================================
⏰ Generated: 2025-09-24 16:45:32

📊 OVERVIEW (758 applications)
──────────────────────────────────────────────────
Health Status:
  🔴 Degraded    :   3 (  0.4%)  
  🟢 Healthy     : 750 ( 98.9%)
  🟡 Progressing :   5 (  0.7%)

Sync Status:
  ✅ Synced      : 757 ( 99.9%)
  ❌ Unknown     :   1 (  0.1%)

Top Namespaces:
  📁 production      : 643 ( 84.8%)
  📁 staging         :  88 ( 11.6%)
  📁 development     :  25 (  3.3%)
```

### Detailed Table Output
```
📋 DETAILED APPLICATION STATUS
────────────────────────────────────────────────────────────────────────
| Application        | Namespace   | Health         | Sync      | Project   | Last Sync           |
|====================|=============|================|===========|===========|=====================|
| billing-service    | production  | 🟢 Healthy     | ✅ Synced | critical  | 2025-09-24 10:30:15 |
| payment-gateway    | production  | 🔴 Degraded    | ✅ Synced | critical  | 2025-09-24 09:45:22 |
| user-management    | staging     | 🟡 Progressing | ✅ Synced | default   | 2025-09-24 11:20:08 |
```

## 📁 Generated Reports

### JSON Report Structure
```json
{
  "generated_at": "2025-09-24T16:45:54.137799",
  "total_applications": 758,
  "filters_applied": {
    "namespaces": ["production", "staging"],  
    "health_statuses": ["Degraded"]
  },
  "summary": {
    "health_breakdown": {
      "Healthy": 750,
      "Degraded": 3,
      "Progressing": 5
    },
    "sync_breakdown": {
      "Synced": 757,
      "Unknown": 1
    }
  },
  "applications": [
    {
      "name": "billing-service",
      "namespace": "production",
      "project": "critical",
      "health": "Healthy",
      "sync": "Synced",
      "repository": "https://github.com/company/billing-service.git",
      "path": "k8s/overlays/production",
      "target_revision": "main",
      "destination_cluster": "https://kubernetes.default.svc",
      "destination_namespace": "production",
      "created": "2025-08-11T05:42:52Z",
      "last_sync": "2025-09-24 10:30:15",
      "sync_revision": "abc123def456"
    }
  ]
}
```

### Health-Specific Reports
When using `--save-health-reports`, separate files are created:
- `health_report_healthy.json` - All healthy applications
- `health_report_degraded.json` - Applications with issues
- `health_report_progressing.json` - Applications being deployed
- `health_report_unknown.json` - Applications with unknown status

### CSV Report
```csv
name,namespace,project,health,sync,repository,path,target_revision,destination_cluster,destination_namespace,created,last_sync,sync_revision
billing-service,production,critical,Healthy,Synced,https://github.com/company/billing.git,k8s/prod,main,https://kubernetes.default.svc,production,2025-08-11T05:42:52Z,2025-09-24 10:30:15,abc123
```

## 🔧 Advanced Usage

### Custom Filtering Logic
The dashboard supports complex filtering combinations:

```bash
# Find problematic applications in production namespaces
python enhanced_dashboard.py \
  --namespaces "prod-east,prod-west,prod-central" \
  --health "Degraded,Unknown" \
  --save-health-reports \
  --save-json production_issues.json

# Applications that need attention
python enhanced_dashboard.py \
  --sync "OutOfSync" \
  --health "Degraded,Progressing" \
  --max-rows 50 \
  --save-csv needs_attention.csv

# Billing-related applications across all environments
python enhanced_dashboard.py \
  --name-patterns "billing,invoice,payment,subscription" \
  --save-json billing_ecosystem.json
```

### Integration with Scripts
```bash
#!/bin/bash
# Daily health check script

echo "Generating daily ArgoCD health report..."

# Generate comprehensive report
python enhanced_dashboard.py --save-json "daily_report_$(date +%Y%m%d).json"

# Generate issues report
python enhanced_dashboard.py \
  --health "Degraded,Unknown" \
  --sync "OutOfSync" \
  --save-health-reports \
  --save-json "issues_$(date +%Y%m%d).json"

# Check production health
python enhanced_dashboard.py \
  --namespaces "production,prod-east,prod-west" \
  --summary-only > "production_health_$(date +%Y%m%d).txt"

echo "Reports generated successfully!"
```

## 🎨 Color Coding

The dashboard uses intuitive color coding:
- 🟢 **Green**: Healthy applications, successful syncs
- 🟡 **Yellow**: Applications in progress, warnings
- 🔴 **Red**: Degraded applications, critical issues  
- ⚪ **White**: Unknown status
- ✅ **Checkmark**: Synced applications
- ❌ **X**: Out of sync applications

## 🔍 Comparison with Basic Tools

| Feature | Basic app_status_checker | Enhanced Dashboard |
|---------|--------------------------|-------------------|
| Single app status | ✅ | ✅ |
| Multiple app overview | ❌ | ✅ |
| Namespace filtering | ✅ (single) | ✅ (multiple) |
| Health filtering | ❌ | ✅ |
| Report generation | ❌ | ✅ (JSON/CSV) |
| Interactive mode | ❌ | ✅ |
| Statistics | ❌ | ✅ |
| Batch processing | ❌ | ✅ |

## 🚀 Performance Tips

1. **Use summary mode** for quick overviews: `--summary-only`
2. **Limit rows** for large datasets: `--max-rows 100`
3. **Filter early** to reduce processing time
4. **Cache results** by saving to JSON for repeated analysis

## 🛠️ Troubleshooting

### Common Issues

1. **Authentication Failed**
   ```
   ❌ Authentication failed - HTTP 401
   ```
   - Check ARGOCD_USERNAME and ARGOCD_PASSWORD in .env
   - Verify ArgoCD server URL is correct
   - Try using JWT token instead

2. **Permission Denied**
   ```  
   ❌ Permission test failed - HTTP 403
   ```
   - User needs proper RBAC permissions
   - Contact ArgoCD administrator
   - Check if user can access ArgoCD UI

3. **No Applications Found**
   ```
   ⚠️  No applications found matching criteria
   ```
   - Remove filters to see all applications first
   - Check namespace names are correct
   - Verify project names exist

4. **Large Dataset Issues**
   ```
   # Use row limiting and summary mode
   python enhanced_dashboard.py --summary-only --max-rows 50
   ```

### Debug Mode
Add verbose output by modifying the script to include debug prints, or check the ArgoCD server logs.

## 📈 Future Enhancements

Potential improvements for the dashboard:
- Real-time monitoring mode
- Alerting based on health thresholds
- Historical trend analysis
- Integration with monitoring systems
- Web-based UI
- Slack/Teams notifications
- Custom health check definitions

## 🤝 Contributing

The dashboard is modular and extensible. Key areas for contribution:
- Additional filter types
- New report formats (Excel, PDF)
- Performance optimizations
- UI improvements
- Integration plugins

---

*Enhanced ArgoCD Dashboard - Comprehensive monitoring and reporting for your GitOps infrastructure* 🚀
