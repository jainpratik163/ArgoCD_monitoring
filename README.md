# ArgoCD Enhanced Management Suite

A comprehensive set of tools for managing and monitoring ArgoCD applications with enterprise-grade features, designed to work within RBAC constraints.

## 🚀 Features

- **🏥 Enhanced Dashboard** - Advanced dashboard with 7+ filter types, reporting, and real-time monitoring
- **📊 Application Status Checking** - Detailed health and sync status for individual applications  
- **🔍 Multi-Application Monitoring** - Monitor hundreds of applications simultaneously with smart filtering
- **⏱️ Continuous Monitoring** - Watch mode with real-time updates and auto-refresh
- **📈 Real Sync History** - Access actual ArgoCD deployment history with real user data and git revisions
- **🔄 Sync Management** - History tracking and rollback capabilities with complete deployment timeline
- **🔧 Resource Inspection** - Deep dive into Kubernetes resources and troubleshooting
- **📝 Comprehensive Reporting** - JSON, CSV, and health-specific reports with statistics
- **🎯 Smart Filtering** - Filter by namespace, health, sync status, projects, name patterns, repositories
- **🚀 Production Ready** - Handles 750+ applications, RBAC-friendly, optimized API access patterns

## 🆕 Latest Enhancements (September 2024)

### 🏥 Enhanced Dashboard Integration
- **Unified CLI**: All dashboard features integrated into `enhanced_argocd.py dashboard`
- **Advanced Filtering**: 7+ filter types (namespace, health, sync, projects, patterns, repositories)
- **Comprehensive Reporting**: JSON, CSV, and health-specific reports with statistics
- **Interactive Mode**: Menu-driven filter builder for complex queries
- **Real-time Monitoring**: Watch mode with auto-refresh and customizable intervals
- **Production Scale**: Successfully tested with 750+ applications

### 🔧 Key Improvements
- **Hybrid API Access**: Intelligent switching between direct API and cache-based access
- **Real Deployment History**: Access actual ArgoCD `status.history` with real user initiators
- **Smart Performance**: Optimized for large datasets with row limiting and summary modes
- **Enhanced RBAC Support**: Works with various permission levels and constraints
- **Color-coded Output**: Visual health indicators and status representation

## 📋 Prerequisites

### Required Python Packages
```bash
pip install requests python-dotenv tabulate urllib3 networkx matplotlib plotly pandas
```

### Environment Configuration
Create a `.env` file in the project directory:

```bash
# .env file
ARGOCD_SERVER=https://your-argocd-server.com
ARGOCD_USERNAME=your-username
ARGOCD_PASSWORD=your-password
# Optional: Use token instead of username/password
# ARGOCD_TOKEN=your-jwt-token
```

## � Quick Start

```bash
# 🏥 Enhanced Dashboard - Interactive mode
python3 enhanced_argocd.py dashboard --interactive

# 📊 Quick health overview
python3 enhanced_argocd.py dashboard --summary-only

# 🔍 Find unhealthy applications
python3 enhanced_argocd.py dashboard --health "Degraded,Unknown" --save-health-reports

# 📝 Check individual application
python3 enhanced_argocd.py status my-app --namespace production

# ⏱️ Real-time monitoring
python3 enhanced_argocd.py dashboard --watch-dashboard 30 --summary-only
```

## �🛠️ Installation

1. Clone or download the tools to your directory
2. Install required packages
3. Configure your `.env` file
4. Make scripts executable (optional):
   ```bash
   chmod +x enhanced_argocd.py
   chmod +x app_status_checker.py
   ```

## 📖 Usage Guide

### 1. Individual Application Status Check

Check the health and detailed status of a specific application:

```bash
# Basic status check
python3 enhanced_argocd.py status <MS_NAME> --namespace <namesapce>

# Alternative using the original tool
python3 app_status_checker.py <MS_NAME> --namespace <namesapce>

# Status check without namespace (searches all namespaces)
python3 enhanced_argocd.py status my-application
```

**Output includes:**
- Application overview (health, sync status, repository info)
- Detailed resource status with color coding
- Last sync operation details
- Application conditions and warnings
- Direct link to ArgoCD UI

### 2. Enhanced Multi-Application Dashboard 🚀 **NEW!**

**The flagship feature!** Advanced dashboard with comprehensive filtering, reporting, and real-time monitoring:

```bash
# Interactive dashboard with filter builder
python3 enhanced_argocd.py dashboard --interactive

# Filter by namespaces
python3 enhanced_argocd.py dashboard --namespaces "production,staging,dev"

# Filter by health status
python3 enhanced_argocd.py dashboard --health "Degraded,Unknown,Progressing"

# Filter by sync status
python3 enhanced_argocd.py dashboard --sync "OutOfSync,Unknown"

# Filter by name patterns
python3 enhanced_argocd.py dashboard --name-patterns "billing,payment,invoice"

# Combined filtering with reports
python3 enhanced_argocd.py dashboard \
  --namespaces "production" \
  --health "Degraded" \
  --save-json critical_issues.json \
  --save-health-reports

# Watch mode - auto-refresh dashboard
python3 enhanced_argocd.py dashboard --watch-dashboard 30 --summary-only

# Summary-only view for quick health checks
python3 enhanced_argocd.py dashboard --summary-only --max-rows 20
```

**📊 Enhanced Dashboard Features:**
- **7+ Filter Types**: Namespaces, health, sync, projects, name patterns, repositories
- **Interactive Mode**: Menu-driven filter builder
- **Multiple Output Formats**: JSON, CSV, health-specific reports
- **Real-time Monitoring**: Watch mode with auto-refresh
- **Comprehensive Statistics**: Health breakdowns, top namespaces, project analysis
- **Production Ready**: Handles 750+ applications efficiently

**📈 Report Generation:**
```bash
# JSON report with metadata and statistics
python3 enhanced_argocd.py dashboard --save-json environment_report.json

# CSV for spreadsheet analysis
python3 enhanced_argocd.py dashboard --save-csv applications.csv

# Health-specific reports (separate files per health status)
python3 enhanced_argocd.py dashboard --save-health-reports

# Combined reporting
python3 enhanced_argocd.py dashboard \
  --namespaces "production,staging" \
  --save-json prod_staging.json \
  --save-csv prod_staging.csv \
  --save-health-reports
```

**🎯 Real-World Use Cases:**
```bash
# Daily operations check
python3 enhanced_argocd.py dashboard --health "Degraded,Unknown" --max-rows 20

# Production environment monitoring
python3 enhanced_argocd.py dashboard --namespaces "production,prod-east,prod-west" --watch-dashboard 60

# Billing ecosystem analysis
python3 enhanced_argocd.py dashboard --name-patterns "billing,payment,invoice" --save-json billing_report.json

# Team-specific application views
python3 enhanced_argocd.py dashboard --projects "team-alpha,shared-services" --save-csv team_apps.csv
```

### 2.1. Legacy Dashboard (Watchlist-based)

Traditional dashboard using predefined watchlists:

```bash
# Show dashboard for applications in watchlist
python3 enhanced_argocd.py dashboard

# Use custom watchlist file
python3 enhanced_argocd.py dashboard --watchlist my-apps.json

# Use preset watchlists (auto-generated)
python3 enhanced_argocd.py dashboard --watchlist watchlist_billing.json
python3 enhanced_argocd.py dashboard --watchlist watchlist_critical.json
```

### 2.1. Automatic Watchlist Generation

**No more manual JSON editing!** Create watchlists automatically:

```bash
# Auto-generate watchlist for specific namespace
python3 enhanced_argocd.py watchlist --auto --namespace <namesapce>

# Create common preset watchlists (billing, critical, out-of-sync, etc.)
python3 enhanced_argocd.py watchlist --presets

# Interactive watchlist builder with guided menus
python3 enhanced_argocd.py watchlist --interactive

# User-friendly standalone watchlist manager
python3 watchlist_manager.py

# Filter by name patterns
python3 enhanced_argocd.py watchlist --auto --filter "name_pattern:billing,payment,invoice"

# Filter by health status
python3 enhanced_argocd.py watchlist --auto --filter "health_status:Degraded,Unknown"
```

**Auto-Generated Preset Watchlists:**
- `watchlist_billing.json` - All billing/payment/invoice related applications
- `watchlist_critical.json` - Applications with health issues needing attention
- `watchlist_out_of_sync.json` - Applications that are out of sync with Git
- `watchlist_production.json` - Applications in production namespaces
- `watchlist_staging.json` - Applications in staging namespaces
- `watchlist_development.json` - Applications in development namespaces

**Available Auto-Generation Filters:**

| Filter Type | Example | Description |
|-------------|---------|-------------|
| `namespace` | `production,staging` | Apps in specific namespaces |
| `name_pattern` | `billing,api,service` | Apps with names containing patterns |
| `health_status` | `Healthy,Degraded` | Apps with specific health states |
| `project` | `team-alpha,shared` | Apps in specific ArgoCD projects |

**Sample watchlist.json:**
```json
[
  {"name": "<MS_NAME>", "namespace": "<namesapce>"},
  {"name": "<MS_NAME>", "namespace": "<namesapce>"},
  {"name": "<MS_NAME>", "namespace": "<namesapce>"}
]
```

### 3. Continuous Monitoring (Watch Mode)

Real-time monitoring with automatic refresh:

```bash
# Watch mode with default 30-second intervals
python3 enhanced_argocd.py watch

# Custom refresh interval (60 seconds)
python3 enhanced_argocd.py watch --interval 60

# Watch specific applications
python3 enhanced_argocd.py watch --watchlist production-apps.json --interval 45
```

**Features:**
- Auto-refreshing dashboard
- Color-coded health indicators
- Timestamp for last update
- Press Ctrl+C to stop

### 4. Sync History & Management

View and manage application sync operations with **real deployment history**:

```bash
# View complete sync history (now shows real deployment history!)
python3 enhanced_argocd.py history rt-generic-element --namespace <namesapce>

# View history for any application
python3 enhanced_argocd.py history <MS_NAME> --namespace <namesapce>

# Interactive rollback menu
python3 enhanced_argocd.py rollback <MS_NAME> --namespace <namesapce>

# Rollback to specific revision
python3 enhanced_argocd.py rollback <MS_NAME> --revision abc123

# Trigger sync (dry run)
python3 enhanced_argocd.py sync <MS_NAME> --dry-run

# Trigger sync with prune
python3 enhanced_argocd.py sync <MS_NAME> --prune

# Sync to specific revision
python3 enhanced_argocd.py sync <MS_NAME> --revision abc123
```

**✨ New: Real Deployment History!**
The sync history now shows **actual ArgoCD deployment history** from the `status.history` field:
- Real user initiators (e.g., "Pratik.Jain4@am", "argocd-syncer")
- Actual git commit revisions (e.g., "07f77809", "2588de9b")
- Precise deployment timestamps
- Complete chronological deployment timeline

**Example Output:**
```
📈 SYNC HISTORY: rt-generic-element
────────────────────────────────────────────────────────────
✅ Found 2 history entries from status.history
+-----------------+------------+---------------------+----------+----------+-----------+
| Initiated By    | Revision   | Deployed At         | Target   | Status   | Phase     |
+=================+============+=====================+==========+==========+===========+
| Pratik | 07f77809   | 2025-09-15 16:23:13 | HEAD     | ✅       | Succeeded |
+-----------------+------------+---------------------+----------+----------+-----------+
| argocd-syncer   | 2588de9b   | 2025-08-12 10:03:29 | HEAD     | ✅       | Succeeded |
+-----------------+------------+---------------------+----------+----------+-----------+
```

### 5. Deep Resource Inspection

Analyze individual Kubernetes resources:

```bash
# Inspect failing resources in detail
python3 enhanced_argocd.py inspect <MS_NAME> --namespace <namesapce>
```

**Provides:**
- Basic application status
- Deep dive into unhealthy resources
- Kubernetes events for resources
- Pod-specific issue analysis
- Container status and restart reasons

### 6. Legacy Tools (Archived)

**Note:** The following tools have been moved to `temp_archive/` directory and are no longer actively maintained:

- **`argocd_checker.py`** - Original health checker (superseded by enhanced dashboard)
- **`app_comparator.py`** - Application comparison tools
- **`dependency_mapper.py`** - Dependency analysis and mapping  
- **`dependency_visualizer.py`** - Dependency visualization
- **`health_dashboard.py`** - Legacy dashboard (superseded by enhanced dashboard)

**Legacy Usage (if needed):**
```bash
# Access archived tools from temp_archive directory
python3 temp_archive/argocd_checker.py
python3 temp_archive/dependency_mapper.py --app <MS_NAME>
```

**Modern Alternatives:**
- Use `enhanced_argocd.py dashboard` for comprehensive reporting
- Use `enhanced_argocd.py inspect` for deep resource analysis
- Use `enhanced_argocd.py status` for individual application checks

## 🎯 Watchlist Management

### The Problem: Manual JSON Editing
Previously, you had to manually create JSON files like this:
```json
[
  {"name": "app1", "namespace": "prod"},
  {"name": "app2", "namespace": "prod"}
]
```

### The Solution: Automatic Generation
Now you can create watchlists automatically in multiple ways!

### 🚀 **Quick Start: Auto-Generate Watchlists**

```bash
# 1. Generate all apps in a namespace (found 643 apps in your namespace!)
python3 enhanced_argocd.py watchlist --auto --namespace <namesapce>

# 2. Create common preset watchlists
python3 enhanced_argocd.py watchlist --presets
# Creates: billing (43 apps), critical (6 apps), out-of-sync (1 app)

# 3. Use the presets immediately
python3 enhanced_argocd.py dashboard --watchlist watchlist_billing.json
python3 enhanced_argocd.py watch --watchlist watchlist_critical.json --interval 30
```

### 🛠️ **Advanced Watchlist Creation**

#### Interactive Builder
```bash
# Guided menu system - no JSON editing needed
python3 enhanced_argocd.py watchlist --interactive

# Or use the standalone tool
python3 watchlist_manager.py
```

#### Filter-Based Generation
```bash
# Apps with specific name patterns
python3 enhanced_argocd.py watchlist --auto --filter "name_pattern:billing,payment,invoice"

# Apps with health issues
python3 enhanced_argocd.py watchlist --auto --filter "health_status:Degraded,Unknown"

# Combine filters
python3 enhanced_argocd.py watchlist --auto --namespace production --filter "name_pattern:api"
```

### 📋 **Preset Watchlists Explained**

| Preset | File | Description | Your Results |
|--------|------|-------------|--------------|
| Billing | `watchlist_billing.json` | Apps with billing/payment/invoice in name | 43 applications |
| Critical | `watchlist_critical.json` | Apps with health issues (Degraded/Unknown) | 6 applications |
| Out of Sync | `watchlist_out_of_sync.json` | Apps not synced with Git | 1 application |
| Production | `watchlist_production.json` | Apps in production namespaces | 0 applications |
| Staging | `watchlist_staging.json` | Apps in staging namespaces | 0 applications |
| Development | `watchlist_development.json` | Apps in development namespaces | 0 applications |

### 🎨 **Real-World Watchlist Examples**

#### Team-Specific Monitoring
```bash
# Create billing team watchlist
python3 enhanced_argocd.py watchlist --auto --filter "name_pattern:billing,account,customer"
python3 enhanced_argocd.py dashboard --watchlist watchlist.json

# Create API team watchlist  
python3 enhanced_argocd.py watchlist --auto --filter "name_pattern:api,gateway,service"
```

#### Environment-Specific Monitoring
```bash
# Monitor all apps in your main namespace
python3 enhanced_argocd.py watchlist --auto --namespace <namesapce>
python3 enhanced_argocd.py watch --interval 60

# Monitor only critical production apps
python3 enhanced_argocd.py watchlist --auto --namespace production --filter "health_status:Healthy,Progressing"
```

#### Issue-Focused Monitoring
```bash
# Monitor only problematic applications
python3 enhanced_argocd.py watchlist --presets
python3 enhanced_argocd.py watch --watchlist watchlist_critical.json --interval 15

# Monitor applications needing sync
python3 enhanced_argocd.py dashboard --watchlist watchlist_out_of_sync.json
```

### 🔧 **Watchlist Management Commands**

| Command | Purpose | Example |
|---------|---------|---------|
| `--auto` | Auto-generate from all apps | `python3 enhanced_argocd.py watchlist --auto` |
| `--presets` | Create common presets | `python3 enhanced_argocd.py watchlist --presets` |
| `--interactive` | Guided menu builder | `python3 enhanced_argocd.py watchlist --interactive` |
| `--filter` | Apply specific filters | `--filter "name_pattern:billing,payment"` |
| `--namespace` | Filter by namespace | `--namespace <namesapce>` |

### 💡 **Pro Tips**

1. **Start with presets**: `python3 enhanced_argocd.py watchlist --presets` gives you instant useful watchlists
2. **Use namespace filtering**: Your `<namesapce>` namespace has 643 apps - filter to focus on what matters
3. **Combine with dashboard**: Generate watchlist, then immediately use it: `python3 enhanced_argocd.py dashboard`
4. **Regular updates**: Re-run auto-generation when new apps are deployed
5. **Team sharing**: Share preset watchlists across team members

## 🎯 Command Reference

### Enhanced ArgoCD Tool (`enhanced_argocd.py`)

| Command | Description | Example |
|---------|-------------|---------|
| `status` | Check individual application status | `python3 enhanced_argocd.py status my-app` |
| `dashboard` | Multi-application dashboard | `python3 enhanced_argocd.py dashboard` |
| `watch` | Continuous monitoring mode | `python3 enhanced_argocd.py watch --interval 60` |
| `history` | Show sync history | `python3 enhanced_argocd.py history my-app` |
| `rollback` | Interactive rollback menu | `python3 enhanced_argocd.py rollback my-app` |
| `inspect` | Deep resource inspection | `python3 enhanced_argocd.py inspect my-app` |
| `sync` | Trigger application sync | `python3 enhanced_argocd.py sync my-app --dry-run` |
| `watchlist` | Manage monitoring watchlists | `python3 enhanced_argocd.py watchlist --interactive` |

### Available Options

| Option | Short | Description | Example |
|--------|-------|-------------|---------|
| `--namespace` | `-n` | Application namespace | `--namespace production` |
| `--interval` | `-i` | Watch refresh interval | `--interval 45` |
| `--watchlist` | `-w` | Watchlist file path | `--watchlist apps.json` |
| `--revision` | `-r` | Specific git revision | `--revision abc123` |
| `--dry-run` | | Dry run mode | `--dry-run` |
| `--prune` | | Prune resources during sync | `--prune` |
| `--interactive` | | Interactive watchlist builder | `--interactive` |
| `--auto` | | Auto-generate watchlist | `--auto` |
| `--presets` | | Create preset watchlists | `--presets` |
| `--filter` | | Filter criteria for auto-generation | `--filter "name_pattern:billing"` |

## 🎨 Output Examples

### Status Check Output
```
🔍 ARGOCD APPLICATION STATUS CHECKER
======================================================================
🔐 Authenticating with ArgoCD...
✅ Successfully obtained JWT token
✅ Authentication successful
🔍 Testing ArgoCD permissions...
✅ Can access applications list (758 applications found)

📋 APPLICATION OVERVIEW
────────────────────────────────────────
Name                : <MS_NAME>
Namespace           : <namesapce>
Project             : <namespace>
Health Status       : 🟡 Progressing
Sync Status         : ✅ Synced
Repository          : ssh://git@MS_NAME:7999/...
Target Revision     : <namespace>
```

### Dashboard Output
```
🏥 ARGOCD HEALTH DASHBOARD
============================================================
⏰ Last Updated: 2025-09-12 21:38:13

📊 OVERVIEW (3 applications)
──────────────────────────────
🟢 Healthy:     2
🟡 Progressing: 1
🔴 Degraded:    0
⚪ Unknown:     0
🔄 Out of Sync: 0

📋 APPLICATION STATUS
+-------------------------------+---------------------+-------------+-----------+---------------------+
| Application                   | Namespace           | Health      | Sync      | Last Sync           |
+===============================+=====================+=============+===========+=====================+
| 🟡 <MS_NAME>  | <namesapce> | Progressing | ✅ Synced | 2025-08-29T11:10:49 |
| 🟢 <MS_NAME>>     | <namesapce> | Healthy     | ✅ Synced | 2025-08-12T10:03:42 |
| 🟢 <MS_NAME>> | <namesapce> | Healthy     | ✅ Synced | 2025-08-12T10:07:03 |
+-------------------------------+---------------------+-------------+-----------+---------------------+
```

## 🔧 Troubleshooting

### Common Issues

#### Authentication Errors
```bash
❌ Authentication failed - HTTP 401: Unauthorized
```
**Solution:** Check your username/password in the `.env` file

#### Permission Errors
```bash
❌ Permission test failed - HTTP 403: Forbidden
```
**Solution:** Contact your ArgoCD administrator for proper RBAC permissions

#### Application Not Found
```bash
❌ No similar applications found
```
**Solution:** 
- Check application name spelling
- Verify namespace (use `--namespace` option)
- Ensure you have access to the application

### RBAC Considerations

This tool is designed to work with various RBAC permission levels:
- ✅ **Optimal**: `applications.list` + individual `applications.get` with namespace parameter
- ✅ **Fallback**: `applications.list` permission only (uses cached application data)
- ✅ **Smart API Access**: Uses query parameter format for direct access when possible
- ✅ **Real History Access**: Leverages `status.history` field for complete deployment timeline

### Technical Implementation Notes

**API Access Strategy:**
1. **Primary**: Direct API access using `?appNamespace=namespace` query parameter
2. **Fallback**: Cached application list search when direct access fails
3. **History**: Real `status.history` field provides actual deployment chronology

**Working API Format:**
```
GET /api/v1/applications/{app_name}?appNamespace={namespace}
```
This format provides access to the complete application object including the `status.history` array with real deployment data.

## 📁 File Structure

```
ArgoCD/
├── enhanced_argocd.py          # 🚀 Main CLI tool with enhanced dashboard integration
├── enhanced_dashboard.py       # 🏥 Advanced dashboard engine with filtering & reporting
├── app_status_checker.py       # 📋 Individual application status checker with hybrid API

├── sync_manager.py             # 🔄 Sync and rollback management with real history
├── resource_inspector.py       # 🔧 Deep resource inspection and troubleshooting
├── watchlist_manager.py        # 📝 Standalone watchlist management tool
├── temp_archive/               # 📁 Archived legacy tools
│   ├── app_comparator.py       # 🔍 Application comparison tools (archived)
│   ├── dependency_mapper.py    # 🗺️ Dependency analysis and mapping (archived)
│   ├── dependency_visualizer.py # 📈 Dependency visualization (archived)
│   ├── argocd_checker.py       # 📊 Original health checker with reports (archived)
│   └── health_dashboard.py     # � Legacy dashboard (archived)
├── watchlist.json             # 📄 Main application watchlist
├── watchlist_*.json           # 📄 Auto-generated preset watchlists
├── *_report.json              # 📄 Generated dashboard reports
├── *.csv                      # 📄 Generated CSV exports
├── .env                       # ⚙️ Environment configuration
├── README.md                  # 📖 Main documentation (this file)
├── README_Enhanced_Dashboard.md # 📖 Detailed enhanced dashboard guide
├── Enhanced_ArgoCD_CLI_Guide.md # 📖 Complete CLI usage guide
└── .env.example               # ⚙️ Environment template
```

## 📚 Complete Documentation

This README provides an overview. For detailed documentation:

- **[Enhanced_ArgoCD_CLI_Guide.md](Enhanced_ArgoCD_CLI_Guide.md)** - Complete CLI usage guide with all commands and examples
- **[README_Enhanced_Dashboard.md](README_Enhanced_Dashboard.md)** - Detailed enhanced dashboard documentation with advanced features

### 🎯 Key Tool Purposes

| Tool | Purpose | Best For |
|------|---------|----------|
| `enhanced_argocd.py dashboard` | 🏥 **Advanced Dashboard** | Production monitoring, filtering, reporting |
| `app_status_checker.py` | 📋 **Individual Status** | Deep dive into specific applications |
| `enhanced_argocd.py status` | 📊 **CLI Status Check** | Quick individual app health check |
| `enhanced_argocd.py history` | 🔄 **Sync History** | Deployment timeline and rollback |
| `enhanced_argocd.py watchlist` | 📝 **Watchlist Management** | Legacy monitoring setup |

## 🚀 Quick Start Examples

### 🏥 Enhanced Dashboard (Recommended)

```bash
# 1. Interactive dashboard with filter builder
python3 enhanced_argocd.py dashboard --interactive

# 2. Quick health overview of all applications
python3 enhanced_argocd.py dashboard --summary-only

# 3. Find and report unhealthy applications
python3 enhanced_argocd.py dashboard --health "Degraded,Unknown" --save-health-reports

# 4. Monitor specific namespaces with real-time updates
python3 enhanced_argocd.py dashboard --namespaces "production,staging" --watch-dashboard 30

# 5. Comprehensive environment analysis
python3 enhanced_argocd.py dashboard --save-json environment_report.json --save-csv apps.csv
```

### 📊 Individual Application Analysis

```bash
# 1. Deep dive into specific application
python3 enhanced_argocd.py status <MS_NAME> --namespace <namesapce>

# 2. Alternative detailed status check
python3 app_status_checker.py <MS_NAME> --namespace <namesapce>

# 3. View sync history and rollback options
python3 enhanced_argocd.py history <MS_NAME> --namespace <namesapce>
```

### 📝 Legacy Watchlist Approach

```bash
# 1. Auto-generate and monitor applications by namespace
python3 enhanced_argocd.py watchlist --auto --namespace <namesapce>
python3 enhanced_argocd.py dashboard

# 2. Create and monitor preset watchlists
python3 enhanced_argocd.py watchlist --presets
python3 enhanced_argocd.py dashboard --watchlist watchlist_billing.json

# 4. Interactive watchlist creation
python3 watchlist_manager.py

# 5. Continuous monitoring with auto-generated watchlist
python3 enhanced_argocd.py watch --interval 60

# 6. View sync history
python3 enhanced_argocd.py history <MS_NAME>

# 7. Deep resource inspection  
python3 enhanced_argocd.py inspect <MS_NAME> --namespace <namesapce>

# 8. Filter and monitor specific application types
python3 enhanced_argocd.py watchlist --auto --filter "name_pattern:billing,payment"
python3 enhanced_argocd.py dashboard --watchlist watchlist.json
```

### Watchlist Management Workflows

```bash
# Workflow 1: Team-specific monitoring
python3 enhanced_argocd.py watchlist --auto --filter "name_pattern:team-alpha"
python3 enhanced_argocd.py watch --watchlist watchlist.json --interval 30

# Workflow 2: Environment-specific monitoring  
python3 enhanced_argocd.py watchlist --auto --namespace production
python3 enhanced_argocd.py dashboard --watchlist watchlist.json

# Workflow 3: Health-focused monitoring
python3 enhanced_argocd.py watchlist --presets
python3 enhanced_argocd.py watch --watchlist watchlist_critical.json --interval 15

# Workflow 4: Custom interactive setup
python3 enhanced_argocd.py watchlist --interactive
# Follow prompts to build custom watchlist
python3 enhanced_argocd.py dashboard
```

## 🤝 Contributing

Feel free to enhance the tools with additional features:
- Add new monitoring capabilities
- Improve RBAC compatibility
- Add integration with other tools
- Enhance visualization features

## 📜 License

This project is provided as-is for internal use. Modify and distribute according to your organization's policies.

## 🆘 Support

For issues or questions:
1. Check the troubleshooting section
2. Verify your environment configuration
3. Ensure proper ArgoCD permissions
4. Review the ArgoCD API documentation

---

**Happy ArgoCD Monitoring! 🎉**

The script creates a `reports/` directory with timestamped files:

- `application_summary_YYYYMMDD_HHMMSS.json` - Complete app details in JSON
- `health_report_YYYYMMDD_HHMMSS.txt` - Human-readable health report
- `sync_status_YYYYMMDD_HHMMSS.csv` - CSV format for spreadsheet analysis

## Example Output

```
🚀 Starting ArgoCD Checker...
Created directory: reports
✅ Successfully authenticated with ArgoCD
📊 Found 25 applications

📁 Reports saved:
  - Application Summary: reports/application_summary_20240907_143022.json
  - Health Report: reports/health_report_20240907_143022.txt
  - Sync Status: reports/sync_status_20240907_143022.csv
```

## Security Notes

- SSL verification is disabled for demo purposes
- Store credentials securely (use environment variables)
- Consider using service accounts for production use

## Troubleshooting

- Ensure ArgoCD server is accessible
- Check credentials are correct
- Verify network connectivity
- Check ArgoCD API permissions
