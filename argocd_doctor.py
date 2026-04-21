#!/usr/bin/env python3
"""
ArgoCD Doctor - Comprehensive Health Analysis Tool
Performs full diagnostic analysis of ArgoCD applications and identifies issues
"""

import os
import sys
import json
import time
from datetime import datetime, timedelta
from collections import defaultdict, Counter
from typing import Dict, List, Any, Optional, Tuple
import requests

# Add current directory to path
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from app_status_checker import ApplicationStatusChecker

class ArgoCDDoctor:
    """Comprehensive health analysis and diagnosis for ArgoCD applications"""
    
    def __init__(self):
        self.checker = ApplicationStatusChecker()
        self.diagnosis_results = {}
        self.critical_issues = []
        self.warnings = []
        self.recommendations = []
        self.remediation_commands = []
        
    def authenticate(self):
        """Authenticate with ArgoCD"""
        try:
            self.checker.token = self.checker.get_token()
            if not self.checker.token:
                return False
            return self.checker.test_permissions()
        except Exception as e:
            print(f"Authentication failed: {e}")
            return False
    
    def diagnose_namespace(self, namespace: str) -> Dict[str, Any]:
        """Perform comprehensive diagnosis of a namespace"""
        print(f"🏥 ARGOCD DOCTOR - COMPREHENSIVE HEALTH ANALYSIS")
        print(f"{'='*70}")
        print(f"🎯 Target Namespace: {namespace}")
        print(f"📅 Analysis Time: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
        print()
        
        # Get all applications in the namespace
        print("📡 Fetching applications...")
        apps = self.get_namespace_applications(namespace)
        
        if not apps:
            print(f"❌ No applications found in namespace '{namespace}'")
            return {"error": "No applications found"}
        
        print(f"✅ Found {len(apps)} applications in namespace '{namespace}'")
        print()
        
        # Initialize diagnosis results
        diagnosis = {
            "namespace": namespace,
            "timestamp": datetime.now().isoformat(),
            "total_apps": len(apps),
            "summary": {
                "healthy": 0,
                "degraded": 0,
                "progressing": 0,
                "unknown": 0,
                "sync_issues": 0,
                "resource_issues": 0,
                "critical_issues": 0,
                "warnings": 0
            },
            "applications": {},
            "critical_issues": [],
            "warnings": [],
            "recommendations": [],
            "namespace_health_score": 0
        }
        
        # Analyze each application
        print("🔍 Performing detailed application analysis...")
        for i, app in enumerate(apps, 1):
            app_name = app['metadata']['name']
            print(f"\r  📋 Analyzing {i}/{len(apps)}: {app_name[:30]:<30}", end='', flush=True)
            
            app_diagnosis = self.diagnose_application(app)
            diagnosis["applications"][app_name] = app_diagnosis
            
            # Update summary counters
            health_status = app_diagnosis["health_status"].lower()
            if health_status == "healthy":
                diagnosis["summary"]["healthy"] += 1
            elif health_status == "degraded":
                diagnosis["summary"]["degraded"] += 1
            elif health_status == "progressing":
                diagnosis["summary"]["progressing"] += 1
            else:
                diagnosis["summary"]["unknown"] += 1
            
            if app_diagnosis["sync_issues"]:
                diagnosis["summary"]["sync_issues"] += 1
            if app_diagnosis["resource_issues"]:
                diagnosis["summary"]["resource_issues"] += 1
            if app_diagnosis["critical_issues"]:
                diagnosis["summary"]["critical_issues"] += len(app_diagnosis["critical_issues"])
            if app_diagnosis["warnings"]:
                diagnosis["summary"]["warnings"] += len(app_diagnosis["warnings"])
        
        print("\n✅ Application analysis complete!")
        print()
        
        # Perform namespace-level analysis
        print("🏠 Performing namespace-level analysis...")
        namespace_analysis = self.analyze_namespace_patterns(apps, diagnosis)
        diagnosis.update(namespace_analysis)
        
        # Calculate overall health score
        diagnosis["namespace_health_score"] = self.calculate_namespace_health_score(diagnosis)
        
        # Generate recommendations
        diagnosis["recommendations"] = self.generate_namespace_recommendations(diagnosis)
        
        # Generate auto-remediation commands
        diagnosis["auto_remediation"] = self.generate_auto_remediation_commands(diagnosis)
        
        # Display results
        self.display_diagnosis_results(diagnosis)
        
        # Save detailed report
        self.save_diagnosis_report(diagnosis)
        
        return diagnosis
    
    def get_namespace_applications(self, namespace: str) -> List[Dict]:
        """Get all applications in a specific namespace"""
        try:
            self.checker.test_permissions()
            all_apps = self.checker.cached_applications
            
            if not all_apps:
                return []
            
            # Filter by namespace
            namespace_apps = []
            for app in all_apps:
                app_namespace = app['metadata'].get('namespace', 'default')
                if app_namespace == namespace:
                    namespace_apps.append(app)
            
            return namespace_apps
            
        except Exception as e:
            print(f"Error fetching applications: {e}")
            return []
    
    def diagnose_application(self, app: Dict) -> Dict[str, Any]:
        """Perform detailed diagnosis of a single application"""
        app_name = app['metadata']['name']
        app_namespace = app['metadata'].get('namespace', 'default')
        
        diagnosis = {
            "name": app_name,
            "namespace": app_namespace,
            "health_status": "Unknown",
            "sync_status": "Unknown",
            "last_sync": None,
            "sync_issues": False,
            "resource_issues": False,
            "critical_issues": [],
            "warnings": [],
            "recommendations": [],
            "details": {
                "repository": app.get('spec', {}).get('source', {}).get('repoURL', ''),
                "path": app.get('spec', {}).get('source', {}).get('path', ''),
                "target_revision": app.get('spec', {}).get('source', {}).get('targetRevision', ''),
                "destination_server": app.get('spec', {}).get('destination', {}).get('server', ''),
                "created": app['metadata'].get('creationTimestamp', ''),
                "finalizers": app['metadata'].get('finalizers', [])
            }
        }
        
        # Get application status
        status = app.get('status', {})
        
        # Health analysis
        health = status.get('health', {})
        diagnosis["health_status"] = health.get('status', 'Unknown')
        
        if diagnosis["health_status"] == "Degraded":
            diagnosis["critical_issues"].append("Application health is Degraded")
            diagnosis["resource_issues"] = True
        elif diagnosis["health_status"] == "Progressing":
            diagnosis["warnings"].append("Application is in Progressing state")
        elif diagnosis["health_status"] == "Unknown":
            diagnosis["warnings"].append("Application health status is Unknown")
        
        # Sync analysis
        sync = status.get('sync', {})
        diagnosis["sync_status"] = sync.get('status', 'Unknown')
        
        if diagnosis["sync_status"] == "OutOfSync":
            diagnosis["critical_issues"].append("Application is Out of Sync")
            diagnosis["sync_issues"] = True
        elif diagnosis["sync_status"] == "Unknown":
            diagnosis["warnings"].append("Sync status is Unknown")
        
        # Last sync operation analysis
        operation_state = status.get('operationState', {})
        if operation_state:
            diagnosis["last_sync"] = {
                "phase": operation_state.get('phase', 'Unknown'),
                "started_at": operation_state.get('startedAt', ''),
                "finished_at": operation_state.get('finishedAt', ''),
                "message": operation_state.get('message', '')
            }
            
            # Check for failed sync operations
            if operation_state.get('phase') == 'Failed':
                diagnosis["critical_issues"].append(f"Last sync operation failed: {operation_state.get('message', 'No details')}")
                diagnosis["sync_issues"] = True
            elif operation_state.get('phase') == 'Error':
                diagnosis["critical_issues"].append(f"Sync operation error: {operation_state.get('message', 'No details')}")
                diagnosis["sync_issues"] = True
            elif operation_state.get('phase') == 'Running':
                diagnosis["warnings"].append("Sync operation is currently running")
        
        # Resource analysis
        resources = status.get('resources', [])
        degraded_resources = []
        progressing_resources = []
        
        for resource in resources:
            resource_health = resource.get('health', {}).get('status', 'Unknown')
            resource_name = f"{resource.get('kind', 'Unknown')}/{resource.get('name', 'Unknown')}"
            
            if resource_health == 'Degraded':
                degraded_resources.append(resource_name)
            elif resource_health == 'Progressing':
                progressing_resources.append(resource_name)
        
        if degraded_resources:
            diagnosis["critical_issues"].append(f"Degraded resources: {', '.join(degraded_resources[:5])}")
            diagnosis["resource_issues"] = True
            if len(degraded_resources) > 5:
                diagnosis["critical_issues"].append(f"... and {len(degraded_resources) - 5} more degraded resources")
        
        if progressing_resources:
            diagnosis["warnings"].append(f"Progressing resources: {', '.join(progressing_resources[:3])}")
            if len(progressing_resources) > 3:
                diagnosis["warnings"].append(f"... and {len(progressing_resources) - 3} more progressing resources")
        
        # Conditions analysis
        conditions = status.get('conditions', [])
        for condition in conditions:
            condition_type = condition.get('type', '')
            condition_status = condition.get('status', '')
            condition_message = condition.get('message', '')
            
            if condition_status == 'False' and condition_type in ['SyncError', 'ComparisonError']:
                diagnosis["critical_issues"].append(f"{condition_type}: {condition_message}")
                diagnosis["sync_issues"] = True
        
        # Generate application-specific recommendations
        diagnosis["recommendations"] = self.generate_app_recommendations(diagnosis)
        
        return diagnosis
    
    def analyze_namespace_patterns(self, apps: List[Dict], diagnosis: Dict) -> Dict[str, Any]:
        """Analyze patterns across the entire namespace"""
        patterns = {
            "common_repositories": Counter(),
            "common_issues": Counter(),
            "deployment_patterns": {},
            "resource_distribution": Counter(),
            "sync_patterns": {}
        }
        
        # Analyze repositories
        for app in apps:
            repo = app.get('spec', {}).get('source', {}).get('repoURL', 'Unknown')
            patterns["common_repositories"][repo] += 1
        
        # Analyze common issues
        for app_name, app_diag in diagnosis["applications"].items():
            for issue in app_diag["critical_issues"]:
                patterns["common_issues"][issue] += 1
        
        # Analyze resource types
        for app in apps:
            resources = app.get('status', {}).get('resources', [])
            for resource in resources:
                resource_type = resource.get('kind', 'Unknown')
                patterns["resource_distribution"][resource_type] += 1
        
        return {"patterns": patterns}
    
    def calculate_namespace_health_score(self, diagnosis: Dict) -> float:
        """Calculate overall health score for the namespace (0-100)"""
        total_apps = diagnosis["total_apps"]
        if total_apps == 0:
            return 0
        
        summary = diagnosis["summary"]
        
        # Perfect score if all apps are healthy with no issues
        if (summary["healthy"] == total_apps and 
            summary["sync_issues"] == 0 and 
            summary["critical_issues"] == 0 and 
            summary["warnings"] == 0):
            return 100.0
        
        # Base score from healthy applications (up to 70 points)
        healthy_score = (summary["healthy"] / total_apps) * 70
        
        # Penalty for degraded applications (up to 30 points penalty)
        degraded_penalty = (summary["degraded"] / total_apps) * 30
        
        # Penalty for sync issues (up to 20 points penalty)
        sync_penalty = (summary["sync_issues"] / total_apps) * 20
        
        # Penalty for critical issues (2 points per issue, max 20 points)
        critical_penalty = min(summary["critical_issues"] * 2, 20)
        
        # Small penalty for warnings (0.5 points per warning, max 5 points)
        warning_penalty = min(summary["warnings"] * 0.5, 5)
        
        # Bonus for high percentage of healthy apps
        if summary["healthy"] / total_apps >= 0.95:  # 95%+ healthy
            healthy_bonus = 25
        elif summary["healthy"] / total_apps >= 0.90:  # 90%+ healthy
            healthy_bonus = 15
        elif summary["healthy"] / total_apps >= 0.80:  # 80%+ healthy
            healthy_bonus = 5
        else:
            healthy_bonus = 0
        
        # Calculate final score
        score = max(0, healthy_score - degraded_penalty - sync_penalty - critical_penalty - warning_penalty + healthy_bonus)
        return round(min(100, score), 1)
    
    def generate_app_recommendations(self, app_diagnosis: Dict) -> List[str]:
        """Generate recommendations for a specific application"""
        recommendations = []
        
        if app_diagnosis["health_status"] == "Degraded":
            recommendations.append("🚨 Investigate degraded resources and check application logs")
            recommendations.append("🔧 Review resource requests/limits and scaling configuration")
        
        if app_diagnosis["sync_issues"]:
            recommendations.append("🔄 Run manual sync to resolve sync issues")
            recommendations.append("📋 Check repository connectivity and credentials")
        
        if app_diagnosis["last_sync"] and app_diagnosis["last_sync"]["phase"] == "Failed":
            recommendations.append("🔍 Review sync operation logs for failure details")
            recommendations.append("🛠️ Validate application manifests and dependencies")
        
        if not recommendations:
            recommendations.append("✅ Application appears healthy - continue monitoring")
        
        return recommendations
    
    def generate_namespace_recommendations(self, diagnosis: Dict) -> List[str]:
        """Generate namespace-level recommendations"""
        recommendations = []
        summary = diagnosis["summary"]
        score = diagnosis["namespace_health_score"]
        
        # Check if there are actually any issues first
        has_issues = (summary["degraded"] > 0 or 
                     summary["sync_issues"] > 0 or 
                     summary["critical_issues"] > 0 or 
                     summary["warnings"] > 0)
        
        # Generate appropriate recommendations based on actual issues, not just score
        if score == 100.0 and not has_issues:
            recommendations.append("🎉 EXCELLENT: Namespace is in perfect health")
            recommendations.append("✅ All applications are healthy and properly synced")
        elif score >= 95 and not has_issues:
            recommendations.append("🟢 EXCELLENT: Namespace is in excellent health")
            recommendations.append("� Continue current monitoring and maintenance practices")
        elif score >= 85:
            if has_issues:
                recommendations.append("💡 GOOD: Namespace is mostly healthy with minor issues")
                recommendations.append("🔧 Address the identified issues to achieve optimal health")
            else:
                recommendations.append("💡 GOOD: Namespace is in good health")
                recommendations.append("📊 Some optimization opportunities may exist")
        elif score >= 65:
            recommendations.append("⚠️ WARNING: Namespace has significant health issues")
            recommendations.append("📋 Review and address sync and resource issues")
        else:
            recommendations.append("� CRITICAL: Namespace health is severely compromised")
            recommendations.append("🔧 Immediate intervention required for degraded applications")
        
        # Specific issue-based recommendations
        if summary["degraded"] > 0:
            recommendations.append(f"🔴 {summary['degraded']} degraded applications need immediate attention")
        
        if summary["sync_issues"] > 0:
            recommendations.append(f"🔄 {summary['sync_issues']} applications have sync issues")
        
        if summary["critical_issues"] > 10:
            recommendations.append("📊 High number of critical issues - consider systematic review")
        
        # Pattern-based recommendations
        if "patterns" in diagnosis:
            common_issues = diagnosis["patterns"]["common_issues"]
            if common_issues:
                top_issue = common_issues.most_common(1)[0]
                recommendations.append(f"🔍 Most common issue: '{top_issue[0]}' affects {top_issue[1]} applications")
        
        return recommendations
    
    def generate_auto_remediation_commands(self, diagnosis: Dict) -> Dict[str, List[str]]:
        """Generate actionable remediation commands for identified issues"""
        remediation = {
            "immediate_actions": [],
            "sync_fixes": [],
            "resource_fixes": [],
            "monitoring_commands": [],
            "investigation_commands": []
        }
        
        namespace = diagnosis["namespace"]
        summary = diagnosis["summary"]
        
        # Immediate actions for critical issues
        if summary["degraded"] > 0:
            remediation["immediate_actions"].extend([
                f"# Check degraded applications in namespace {namespace}",
                f"kubectl get applications -n {namespace} -o json | jq '.items[] | select(.status.health.status==\"Degraded\") | .metadata.name'",
                "",
                "# Get detailed status of degraded applications",
                f"for app in $(kubectl get applications -n {namespace} -o json | jq -r '.items[] | select(.status.health.status==\"Degraded\") | .metadata.name'); do",
                f"  echo \"=== Application: $app ===\"",
                f"  argocd app get $app --namespace {namespace}",
                f"  echo",
                "done"
            ])
        
        # Sync-related fixes
        if summary["sync_issues"] > 0:
            remediation["sync_fixes"].extend([
                f"# Force sync applications with sync issues in namespace {namespace}",
                f"kubectl get applications -n {namespace} -o json | jq -r '.items[] | select(.status.sync.status!=\"Synced\") | .metadata.name' | while read app; do",
                f"  echo \"Syncing application: $app\"",
                f"  argocd app sync $app --namespace {namespace} --force",
                "done",
                "",
                "# Alternative: Use ArgoCD CLI to sync with prune",
                "# argocd app sync <app-name> --prune --force --namespace <namespace>",
                "",
                "# Check sync status after remediation",
                f"kubectl get applications -n {namespace} -o custom-columns=NAME:.metadata.name,SYNC:.status.sync.status,HEALTH:.status.health.status"
            ])
            
            # Specific fixes for common sync issues
            apps_data = diagnosis.get("applications", {})
            for app_name, app_data in apps_data.items():
                if app_data.get("sync_issues"):
                    last_sync = app_data.get("last_sync", {})
                    if last_sync.get("phase") == "Failed":
                        error_msg = last_sync.get("message", "")
                        
                        if "metadata.annotations: Too long" in error_msg:
                            remediation["sync_fixes"].extend([
                                f"",
                                f"# Fix ConfigMap annotation size issue for {app_name}",
                                f"# Use server-side apply for large resources",
                                f"argocd app sync {app_name} --namespace {namespace} --server-side --force"
                            ])
                        
                        if "Shared resource found" in error_msg:
                            remediation["sync_fixes"].extend([
                                f"",
                                f"# Fix shared resource conflict for {app_name}",
                                f"# Review and resolve resource ownership conflicts",
                                f"argocd app diff {app_name} --namespace {namespace}",
                                f"# Consider using resource exclusions or finalizers"
                            ])
        
        # Resource-related fixes
        if summary["degraded"] > 0:
            remediation["resource_fixes"].extend([
                f"# Investigate degraded resources in namespace {namespace}",
                f"kubectl get pods,deployments,services -n {namespace} --field-selector=status.phase!=Running",
                "",
                "# Check resource events for issues",
                f"kubectl get events -n {namespace} --sort-by='.lastTimestamp' | tail -20",
                "",
                "# Check resource quotas and limits",
                f"kubectl describe resourcequota -n {namespace}",
                f"kubectl top pods -n {namespace} --sort-by=cpu",
                f"kubectl top pods -n {namespace} --sort-by=memory"
            ])
        
        # Monitoring commands
        remediation["monitoring_commands"].extend([
            f"# Monitor namespace {namespace} health",
            f"watch 'kubectl get applications -n {namespace} -o custom-columns=NAME:.metadata.name,SYNC:.status.sync.status,HEALTH:.status.health.status'",
            "",
            "# Check ArgoCD server logs",
            "kubectl logs -n openshift-argocd deployment/argocd-server --tail=100",
            "",
            "# Check application controller logs",
            "kubectl logs -n openshift-argocd deployment/argocd-application-controller --tail=100",
            "",
            f"# Get comprehensive namespace status",
            f"argocd app list --namespace {namespace} --refresh"
        ])
        
        # Investigation commands
        remediation["investigation_commands"].extend([
            f"# Deep dive investigation for namespace {namespace}",
            f"kubectl describe applications -n {namespace}",
            "",
            "# Check ArgoCD configuration",
            "kubectl get configmap argocd-cm -n openshift-argocd -o yaml",
            "",
            "# Validate repository connectivity",
            "# argocd repo list",
            "# argocd repo get <repo-url>",
            "",
            f"# Export application manifests for analysis",
            f"mkdir -p /tmp/argocd-investigation/{namespace}",
            f"kubectl get applications -n {namespace} -o yaml > /tmp/argocd-investigation/{namespace}/applications.yaml"
        ])
        
        return remediation
    
    def display_diagnosis_results(self, diagnosis: Dict):
        """Display comprehensive diagnosis results"""
        print("📊 DIAGNOSIS RESULTS")
        print("="*70)
        
        # Health Score
        score = diagnosis["namespace_health_score"]
        if score >= 90:
            score_icon = "🟢"
            score_status = "EXCELLENT"
        elif score >= 75:
            score_icon = "🟡"
            score_status = "GOOD"
        elif score >= 50:
            score_icon = "🟠"
            score_status = "WARNING"
        else:
            score_icon = "🔴"
            score_status = "CRITICAL"
        
        print(f"🏥 NAMESPACE HEALTH SCORE: {score_icon} {score}/100 ({score_status})")
        print()
        
        # Summary Statistics
        summary = diagnosis["summary"]
        print("📈 SUMMARY STATISTICS:")
        print(f"  📊 Total Applications: {diagnosis['total_apps']}")
        print(f"  🟢 Healthy: {summary['healthy']} ({(summary['healthy']/diagnosis['total_apps']*100):0.1f}%)")
        print(f"  🔴 Degraded: {summary['degraded']} ({(summary['degraded']/diagnosis['total_apps']*100):0.1f}%)")
        print(f"  🟡 Progressing: {summary['progressing']} ({(summary['progressing']/diagnosis['total_apps']*100):0.1f}%)")
        print(f"  ⚪ Unknown: {summary['unknown']} ({(summary['unknown']/diagnosis['total_apps']*100):0.1f}%)")
        print(f"  🔄 Sync Issues: {summary['sync_issues']}")
        print(f"  🚨 Critical Issues: {summary['critical_issues']}")
        print(f"  ⚠️ Warnings: {summary['warnings']}")
        print()
        
        # Sync Failures Summary
        sync_failed_apps = [(name, app) for name, app in diagnosis["applications"].items() 
                           if app.get("last_sync") and app["last_sync"].get("phase") in ["Failed", "Error"]]
        
        if sync_failed_apps:
            print("🚨 SYNC FAILURES SUMMARY:")
            print(f"{'─'*90}")
            print(f"│ {'Application Name':<40} │ {'Status':<8} │ {'Failed At':<20} │")
            print(f"├{'─'*41}┼{'─'*9}┼{'─'*21}┤")
            
            for app_name, app_diag in sync_failed_apps[:10]:  # Show top 10 sync failures
                last_sync = app_diag["last_sync"]
                sync_phase = last_sync.get("phase", "Unknown")
                sync_time = last_sync.get("finished_at", last_sync.get("started_at", "Unknown"))[:19]
                
                # Truncate long names
                display_name = app_name[:40] if len(app_name) <= 40 else app_name[:37] + "..."
                
                print(f"│ {display_name:<40} │ {sync_phase:<8} │ {sync_time:<20} │")
            
            print(f"{'─'*90}")
            
            if len(sync_failed_apps) > 10:
                print(f"📋 ... and {len(sync_failed_apps) - 10} more applications with sync failures")
            print()
            
            # Show detailed sync failure messages
            print("🔍 SYNC FAILURE DETAILS:")
            print(f"{'─'*100}")
            for app_name, app_diag in sync_failed_apps[:5]:  # Show top 5 detailed failures
                last_sync = app_diag["last_sync"]
                sync_msg = last_sync.get("message", "No error message available")
                
                print(f"📱 {app_name}")
                print(f"   Phase: {last_sync.get('phase', 'Unknown')} | Time: {last_sync.get('finished_at', 'Unknown')}")
                
                # Split long messages into multiple lines
                if len(sync_msg) > 120:
                    lines = [sync_msg[i:i+120] for i in range(0, len(sync_msg), 120)]
                    for i, line in enumerate(lines):
                        if i == 0:
                            print(f"   Error: {line}")
                        else:
                            print(f"          {line}")
                else:
                    print(f"   Error: {sync_msg}")
                print()
            
            if len(sync_failed_apps) > 5:
                print(f"📋 ... and {len(sync_failed_apps) - 5} more applications with sync failure details")
            
            print(f"{'─'*100}")
            print()
        
        # Critical Issues
        if summary["critical_issues"] > 0:
            print("🚨 CRITICAL ISSUES SUMMARY:")
            critical_apps = [(name, app) for name, app in diagnosis["applications"].items() if app["critical_issues"]]
            critical_apps.sort(key=lambda x: len(x[1]["critical_issues"]), reverse=True)
            
            # Create table header
            print(f"{'─'*85}")
            print(f"│ {'Status':<6} │ {'Application Name':<35} │ {'Health':<10} │ {'Sync':<10} │ {'Issues':<6} │")
            print(f"├{'─'*7}┼{'─'*36}┼{'─'*11}┼{'─'*11}┼{'─'*7}┤")
            
            for app_name, app_diag in critical_apps[:15]:  # Show top 15
                issue_count = len(app_diag["critical_issues"])
                health_status = app_diag["health_status"]
                sync_status = app_diag["sync_status"]
                
                # Status icon based on severity
                if health_status == "Degraded":
                    status_icon = "🔴"
                elif app_diag["sync_issues"]:
                    status_icon = "🟠"
                else:
                    status_icon = "🟡"
                
                # Truncate long names
                display_name = app_name[:35] if len(app_name) <= 35 else app_name[:32] + "..."
                
                print(f"│ {status_icon:<6} │ {display_name:<35} │ {health_status:<10} │ {sync_status:<10} │ {issue_count:>6} │")
            
            print(f"{'─'*85}")
            
            if len(critical_apps) > 15:
                print(f"📋 ... and {len(critical_apps) - 15} more applications with issues")
            print()
            
            # Show detailed issues for more problematic apps
            if len(critical_apps) > 0:
                print("🔍 DETAILED CRITICAL ISSUES:")
                print(f"{'─'*100}")
                
                # Show all apps with critical issues (up to 20)
                show_count = min(len(critical_apps), 20)
                for app_name, app_diag in critical_apps[:show_count]:
                    print(f"📱 {app_name}")
                    print(f"   Health: {app_diag['health_status']} | Sync: {app_diag['sync_status']}")
                    
                    # Show last sync information if available
                    if app_diag.get('last_sync'):
                        last_sync = app_diag['last_sync']
                        sync_phase = last_sync.get('phase', 'Unknown')
                        sync_time = last_sync.get('finished_at', last_sync.get('started_at', ''))
                        
                        if sync_phase == 'Failed':
                            print(f"   🚨 Last Sync: FAILED at {sync_time}")
                            sync_msg = last_sync.get('message', 'No details available')
                            if len(sync_msg) > 100:
                                sync_msg = sync_msg[:100] + "..."
                            print(f"      Error: {sync_msg}")
                        elif sync_phase == 'Error':
                            print(f"   ❌ Last Sync: ERROR at {sync_time}")
                            sync_msg = last_sync.get('message', 'No details available')
                            if len(sync_msg) > 100:
                                sync_msg = sync_msg[:100] + "..."
                            print(f"      Error: {sync_msg}")
                        elif sync_phase == 'Running':
                            print(f"   🔄 Last Sync: RUNNING (started at {sync_time})")
                        elif sync_phase == 'Succeeded':
                            print(f"   ✅ Last Sync: Succeeded at {sync_time}")
                        else:
                            print(f"   ⚪ Last Sync: {sync_phase} at {sync_time}")
                    
                    # Show all critical issues (not limited to 3)
                    print(f"   Issues ({len(app_diag['critical_issues'])}):")
                    for i, issue in enumerate(app_diag["critical_issues"], 1):
                        # Truncate very long issue messages
                        display_issue = issue[:120] + "..." if len(issue) > 120 else issue
                        print(f"   {i:2d}. {display_issue}")
                    print()
                
                if len(critical_apps) > show_count:
                    print(f"📋 ... and {len(critical_apps) - show_count} more applications with critical issues")
                    print()
                
                print(f"{'─'*100}")
            print()
        
        # Top Recommendations
        score = diagnosis["namespace_health_score"]
        
        # Special handling for perfect health (score 100)
        if score == 100.0:
            print(f"{'─'*70}")
            for i, rec in enumerate(diagnosis["recommendations"], 1):
                print(f"  {i}. {rec}")
            print(f"{'─'*70}")
        else:
            print("💡 RECOMMENDATIONS:")
            print(f"{'─'*70}")
            
            # Categorize recommendations
            critical_recs = [r for r in diagnosis["recommendations"] if "🚨" in r or "CRITICAL" in r]
            warning_recs = [r for r in diagnosis["recommendations"] if "⚠️" in r or "WARNING" in r]
            info_recs = [r for r in diagnosis["recommendations"] if r not in critical_recs and r not in warning_recs]
            
            if critical_recs:
                print("🚨 IMMEDIATE ACTION REQUIRED:")
                for i, rec in enumerate(critical_recs[:3], 1):
                    print(f"  {i}. {rec}")
                print()
            
            if warning_recs:
                print("⚠️ ATTENTION NEEDED:")
                for i, rec in enumerate(warning_recs[:3], 1):
                    print(f"  {i}. {rec}")
                print()
            
            if info_recs:
                print("💡 GENERAL RECOMMENDATIONS:")
                for i, rec in enumerate(info_recs[:4], 1):
                    print(f"  {i}. {rec}")
                print()
            
            print(f"{'─'*70}")
        print()
        
        # Pattern Analysis (if available)
        if "patterns" in diagnosis and diagnosis["patterns"]["common_issues"]:
            print("🔍 COMMON ISSUES PATTERN:")
            print(f"{'─'*70}")
            print(f"│ {'Issue Pattern':<55} │ {'Apps':<8} │")
            print(f"├{'─'*56}┼{'─'*9}┤")
            
            for issue, count in diagnosis["patterns"]["common_issues"].most_common(8):
                # Truncate very long issue patterns for better display
                display_issue = issue[:55] if len(issue) <= 55 else issue[:52] + "..."
                print(f"│ {display_issue:<55} │ {count:>8} │")
            
            print(f"{'─'*70}")
            print()
        
        # Auto-Remediation Commands (only show if there are issues)
        score = diagnosis["namespace_health_score"]
        if score < 100.0 and "auto_remediation" in diagnosis:
            remediation = diagnosis["auto_remediation"]
            
            print("🔧 AUTO-REMEDIATION COMMANDS:")
            print(f"{'─'*70}")
            print("💡 Copy and paste these commands to fix identified issues")
            print()
            
            # Show immediate actions first
            if remediation["immediate_actions"]:
                print("🚨 IMMEDIATE ACTIONS:")
                print("```bash")
                for command in remediation["immediate_actions"]:
                    print(command)
                print("```")
                print()
            
            # Show sync fixes
            if remediation["sync_fixes"]:
                print("🔄 SYNC ISSUE FIXES:")
                print("```bash")
                for command in remediation["sync_fixes"]:
                    print(command)
                print("```")
                print()
            
            # Show resource fixes
            if remediation["resource_fixes"]:
                print("📦 RESOURCE INVESTIGATION:")
                print("```bash")
                for command in remediation["resource_fixes"]:
                    print(command)
                print("```")
                print()
            
            # Show monitoring commands (collapsed by default)
            if remediation["monitoring_commands"]:
                print("📊 MONITORING & TRACKING:")
                print("```bash")
                for command in remediation["monitoring_commands"][:5]:  # Show first 5
                    print(command)
                if len(remediation["monitoring_commands"]) > 5:
                    print(f"# ... and {len(remediation['monitoring_commands']) - 5} more monitoring commands")
                print("```")
                print()
            
            print(f"{'─'*70}")
            print("💡 TIP: Save these commands to a script file for easy execution")
            print(f"💾 Full remediation script saved in the JSON report")
            print()
        
        print("="*70)
    
    def save_diagnosis_report(self, diagnosis: Dict):
        """Save detailed diagnosis report to JSON file"""
        # Create reports directory if it doesn't exist
        reports_dir = "reports"
        os.makedirs(reports_dir, exist_ok=True)
        
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        namespace = diagnosis["namespace"]
        filename = os.path.join(reports_dir, f"doctor_diagnosis_{namespace}_{timestamp}.json")
        
        # Convert datetime objects to strings for JSON serialization
        def serialize_datetime(obj):
            if isinstance(obj, datetime):
                return obj.isoformat()
            return str(obj)
        
        try:
            with open(filename, 'w') as f:
                json.dump(diagnosis, f, indent=2, default=serialize_datetime)
            print(f"📄 Detailed diagnosis report saved to: {filename}")
        except Exception as e:
            print(f"❌ Failed to save report: {e}")

def main():
    """Main function for testing ArgoCD Doctor"""
    print("🏥 ArgoCD Doctor - Comprehensive Health Analysis")
    print("="*60)
    
    doctor = ArgoCDDoctor()
    
    # Authenticate
    print("🔐 Authenticating with ArgoCD...")
    if not doctor.authenticate():
        print("❌ Authentication failed!")
        return 1
    
    print("✅ Authentication successful!")
    print()
    
    # Get available namespaces
    doctor.checker.test_permissions()
    all_apps = doctor.checker.cached_applications
    
    if not all_apps:
        print("❌ No applications found!")
        return 1
    
    # Get unique namespaces
    namespaces = {}
    for app in all_apps:
        namespace = app['metadata'].get('namespace', 'default')
        namespaces[namespace] = namespaces.get(namespace, 0) + 1
    
    print("🏠 Available namespaces:")
    for i, (ns, count) in enumerate(sorted(namespaces.items()), 1):
        print(f"  {i:2d}. {ns:<30} ({count:3d} apps)")
    print()
    
    # Get user input
    try:
        choice = input("🎯 Enter namespace name or number to diagnose: ").strip()
        
        # Handle numeric choice
        if choice.isdigit():
            choice_num = int(choice)
            namespace_list = list(sorted(namespaces.keys()))
            if 1 <= choice_num <= len(namespace_list):
                target_namespace = namespace_list[choice_num - 1]
            else:
                print("❌ Invalid choice number")
                return 1
        else:
            # Handle namespace name
            if choice in namespaces:
                target_namespace = choice
            else:
                print(f"❌ Namespace '{choice}' not found")
                return 1
        
        print(f"🎯 Selected namespace: {target_namespace} ({namespaces[target_namespace]} applications)")
        print()
        
    except KeyboardInterrupt:
        print("\n👋 Cancelled by user")
        return 0
    
    # Run diagnosis
    try:
        diagnosis_result = doctor.diagnose_namespace(target_namespace)
        
        if "error" not in diagnosis_result:
            print(f"\n🎉 Diagnosis completed successfully!")
            print(f"🏥 Namespace Health Score: {diagnosis_result['namespace_health_score']}/100")
        
    except KeyboardInterrupt:
        print("\n\n⏹️ Diagnosis interrupted by user")
    except Exception as e:
        print(f"\n❌ Diagnosis failed: {e}")
        return 1
    
    return 0

if __name__ == "__main__":
    sys.exit(main())
