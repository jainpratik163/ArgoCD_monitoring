#!/usr/bin/env python3
"""
ArgoCD Live Monitoring Dashboard - Test Implementation
Real-time terminal UI for monitoring ArgoCD applications
Similar to htop but for ArgoCD apps
"""

import os
import sys
import time
import json
import curses
import threading
from datetime import datetime, timedelta
from collections import defaultdict, deque
import requests
from dotenv import load_dotenv

# Add current directory to path
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

# Load environment variables
load_dotenv()

# Import our existing modules
from app_status_checker import ApplicationStatusChecker

class LiveMonitor:
    def __init__(self, target_namespace=None):
        self.checker = ApplicationStatusChecker()
        self.running = True
        self.apps_data = {}
        self.apps_history = defaultdict(lambda: deque(maxlen=60))  # 60 data points
        self.last_update = None
        self.refresh_interval = 5  # seconds
        self.sort_by = 'health'  # health, name, namespace, sync
        self.filter_mode = 'all'  # all, healthy, degraded, progressing
        self.selected_row = 0
        self.scroll_offset = 0
        self.show_help = False
        self.search_mode = False
        self.search_term = ""
        self.show_changes_only = False
        self.last_status_snapshot = {}  # Track status changes
        self.recent_changes = []  # Store recent changes with timestamps
        self.target_namespace = target_namespace  # Namespace filter
        
        # Color pairs (will be initialized in curses)
        self.colors = {}
        
        # Statistics
        self.stats = {
            'total': 0,
            'healthy': 0,
            'degraded': 0,
            'progressing': 0,
            'unknown': 0,
            'synced': 0,
            'out_of_sync': 0
        }

    def authenticate(self):
        """Authenticate with ArgoCD"""
        try:
            # Get token
            self.checker.token = self.checker.get_token()
            if not self.checker.token:
                return False
            
            # Test permissions
            print("🔍 Testing ArgoCD permissions...")
            success = self.checker.test_permissions()
            if not success:
                return False
            
            return True
        except Exception as e:
            print(f"Authentication failed: {e}")
            return False

    def fetch_applications_data(self):
        """Fetch applications data in background thread"""
        while self.running:
            try:
                # Get all applications
                if self.checker.cached_applications:
                    apps = self.checker.cached_applications
                else:
                    # Force refresh if needed
                    self.checker.test_permissions()
                    apps = self.checker.cached_applications
                
                if apps:
                    new_apps_data = {}
                    new_stats = {
                        'total': 0,
                        'healthy': 0,
                        'degraded': 0,
                        'progressing': 0,
                        'unknown': 0,
                        'synced': 0,
                        'out_of_sync': 0
                    }
                    
                    for app in apps:
                        app_name = app['metadata']['name']
                        namespace = app['metadata'].get('namespace', 'default')
                        
                        # Apply namespace filter if specified
                        if self.target_namespace and namespace != self.target_namespace:
                            continue
                        
                        # Extract key information
                        health_status = app.get('status', {}).get('health', {}).get('status', 'Unknown')
                        sync_status = app.get('status', {}).get('sync', {}).get('status', 'Unknown')
                        
                        # Extract detailed health and sync information
                        health_info = app.get('status', {}).get('health', {})
                        sync_info = app.get('status', {}).get('sync', {})
                        
                        app_data = {
                            'name': app_name,
                            'namespace': namespace,
                            'health': health_status,
                            'sync': sync_status,
                            'last_sync': app.get('status', {}).get('operationState', {}).get('finishedAt', ''),
                            'repo': app.get('spec', {}).get('source', {}).get('repoURL', ''),
                            'path': app.get('spec', {}).get('source', {}).get('path', ''),
                            'target_revision': app.get('spec', {}).get('source', {}).get('targetRevision', ''),
                            'timestamp': datetime.now(),
                            # Health details
                            'healthMessage': health_info.get('message', ''),
                            # Sync details  
                            'syncMessage': sync_info.get('message', ''),
                            'syncRevision': sync_info.get('revision', ''),
                            # Conditions for detailed error info
                            'conditions': app.get('status', {}).get('conditions', []),
                            # Resources for detailed component status
                            'resources': app.get('status', {}).get('resources', [])
                        }
                        
                        new_apps_data[f"{namespace}/{app_name}"] = app_data
                        
                        # Update statistics
                        new_stats['total'] += 1
                        if health_status == 'Healthy':
                            new_stats['healthy'] += 1
                        elif health_status == 'Degraded':
                            new_stats['degraded'] += 1
                        elif health_status == 'Progressing':
                            new_stats['progressing'] += 1
                        else:
                            new_stats['unknown'] += 1
                            
                        if sync_status == 'Synced':
                            new_stats['synced'] += 1
                        else:
                            new_stats['out_of_sync'] += 1
                        
                        # Store history
                        key = f"{namespace}/{app_name}"
                        self.apps_history[key].append({
                            'timestamp': datetime.now(),
                            'health': health_status,
                            'sync': sync_status
                        })
                    
                    self.apps_data = new_apps_data
                    self.stats = new_stats
                    self.last_update = datetime.now()
                    
                    # Detect changes after updating data
                    self.detect_status_changes()
                
            except Exception as e:
                # Log error but continue
                pass
            
            # Wait for next refresh
            time.sleep(self.refresh_interval)
    
    def init_colors(self):
        """Initialize color pairs for curses"""
        curses.start_color()
        curses.use_default_colors()
        
        # Define color pairs
        curses.init_pair(1, curses.COLOR_GREEN, -1)    # Healthy
        curses.init_pair(2, curses.COLOR_RED, -1)      # Degraded
        curses.init_pair(3, curses.COLOR_YELLOW, -1)   # Progressing
        curses.init_pair(4, curses.COLOR_BLUE, -1)     # Info
        curses.init_pair(5, curses.COLOR_MAGENTA, -1)  # Headers
        curses.init_pair(6, curses.COLOR_CYAN, -1)     # Stats
        curses.init_pair(7, curses.COLOR_WHITE, curses.COLOR_BLUE)  # Selected
        
        self.colors = {
            'healthy': curses.color_pair(1),
            'degraded': curses.color_pair(2),
            'progressing': curses.color_pair(3),
            'info': curses.color_pair(4),
            'header': curses.color_pair(5),
            'stats': curses.color_pair(6),
            'selected': curses.color_pair(7)
        }

    def detect_status_changes(self):
        """Detect applications that have changed status"""
        current_snapshot = {}
        now = datetime.now()
        
        for key, app in self.apps_data.items():
            current_status = f"{app['health']}:{app['sync']}"
            current_snapshot[key] = current_status
            
            if key in self.last_status_snapshot:
                if self.last_status_snapshot[key] != current_status:
                    # Add to recent changes list
                    change_info = {
                        'app_key': key,
                        'app_name': app['name'],
                        'app_namespace': app['namespace'],
                        'old_status': self.last_status_snapshot[key],
                        'new_status': current_status,
                        'change_time': now
                    }
                    self.recent_changes.append(change_info)
        
        # Clean up old changes (older than 10 minutes)
        cutoff_time = now - timedelta(minutes=10)
        self.recent_changes = [change for change in self.recent_changes 
                              if change['change_time'] > cutoff_time]
        
        self.last_status_snapshot = current_snapshot
        return self.recent_changes

    def get_recent_changed_apps(self):
        """Get list of recently changed application keys"""
        # Get changes from last 5 minutes
        cutoff_time = datetime.now() - timedelta(minutes=5)
        recent_app_keys = set()
        
        for change in self.recent_changes:
            if change['change_time'] > cutoff_time:
                recent_app_keys.add(change['app_key'])
        
        return recent_app_keys

    def get_filtered_apps(self):
        """Get filtered and sorted applications"""
        apps = list(self.apps_data.values())
        
        # Apply search filter first
        if self.search_term:
            search_lower = self.search_term.lower()
            apps = [app for app in apps if 
                   search_lower in app['name'].lower() or 
                   search_lower in app['namespace'].lower()]
        
        # Apply status filter
        if self.filter_mode == 'healthy':
            apps = [app for app in apps if app['health'] == 'Healthy']
        elif self.filter_mode == 'degraded':
            apps = [app for app in apps if app['health'] == 'Degraded']
        elif self.filter_mode == 'progressing':
            apps = [app for app in apps if app['health'] == 'Progressing']
        elif self.filter_mode == 'out_of_sync':
            apps = [app for app in apps if app['sync'] != 'Synced']
        elif self.filter_mode == 'recent_changes':
            # Show apps that changed in the last 5 minutes
            recent_app_keys = self.get_recent_changed_apps()
            apps = [app for app in apps if f"{app['namespace']}/{app['name']}" in recent_app_keys]
        
        # Sort applications
        if self.sort_by == 'name':
            apps.sort(key=lambda x: x['name'])
        elif self.sort_by == 'namespace':
            apps.sort(key=lambda x: (x['namespace'], x['name']))
        elif self.sort_by == 'health':
            health_order = {'Degraded': 0, 'Progressing': 1, 'Unknown': 2, 'Healthy': 3}
            apps.sort(key=lambda x: (health_order.get(x['health'], 4), x['name']))
        elif self.sort_by == 'sync':
            sync_order = {'OutOfSync': 0, 'Unknown': 1, 'Synced': 2}
            apps.sort(key=lambda x: (sync_order.get(x['sync'], 3), x['name']))
        
        return apps

    def draw_header(self, stdscr):
        """Draw the header with title and stats"""
        height, width = stdscr.getmaxyx()
        
        # Title
        title = "ArgoCD Live Monitor"
        stdscr.addstr(0, (width - len(title)) // 2, title, 
                     self.colors['header'] | curses.A_BOLD)
        
        # Stats line with namespace info
        if self.last_update:
            update_str = f"Last Update: {self.last_update.strftime('%H:%M:%S')}"
        else:
            update_str = "Initializing..."
        
        # Add namespace info to update string
        if self.target_namespace:
            update_str += f" | 🎯 Namespace: {self.target_namespace}"
        else:
            update_str += " | 🌐 All Namespaces"
            
        stats_str = (f"Total: {self.stats['total']} | "
                    f"🟢 Healthy: {self.stats['healthy']} | "
                    f"🔴 Degraded: {self.stats['degraded']} | "
                    f"🟡 Progressing: {self.stats['progressing']} | "
                    f"⚪ Unknown: {self.stats['unknown']}")
        
        stdscr.addstr(1, 2, update_str, self.colors['info'])
        stdscr.addstr(2, 2, stats_str, self.colors['stats'])
        
        # Filter shortcuts line
        filter_shortcuts = "🎯 FILTERS: 1-All | 2-Healthy | 3-Degraded | 4-Progressing | 5-OutOfSync | 6-Recent | 🔧 t-Troubleshoot"
        stdscr.addstr(3, 2, filter_shortcuts, self.colors['header'])
        
        # Filter and sort info
        filter_str = f"Active: {self.filter_mode} | Sort: {self.sort_by} | Refresh: {self.refresh_interval}s"
        if self.search_term:
            filter_str += f" | Search: '{self.search_term}'"
        if self.search_mode:
            filter_str += " | [SEARCH MODE - Type to search, ESC to exit]"
        stdscr.addstr(4, 2, filter_str, self.colors['info'] if not self.search_mode else self.colors['progressing'])

    def draw_column_headers(self, stdscr, start_row):
        """Draw column headers"""
        headers = f"{'Name':<25} {'Namespace':<20} {'Health':<12} {'Sync':<12} {'Last Sync':<20}"
        stdscr.addstr(start_row, 2, headers, self.colors['header'] | curses.A_BOLD)
        stdscr.addstr(start_row + 1, 2, "─" * (len(headers)), self.colors['header'])

    def draw_applications(self, stdscr, start_row):
        """Draw the applications list"""
        height, width = stdscr.getmaxyx()
        apps = self.get_filtered_apps()
        
        # Calculate available space, accounting for help display
        if self.show_help:
            help_lines_count = 10  # Number of help lines
            bottom_space = help_lines_count + 2  # Help + some padding
        else:
            bottom_space = 3  # Just the normal help line
        
        visible_rows = height - start_row - bottom_space
        
        for i, app in enumerate(apps[self.scroll_offset:self.scroll_offset + visible_rows]):
            row = start_row + 2 + i
            if row >= height - bottom_space:
                break
                
            # Determine colors based on health
            if app['health'] == 'Healthy':
                color = self.colors['healthy']
                health_icon = "🟢"
            elif app['health'] == 'Degraded':
                color = self.colors['degraded']
                health_icon = "🔴"
            elif app['health'] == 'Progressing':
                color = self.colors['progressing']
                health_icon = "🟡"
            else:
                color = self.colors['info']
                health_icon = "⚪"
            
            # Sync status icon
            sync_icon = "✅" if app['sync'] == 'Synced' else "🔄"
            
            # Check if this app recently changed (add indicator)
            app_key = f"{app['namespace']}/{app['name']}"
            recent_app_keys = self.get_recent_changed_apps()
            is_recent_change = app_key in recent_app_keys
            change_indicator = "🆕" if is_recent_change else "  "
            
            # Format last sync time
            last_sync = app['last_sync']
            if last_sync:
                try:
                    sync_time = datetime.fromisoformat(last_sync.replace('Z', '+00:00'))
                    last_sync_str = sync_time.strftime('%m-%d %H:%M')
                except:
                    last_sync_str = "Invalid"
            else:
                last_sync_str = "Never"
            
            # Create the line with change indicator
            line = (f"{change_indicator}{app['name'][:22]:<23} "
                   f"{app['namespace'][:19]:<20} "
                   f"{health_icon} {app['health'][:9]:<10} "
                   f"{sync_icon} {app['sync'][:9]:<10} "
                   f"{last_sync_str:<20}")
            
            # Highlight selected row
            actual_row = self.scroll_offset + i
            if actual_row == self.selected_row:
                stdscr.addstr(row, 2, line, self.colors['selected'])
            else:
                stdscr.addstr(row, 2, line, color)

    def draw_help(self, stdscr):
        """Draw help information at the bottom"""
        height, width = stdscr.getmaxyx()
        
        if self.show_help:
            help_lines = [
                "🎮 CONTROLS:",
                "↑/↓ - Navigate | Enter - Details | / - Search | ESC - Exit search/back to all",
                "f - Cycle filters | c - Toggle recent changes | s - Sort | r - Refresh interval",
                "e - Export CSV | j - Export JSON | t - Troubleshoot selected | h - Toggle help | q - Quit",
                "",
                "🔄 NAVIGATION: f = cycle all filters, c = toggle changes, ESC = back to all",
                "🔍 SEARCH: Type '/' then search term, ESC to clear", 
                "🔧 TROUBLESHOOTING: t = Quick troubleshoot, Enter = Detailed view with recommendations",
                "📊 FEATURES: Real-time updates, Change tracking, Export, Health diagnostics",
                f"� SCOPE: {f'Namespace: {self.target_namespace}' if self.target_namespace else 'All Namespaces'} | 🆕 = Recently changed status"
            ]
            
            # Draw help at the bottom, starting from the last lines
            start_row = max(height - len(help_lines) - 1, 9)  # Ensure it doesn't overlap with apps
            for i, line in enumerate(help_lines):
                row = start_row + i
                if row < height - 1:  # Leave space for border
                    stdscr.addstr(row, 2, line, self.colors['info'])
        else:
            help_str = "Press 'h' for help | 'q' to quit | ↑/↓ to navigate"
            stdscr.addstr(height - 2, 2, help_str, self.colors['info'])

    def get_detailed_app_info(self, app_name, namespace):
        """Get detailed application information from ArgoCD API"""
        try:
            # Try to get fresh detailed info
            detailed_app = self.checker.get_application_details(app_name, namespace)
            if detailed_app:
                return detailed_app
        except Exception as e:
            # Fall back to cached data if detailed fetch fails
            pass
        return None
    
    def get_health_recommendations(self, app_data):
        """Get comprehensive troubleshooting recommendations based on app health and sync status"""
        recommendations = []
        health = app_data.get('health', 'Unknown')
        sync_status = app_data.get('sync', 'Unknown')
        namespace = app_data.get('namespace', 'default')
        app_name = app_data.get('name', 'unknown')
        
        # Health-based recommendations
        if health == 'Degraded':
            recommendations.extend([
                "🚨 APPLICATION HEALTH IS DEGRADED - IMMEDIATE ACTION REQUIRED",
                "",
                "📋 STEP 1: Check Application Status",
                f"   kubectl get app {app_name} -n {namespace}",
                f"   argocd app get {app_name}",
                "",
                "📋 STEP 2: Investigate Pod Issues",
                f"   kubectl get pods -n {namespace} -l app.kubernetes.io/instance={app_name}",
                f"   kubectl describe pods -n {namespace} -l app.kubernetes.io/instance={app_name}",
                f"   kubectl logs -n {namespace} -l app.kubernetes.io/instance={app_name} --tail=100",
                "",
                "📋 STEP 3: Check Resource Events", 
                f"   kubectl get events -n {namespace} --sort-by='.lastTimestamp'",
                f"   kubectl get events -n {namespace} --field-selector involvedObject.name={app_name}",
                "",
                "📋 STEP 4: Common Solutions",
                "   • Resource limits exceeded: Check CPU/Memory requests vs limits",
                "   • Image pull errors: Verify image exists and registry access",
                "   • ConfigMap/Secret missing: Check dependencies",
                "   • Service account issues: Verify RBAC permissions",
                "   • Network policies: Check ingress/egress rules",
                "",
                "📋 STEP 5: ArgoCD Specific Checks",
                f"   argocd app sync {app_name}  # Force sync",
                f"   argocd app refresh {app_name}  # Refresh from Git",
                f"   argocd app diff {app_name}  # Check configuration drift"
            ])
            
        elif health == 'Progressing':
            recommendations.extend([
                "⏳ APPLICATION IS PROGRESSING - DEPLOYMENT IN PROGRESS",
                "",
                "📋 MONITORING DEPLOYMENT",
                f"   kubectl get pods -n {namespace} -l app.kubernetes.io/instance={app_name} -w",
                f"   kubectl rollout status deployment -n {namespace}",
                "",
                "📋 IF DEPLOYMENT TAKES TOO LONG:",
                f"   kubectl describe deployment -n {namespace}",
                f"   kubectl get replicasets -n {namespace}",
                f"   kubectl logs -n {namespace} -l app.kubernetes.io/instance={app_name} -f",
                "",
                "📋 TROUBLESHOOTING STUCK DEPLOYMENTS:",
                "   • Check if new pods are being created",
                "   • Verify resource quotas are not exceeded", 
                "   • Check for node capacity issues",
                "   • Review readiness/liveness probe failures",
                "",
                "📋 ROLLBACK IF NEEDED:",
                f"   kubectl rollout undo deployment -n {namespace}",
                f"   argocd app rollback {app_name}"
            ])
            
        elif health == 'Healthy':
            if sync_status == 'OutOfSync':
                recommendations.extend([
                    "⚠️ APP IS HEALTHY BUT OUT OF SYNC",
                    "",
                    "📋 SYNC ANALYSIS:",
                    f"   argocd app diff {app_name}  # See what's different",
                    f"   argocd app sync {app_name}  # Apply changes",
                    "",
                    "📋 COMMON OUT-OF-SYNC CAUSES:",
                    "   • Manual kubectl changes made to cluster",
                    "   • Drift from desired state in Git",
                    "   • Failed previous sync operation",
                    "   • Namespace or cluster-level changes"
                ])
            else:
                recommendations.extend([
                    "✅ APPLICATION IS HEALTHY AND IN SYNC",
                    "",
                    "📋 MAINTENANCE RECOMMENDATIONS:",
                    "   • Monitor resource usage trends",
                    "   • Review logs for any warnings",
                    "   • Check for security updates",
                    "   • Validate backup strategies"
                ])
                
        elif health == 'Unknown':
            recommendations.extend([
                "❓ APPLICATION HEALTH IS UNKNOWN - INVESTIGATION NEEDED",
                "",
                "📋 STEP 1: Basic Connectivity",
                f"   kubectl get app {app_name} -n {namespace}",
                f"   kubectl get all -n {namespace} -l app.kubernetes.io/instance={app_name}",
                "",
                "📋 STEP 2: Check ArgoCD Controller",
                "   kubectl get pods -n argocd",
                "   kubectl logs -n argocd -l app.kubernetes.io/name=argocd-application-controller",
                "",
                "📋 STEP 3: Investigate Resource Issues",
                f"   kubectl describe app {app_name} -n {namespace}",
                "   • Check if resources exist in cluster",
                "   • Verify namespace exists",
                "   • Check RBAC permissions"
            ])
        
        # Sync-specific recommendations
        if sync_status == 'OutOfSync':
            recommendations.extend([
                "",
                "🔄 SYNC STATUS: OUT OF SYNC",
                "",
                "📋 IMMEDIATE ACTIONS:",
                f"   argocd app get {app_name} --refresh  # Get latest status",
                f"   argocd app diff {app_name}  # See differences", 
                f"   argocd app sync {app_name}  # Sync changes",
                "",
                "📋 ADVANCED SYNC OPTIONS:",
                f"   argocd app sync {app_name} --dry-run  # Preview changes",
                f"   argocd app sync {app_name} --prune    # Remove extra resources",
                f"   argocd app sync {app_name} --force    # Force sync",
                "",
                "📋 PREVENTION:",
                "   • Use ArgoCD for all changes (avoid kubectl apply)",
                "   • Implement proper GitOps workflow",
                "   • Set up sync policies (auto-sync, self-heal)"
            ])
        
        # Additional recommendations based on operation state
        if 'operationState' in app_data and app_data['operationState']:
            op_state = app_data['operationState']
            if isinstance(op_state, dict):
                op_phase = op_state.get('phase', '')
                if op_phase == 'Failed':
                    recommendations.extend([
                        "",
                        "❌ LAST OPERATION FAILED",
                        "",
                        "📋 FAILURE ANALYSIS:",
                        f"   argocd app get {app_name} --refresh",
                        "   • Check operation state message for details",
                        "   • Review ArgoCD application controller logs",
                        "   • Verify Git repository accessibility",
                        "   • Check target cluster connectivity"
                    ])
        
        # Resource-specific recommendations
        if 'resources' in app_data and app_data['resources']:
            failed_resources = []
            for resource in app_data['resources']:
                if resource.get('health', {}).get('status') == 'Degraded':
                    failed_resources.append(f"{resource.get('kind', 'Unknown')}/{resource.get('name', 'unknown')}")
            
            if failed_resources:
                recommendations.extend([
                    "",
                    f"🔧 FAILED RESOURCES ({len(failed_resources)}):",
                    ""
                ])
                for resource in failed_resources[:5]:  # Show top 5 failed resources
                    recommendations.append(f"   • {resource}")
                if len(failed_resources) > 5:
                    recommendations.append(f"   • ... and {len(failed_resources) - 5} more")
        
        # Add general troubleshooting footer
        if health in ['Degraded', 'Unknown'] or sync_status == 'OutOfSync':
            recommendations.extend([
                "",
                "🆘 NEED MORE HELP?",
                "   • Check ArgoCD UI for visual troubleshooting",
                "   • Review application logs in monitoring system",
                "   • Consult team runbooks and documentation",
                "   • Escalate to platform team if needed",
                "",
                "📞 ESCALATION CRITERIA:",
                "   • Application down > 15 minutes",
                "   • Critical business impact",
                "   • Security-related issues",
                "   • Multi-service outage"
            ])
        
        return recommendations
    
    def show_quick_troubleshoot(self, stdscr, app):
        """Show quick troubleshooting recommendations without full detail view"""
        height, width = stdscr.getmaxyx()
        
        # Clear screen
        stdscr.clear()
        
        # Title
        title = f"🔧 QUICK TROUBLESHOOT: {app['namespace']}/{app['name']}"
        stdscr.addstr(2, 2, title, self.colors['header'])
        
        # Current status
        health_color = self.colors['healthy'] if app['health'] == 'Healthy' else (
            self.colors['degraded'] if app['health'] == 'Degraded' else self.colors['progressing'])
        
        status_line = f"Health: {app['health']} | Sync: {app['sync']} | Updated: {app.get('last_sync', 'Unknown')}"
        stdscr.addstr(4, 2, status_line, health_color)
        
        # Quick action commands
        row = 6
        if app['health'] == 'Degraded':
            quick_commands = [
                "🚨 IMMEDIATE ACTIONS FOR DEGRADED APP:",
                "",
                f"1. Check pods:     kubectl get pods -n {app['namespace']} -l app.kubernetes.io/instance={app['name']}",
                f"2. Check events:   kubectl get events -n {app['namespace']} --sort-by='.lastTimestamp'",
                f"3. Check logs:     kubectl logs -n {app['namespace']} -l app.kubernetes.io/instance={app['name']} --tail=50",
                f"4. Force sync:     argocd app sync {app['name']}",
                f"5. Refresh app:    argocd app refresh {app['name']}",
                "",
                "COMMON FIXES:",
                "• Resource limits: Check if pods are OOMKilled or CPU throttled",
                "• Image issues: Verify image exists and registry access",
                "• Dependencies: Check if ConfigMaps/Secrets exist",
                "• Network: Verify service discovery and network policies"
            ]
        elif app['health'] == 'Progressing':
            quick_commands = [
                "⏳ MONITORING PROGRESSING DEPLOYMENT:",
                "",
                f"1. Watch deployment: kubectl get pods -n {app['namespace']} -l app.kubernetes.io/instance={app['name']} -w",
                f"2. Check rollout:    kubectl rollout status deployment -n {app['namespace']}",
                f"3. Check events:     kubectl get events -n {app['namespace']} --sort-by='.lastTimestamp'",
                "",
                "IF STUCK:",
                f"• Describe deployment: kubectl describe deployment -n {app['namespace']}",
                f"• Check resource quotas: kubectl describe quota -n {app['namespace']}",
                f"• Rollback if needed: kubectl rollout undo deployment -n {app['namespace']}"
            ]
        elif app['sync'] == 'OutOfSync':
            quick_commands = [
                "🔄 OUT OF SYNC - CONFIGURATION DRIFT DETECTED:",
                "",
                f"1. See differences: argocd app diff {app['name']}",
                f"2. Sync changes:   argocd app sync {app['name']}",
                f"3. Dry run first:  argocd app sync {app['name']} --dry-run",
                "",
                "SYNC OPTIONS:",
                f"• Force sync:      argocd app sync {app['name']} --force",
                f"• Prune resources: argocd app sync {app['name']} --prune",
                f"• Sync specific:   argocd app sync {app['name']} --resource=Service/{app['name']}"
            ]
        else:
            quick_commands = [
                "✅ APPLICATION APPEARS HEALTHY",
                "",
                "MAINTENANCE CHECKS:",
                f"• Monitor resources: kubectl top pods -n {app['namespace']}",
                f"• Check logs:       kubectl logs -n {app['namespace']} -l app.kubernetes.io/instance={app['name']} --tail=20",
                f"• Verify status:    argocd app get {app['name']}",
                "",
                "PREVENTIVE ACTIONS:",
                "• Review resource usage trends",
                "• Check for any warning events",
                "• Validate backup and monitoring coverage"
            ]
        
        # Display commands
        for i, cmd in enumerate(quick_commands):
            if row + i < height - 3:
                if cmd.startswith("🚨") or cmd.startswith("⏳") or cmd.startswith("🔄") or cmd.startswith("✅"):
                    stdscr.addstr(row + i, 2, cmd, self.colors['header'])
                elif cmd.startswith("•") or cmd.startswith("COMMON") or cmd.startswith("IF") or cmd.startswith("SYNC") or cmd.startswith("MAINTENANCE") or cmd.startswith("PREVENTIVE"):
                    stdscr.addstr(row + i, 2, cmd, self.colors['info'])
                elif any(cmd.startswith(str(n)) for n in range(1, 10)):
                    stdscr.addstr(row + i, 2, cmd, self.colors['progressing'])
                else:
                    stdscr.addstr(row + i, 2, cmd)
        
        # Footer instructions
        stdscr.addstr(height - 3, 2, "Press Enter for detailed view | Any other key to return to main view", self.colors['info'])
        stdscr.addstr(height - 2, 2, f"💡 Tip: Use 'argocd app logs {app['name']}' for real-time log streaming", self.colors['info'])
        
        # Refresh and wait for key
        stdscr.refresh()
        stdscr.nodelay(0)  # Blocking input
        key = stdscr.getch()
        
        # If Enter is pressed, show full detailed view
        if key == ord('\n') or key == curses.KEY_ENTER:
            self.show_app_details(stdscr, app)
        
        stdscr.nodelay(1)  # Back to non-blocking
        stdscr.clear()

    def show_app_details(self, stdscr, app):
        """Show detailed view of selected application with scrolling support"""
        height, width = stdscr.getmaxyx()
        scroll_offset = 0
        
        # Try to get more detailed information
        detailed_info = self.get_detailed_app_info(app['name'], app['namespace'])
        if detailed_info:
            # Use detailed info if available
            app_to_show = detailed_info
        else:
            # Use cached info
            app_to_show = app
        
        # Prepare all content lines for scrolling
        content_lines = self._prepare_detailed_content(app_to_show, width)
        max_scroll = max(0, len(content_lines) - (height - 4))  # Leave space for header and instructions
        
        # Set blocking input for detailed view
        stdscr.nodelay(0)
        
        while True:
            # Display content with scrolling
            self._display_scrollable_content(stdscr, content_lines, scroll_offset, height, width, app_to_show)
            
            # Handle user input
            try:
                key = stdscr.getch()
            except KeyboardInterrupt:
                break
            
            if key == ord('q') or key == 27:  # 'q' or ESC key
                break
            elif key == curses.KEY_UP and scroll_offset > 0:
                scroll_offset -= 1
            elif key == curses.KEY_DOWN and scroll_offset < max_scroll:
                scroll_offset += 1
            elif key == curses.KEY_PPAGE:  # Page Up
                scroll_offset = max(0, scroll_offset - (height - 4))
            elif key == curses.KEY_NPAGE:  # Page Down
                scroll_offset = min(max_scroll, scroll_offset + (height - 4))
            elif key == curses.KEY_HOME:  # Home key - go to top
                scroll_offset = 0
            elif key == curses.KEY_END:  # End key - go to bottom
                scroll_offset = max_scroll
        
        # Restore non-blocking input and clear screen
        stdscr.nodelay(1)
        stdscr.clear()
        stdscr.refresh()

    def _prepare_detailed_content(self, app_to_show, width):
        """Prepare all content lines for the detailed view"""
        lines = []
        
        # Basic Information
        lines.append("📱 BASIC INFORMATION")
        lines.append("=" * 30)
        basic_info = [
            ("Name", app_to_show['name']),
            ("Namespace", app_to_show['namespace']),
            ("Health Status", app_to_show.get('health', 'Unknown')),
            ("Sync Status", app_to_show.get('sync', 'Unknown')),
            ("Last Sync", app_to_show.get('lastSync', app_to_show.get('last_sync', 'N/A'))),
            ("Repository", app_to_show.get('repo', 'N/A')),
            ("Path", app_to_show.get('path', 'N/A')),
            ("Target Revision", app_to_show.get('targetRevision', app_to_show.get('target_revision', 'N/A'))),
        ]
        
        for label, value in basic_info:
            # Ensure clean values without embedded text
            clean_value = str(value).strip() if value else 'N/A'
            line = f"{label:20}: {clean_value}"
            if len(line) > width - 1:
                line = line[:width-4] + "..."
            lines.append(line)
        
        lines.append("")  # Empty line
        
        # Health Issues Section (for non-healthy apps)
        if app_to_show.get('health', 'Unknown') != 'Healthy':
            lines.append("🚨 HEALTH ISSUES")
            lines.append("=" * 30)
            
            # Show health message if available
            if 'healthMessage' in app_to_show and app_to_show['healthMessage'] and app_to_show['healthMessage'].strip():
                health_msg = f"❌ {app_to_show['healthMessage']}"
                # Split long health messages
                if len(health_msg) > width - 1:
                    words = health_msg.split()
                    current_line = ""
                    for word in words:
                        if len(current_line + " " + word) <= width - 1:
                            current_line += (" " if current_line else "") + word
                        else:
                            if current_line:
                                lines.append(current_line)
                            current_line = word
                    if current_line:
                        lines.append(current_line)
                else:
                    lines.append(health_msg)
            else:
                lines.append(f"⚠️ Application status: {app_to_show.get('health', 'Unknown')}")
            
            lines.append("")  # Empty line

        # Sync Issues Section (for out-of-sync apps)
        if app_to_show.get('sync', 'Unknown') != 'Synced':
            lines.append("🔄 SYNC ISSUES")
            lines.append("=" * 30)
            
            # Show sync message if available
            if 'syncMessage' in app_to_show and app_to_show['syncMessage']:
                sync_msg = f"⚠️ {app_to_show['syncMessage']}"
                if len(sync_msg) > width - 1:
                    sync_msg = sync_msg[:width-4] + "..."
                lines.append(sync_msg)
            else:
                lines.append(f"⚠️ Sync status: {app_to_show.get('sync', 'Unknown')}")
            
            lines.append("")  # Empty line

        # Resources section
        if 'resources' in app_to_show and app_to_show['resources']:
            lines.append("📦 RESOURCES")
            lines.append("=" * 30)
            
            # Resource summary
            resource_summary = {}
            unhealthy_resources = []
            progressing_resources = []
            
            for resource in app_to_show['resources']:
                kind = resource.get('kind', 'Unknown')
                resource_summary[kind] = resource_summary.get(kind, 0) + 1
                
                # Check resource health
                res_health = resource.get('health', {})
                if isinstance(res_health, dict):
                    health_status = res_health.get('status', 'Unknown')
                    health_message = res_health.get('message', '')
                else:
                    health_status = str(res_health) if res_health else 'Unknown'
                    health_message = ''
                
                if health_status == 'Degraded':
                    unhealthy_resources.append((resource, health_message))
                elif health_status == 'Progressing':
                    progressing_resources.append((resource, health_message))
            
            # Show resource summary
            lines.append(f"Total resources: {len(app_to_show['resources'])}")
            for kind, count in sorted(resource_summary.items()):
                lines.append(f"  • {kind}: {count}")
            
            lines.append("")
            
            # Show unhealthy resources
            if unhealthy_resources:
                lines.append("💥 Degraded Resources:")
                for resource, message in unhealthy_resources:
                    resource_text = f"  • {resource.get('kind', 'Unknown')}/{resource.get('name', 'Unknown')}"
                    if message:
                        resource_text += f": {message}"
                    lines.append(resource_text)
                lines.append("")
            
            # Show progressing resources
            if progressing_resources:
                lines.append("🔄 Progressing Resources:")
                for resource, message in progressing_resources:
                    resource_text = f"  • {resource.get('kind', 'Unknown')}/{resource.get('name', 'Unknown')}"
                    if message:
                        resource_text += f": {message}"
                    else:
                        resource_text += " (updating...)"
                    lines.append(resource_text)
                lines.append("")

        # Conditions section
        if 'conditions' in app_to_show and app_to_show['conditions']:
            lines.append("🔍 CONDITIONS & DETAILS")
            lines.append("=" * 30)
            for condition in app_to_show['conditions']:
                condition_status = condition.get('status', 'Unknown')
                condition_type = condition.get('type', 'Unknown')
                condition_msg = condition.get('message', 'No message')
                condition_reason = condition.get('reason', '')
                
                # Choose icon based on condition status
                if condition_status == 'False' or 'Error' in condition_type or 'Failed' in condition_type:
                    icon = "❌"
                elif condition_status == 'True':
                    icon = "✅"
                else:
                    icon = "⚠️"
                
                # Build condition text
                condition_text = f"{icon} {condition_type}"
                if condition_reason and condition_reason != condition_type:
                    condition_text += f" ({condition_reason})"
                condition_text += f": {condition_msg}"
                
                # Handle long condition messages
                if len(condition_text) > width - 1:
                    words = condition_text.split(' ', 3)  # Split into icon, type, reason, message
                    if len(words) >= 4:
                        header = ' '.join(words[:3])
                        message = words[3]
                        lines.append(header)
                        # Wrap long message
                        while message:
                            if len(message) <= width - 4:
                                lines.append(f"    {message}")
                                break
                            else:
                                lines.append(f"    {message[:width-4]}")
                                message = message[width-4:]
                    else:
                        lines.append(condition_text[:width-4] + "...")
                else:
                    lines.append(condition_text)
            lines.append("")

        # Operation state
        if 'operationState' in app_to_show and app_to_show['operationState']:
            lines.append("🔧 OPERATION STATE")
            lines.append("=" * 30)
            op_state = app_to_show['operationState']
            if isinstance(op_state, dict):
                op_phase = op_state.get('phase', 'Unknown')
                op_message = op_state.get('message', '')
                lines.append(f"Phase: {op_phase}")
                if op_message:
                    lines.append(f"Message: {op_message}")
            lines.append("")

        # Add troubleshooting recommendations for unhealthy apps
        if app_to_show.get('health', 'Unknown') != 'Healthy':
            recommendations = self.get_health_recommendations(app_to_show)
            if recommendations:
                lines.append("💡 TROUBLESHOOTING RECOMMENDATIONS")
                lines.append("=" * 30)
                for rec in recommendations:
                    lines.append(f"• {rec}")
                lines.append("")
        
        return lines
    
    def _display_scrollable_content(self, stdscr, content_lines, scroll_offset, height, width, app_to_show):
        """Display the scrollable content"""
        # Ensure screen is completely cleared
        stdscr.clear()
        stdscr.erase()
        
        # Header
        header = f"Application Details: {app_to_show['name']} ({app_to_show['namespace']})"
        if len(header) > width - 1:
            header = header[:width-4] + "..."
        
        try:
            stdscr.addstr(0, 0, header, curses.A_BOLD | self.colors['header'])
            stdscr.addstr(1, 0, "=" * min(len(header), width-1), self.colors['header'])
        except:
            pass
        
        # Content area (leave space for header and instructions)
        content_height = height - 4
        visible_lines = content_lines[scroll_offset:scroll_offset + content_height]
        
        for i, line in enumerate(visible_lines):
            try:
                y_pos = i + 2
                if y_pos >= height - 2:
                    break
                
                # Ensure line fits in terminal width
                display_line = line[:width-1] if len(line) >= width else line
                
                # Clear the entire line first to prevent text overlap
                stdscr.move(y_pos, 0)
                stdscr.clrtoeol()
                
                # Apply colors based on content
                color = curses.A_NORMAL
                if display_line.startswith('📱') or display_line.startswith('🚨') or display_line.startswith('🔄') or display_line.startswith('📦') or display_line.startswith('🔍') or display_line.startswith('🔧') or display_line.startswith('💡'):
                    color = self.colors['header']
                elif 'Healthy' in display_line or '✅' in display_line:
                    color = self.colors['healthy']
                elif 'Degraded' in display_line or 'OutOfSync' in display_line or '❌' in display_line or '💥' in display_line:
                    color = self.colors['degraded']
                elif 'Progressing' in display_line or '⚠️' in display_line or '🔄' in display_line:
                    color = self.colors['progressing']
                elif display_line.startswith('='):
                    color = self.colors['header']
                
                stdscr.addstr(y_pos, 0, display_line, color)
            except curses.error:
                # Skip lines that can't be displayed
                continue
        
        # Clear remaining lines in content area to prevent old content showing
        for y in range(len(visible_lines) + 2, height - 2):
            try:
                stdscr.move(y, 0)
                stdscr.clrtoeol()
            except:
                pass
        
        # Scroll indicators and instructions
        total_lines = len(content_lines)
        if total_lines > content_height:
            scroll_info = f"Lines {scroll_offset + 1}-{min(scroll_offset + content_height, total_lines)} of {total_lines}"
            try:
                stdscr.move(height-2, 0)
                stdscr.clrtoeol()
                stdscr.addstr(height-2, 0, scroll_info[:width-1], curses.A_DIM)
            except:
                pass
        else:
            try:
                stdscr.move(height-2, 0)
                stdscr.clrtoeol()
            except:
                pass
        
        # Instructions
        instructions = "↑↓: Scroll, PgUp/PgDn: Page, Home/End: Top/Bottom, q/ESC: Back"
        try:
            stdscr.move(height-1, 0)
            stdscr.clrtoeol()
            stdscr.addstr(height-1, 0, instructions[:width-1], self.colors['info'])
        except:
            pass
        
        stdscr.refresh()

    def export_data(self, format='csv'):
        """Export current application data"""
        try:
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            filename = f"argocd_apps_{timestamp}.{format}"
            
            apps = self.get_filtered_apps()
            
            if format == 'csv':
                import csv
                with open(filename, 'w', newline='') as csvfile:
                    fieldnames = ['name', 'namespace', 'health', 'sync', 'last_sync', 'repo']
                    writer = csv.DictWriter(csvfile, fieldnames=fieldnames)
                    writer.writeheader()
                    for app in apps:
                        writer.writerow({
                            'name': app['name'],
                            'namespace': app['namespace'],
                            'health': app['health'],
                            'sync': app['sync'],
                            'last_sync': app['last_sync'],
                            'repo': app['repo']
                        })
            elif format == 'json':
                import json
                with open(filename, 'w') as jsonfile:
                    json.dump(apps, jsonfile, indent=2, default=str)
                    
            return filename
        except Exception as e:
            return f"Export failed: {e}"

    def handle_input(self, stdscr):
        """Handle keyboard input"""
        apps = self.get_filtered_apps()
        max_row = len(apps) - 1
        height, width = stdscr.getmaxyx()
        visible_rows = height - 10
        
        key = stdscr.getch()
        
        # Handle search mode
        if self.search_mode:
            if key == 27:  # ESC key
                self.search_mode = False
                self.search_term = ""
                self.selected_row = 0
                self.scroll_offset = 0
            elif key == ord('\n') or key == curses.KEY_ENTER:
                self.search_mode = False
            elif key in (curses.KEY_BACKSPACE, 127, 8):  # Backspace
                if self.search_term:
                    self.search_term = self.search_term[:-1]
            elif key >= 32 and key <= 126:  # Printable characters
                self.search_term += chr(key)
                self.selected_row = 0
                self.scroll_offset = 0
            return  # Skip other key handling in search mode
        
        # Normal mode key handling
        if key == ord('q'):
            self.running = False
        elif key == ord('h'):
            self.show_help = not self.show_help
        elif key == ord('/'):  # Start search
            self.search_mode = True
            self.search_term = ""
        elif key == 27:  # ESC - clear search and go back to all
            self.search_term = ""
            self.filter_mode = 'all'  # Reset to show all applications
            self.selected_row = 0
            self.scroll_offset = 0
        elif key == ord('c'):  # Cycle through change views
            if self.filter_mode == 'recent_changes':
                self.filter_mode = 'all'  # Go back to all apps
            else:
                self.filter_mode = 'recent_changes'  # Show recent changes
            self.selected_row = 0
            self.scroll_offset = 0
        elif key == ord('e'):  # Export data
            filename = self.export_data('csv')
            # Could show a brief notification here
        elif key == ord('j'):  # Export as JSON
            filename = self.export_data('json')
            # Could show a brief notification here
        elif key == ord('t'):  # Quick troubleshooting
            if apps and self.selected_row < len(apps):
                selected_app = apps[self.selected_row]
                self.show_quick_troubleshoot(stdscr, selected_app)
        elif key == ord('f'):  # Cycle through filters
            filters = ['all', 'healthy', 'degraded', 'progressing', 'out_of_sync', 'recent_changes']
            current_index = filters.index(self.filter_mode) if self.filter_mode in filters else 0
            self.filter_mode = filters[(current_index + 1) % len(filters)]
            self.selected_row = 0
            self.scroll_offset = 0
        elif key == ord(' '):  # Space for immediate refresh
            pass  # Just trigger a refresh cycle
        elif key == curses.KEY_UP:
            if self.selected_row > 0:
                self.selected_row -= 1
                if self.selected_row < self.scroll_offset:
                    self.scroll_offset = self.selected_row
        elif key == curses.KEY_DOWN:
            if self.selected_row < max_row:
                self.selected_row += 1
                if self.selected_row >= self.scroll_offset + visible_rows:
                    self.scroll_offset = self.selected_row - visible_rows + 1
        elif key == ord('1'):
            self.filter_mode = 'all'
            self.selected_row = 0
            self.scroll_offset = 0
        elif key == ord('2'):
            self.filter_mode = 'healthy'
            self.selected_row = 0
            self.scroll_offset = 0
        elif key == ord('3'):
            self.filter_mode = 'degraded'
            self.selected_row = 0
            self.scroll_offset = 0
        elif key == ord('4'):
            self.filter_mode = 'progressing'
            self.selected_row = 0
            self.scroll_offset = 0
        elif key == ord('5'):
            self.filter_mode = 'out_of_sync'
            self.selected_row = 0
            self.scroll_offset = 0
        elif key == ord('6'):
            self.filter_mode = 'recent_changes'
            self.selected_row = 0
            self.scroll_offset = 0
        elif key == ord('s'):
            # Cycle through sort options
            sort_options = ['health', 'name', 'namespace', 'sync']
            current_index = sort_options.index(self.sort_by)
            self.sort_by = sort_options[(current_index + 1) % len(sort_options)]
        elif key == ord('r'):
            # Cycle through refresh intervals
            intervals = [5, 10, 15, 30, 60]
            current_index = intervals.index(self.refresh_interval)
            self.refresh_interval = intervals[(current_index + 1) % len(intervals)]
        elif key == ord('\n') or key == curses.KEY_ENTER:
            # Show details for selected app
            if apps and self.selected_row < len(apps):
                selected_app = apps[self.selected_row]
                self.show_app_details(stdscr, selected_app)

    def run_monitor(self, stdscr):
        """Main monitor loop"""
        # Initialize curses
        curses.curs_set(0)  # Hide cursor
        stdscr.nodelay(1)   # Non-blocking input
        stdscr.timeout(100) # 100ms timeout for input
        
        self.init_colors()
        
        # Start background data fetching thread
        data_thread = threading.Thread(target=self.fetch_applications_data, daemon=True)
        data_thread.start()
        
        while self.running:
            try:
                stdscr.clear()
                
                # Draw components
                self.draw_header(stdscr)
                self.draw_column_headers(stdscr, 6)
                self.draw_applications(stdscr, 6)
                self.draw_help(stdscr)
                
                stdscr.refresh()
                
                # Handle input
                self.handle_input(stdscr)
                
                time.sleep(0.1)  # Small delay to prevent excessive CPU usage
                
            except KeyboardInterrupt:
                self.running = False
            except Exception as e:
                # Handle resize and other exceptions gracefully
                pass

def main():
    """Main function"""
    import argparse
    
    # Parse command line arguments
    parser = argparse.ArgumentParser(description='ArgoCD Live Monitor - Real-time terminal dashboard')
    parser.add_argument('--namespace', '-n', type=str, help='Monitor specific namespace only (e.g., rt)')
    parser.add_argument('--list-namespaces', action='store_true', help='List all available namespaces and exit')
    parser.add_argument('--refresh', '-r', type=int, default=5, help='Refresh interval in seconds (default: 5)')
    
    args = parser.parse_args()
    
    print("🔄 ArgoCD Live Monitor - Initializing...")
    
    if args.namespace:
        print(f"🎯 Target Namespace: {args.namespace}")
    else:
        print("🌐 Monitoring ALL namespaces")
    
    if args.refresh != 5:
        print(f"⏱️ Refresh Interval: {args.refresh} seconds")
    
    monitor = LiveMonitor(target_namespace=args.namespace)
    monitor.refresh_interval = args.refresh
    
    # Authenticate
    print("🔐 Authenticating with ArgoCD...")
    if not monitor.authenticate():
        print("❌ Authentication failed!")
        return 1
    
    print("✅ Authentication successful!")
    
    # List namespaces if requested
    if args.list_namespaces:
        print("📡 Fetching applications to discover namespaces...")
        monitor.checker.test_permissions()
        apps = monitor.checker.cached_applications or []
        
        if apps:
            namespaces = list(set([app['metadata'].get('namespace', 'default') for app in apps]))
            print(f"\n📋 Available Namespaces ({len(namespaces)}):")
            print("-" * 40)
            for ns in sorted(namespaces):
                ns_apps = [app for app in apps if app['metadata'].get('namespace') == ns]
                print(f"  📁 {ns:<30} ({len(ns_apps)} applications)")
            print(f"\n💡 Usage: python3 live_monitor.py --namespace <namespace_name>")
        else:
            print("❌ No applications found.")
        return 0
    
    print("🚀 Starting live monitor...")
    print("   Press 'q' to quit, 'h' for help")
    
    time.sleep(2)  # Give user time to read
    
    try:
        # Run the curses application
        curses.wrapper(monitor.run_monitor)
    except Exception as e:
        print(f"❌ Error running monitor: {e}")
        return 1
    
    print("👋 Live monitor stopped.")
    return 0

if __name__ == "__main__":
    sys.exit(main())
