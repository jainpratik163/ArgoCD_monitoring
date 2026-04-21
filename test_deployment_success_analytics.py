#!/usr/bin/env python3
"""
Deployment Success Rate Analytics Test Implementation
Comprehensive analysis of deployment success rates and trends for ArgoCD applications
"""

import os
import sys
import json
import time
from datetime import datetime, timedelta
from collections import defaultdict, deque
from typing import Dict, List, Any, Optional, Tuple
import requests
from dataclasses import dataclass, asdict
import statistics

# Add current directory to path
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from app_status_checker import ApplicationStatusChecker

@dataclass
class DeploymentEvent:
    """Represents a single deployment event"""
    timestamp: datetime
    app_name: str
    namespace: str
    event_type: str  # 'deployment_start', 'deployment_success', 'deployment_failed'
    duration_minutes: float = 0.0
    health_before: str = ""
    health_after: str = ""
    sync_before: str = ""
    sync_after: str = ""
    initiator: str = ""
    git_revision: str = ""

@dataclass
class SuccessRateMetrics:
    """Success rate metrics for a specific period"""
    app_name: str
    namespace: str
    total_deployments: int
    successful_deployments: int
    failed_deployments: int
    success_rate: float
    avg_deployment_time: float
    fastest_deployment: float
    slowest_deployment: float
    mttr_minutes: float  # Mean Time To Recovery
    deployment_frequency: float  # Deployments per day

@dataclass
class TrendPoint:
    """A point in time for trend analysis"""
    timestamp: datetime
    success_rate: float
    deployment_count: int
    avg_deployment_time: float
    failure_rate: float

class DeploymentSuccessAnalyzer:
    """Analyzer for deployment success rates and trends"""
    
    def __init__(self):
        self.checker = ApplicationStatusChecker()
        self.deployment_events = []
        self.historical_snapshots = []
        self.success_metrics = {}
        self.trend_data = defaultdict(list)
        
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
    
    def extract_real_deployment_events(self, apps: List[Dict]) -> List[DeploymentEvent]:
        """Extract real deployment events from ArgoCD applications"""
        events = []
        
        print(f"🔍 Extracting real deployment data from {len(apps)} applications...")
        
        for i, app in enumerate(apps):
            if i % 50 == 0:
                print(f"   Processing app {i+1}/{len(apps)}...")
                
            app_name = app['metadata']['name']
            namespace = app['metadata'].get('namespace', 'default')
            
            try:
                # Extract deployment events from ArgoCD history
                history_events = self._extract_from_history(app, app_name, namespace)
                events.extend(history_events)
                
                # Extract current operation state
                operation_events = self._extract_from_operation_state(app, app_name, namespace)
                events.extend(operation_events)
                
            except Exception as e:
                print(f"⚠️  Error processing {app_name}: {e}")
                continue
        
        # Sort events by timestamp
        events.sort(key=lambda x: x.timestamp)
        return events
    
    def _extract_from_history(self, app: Dict, app_name: str, namespace: str) -> List[DeploymentEvent]:
        """Extract deployment events from ArgoCD application history"""
        events = []
        
        history = app.get('status', {}).get('history', [])
        if not history:
            return events
        
        for hist_entry in history:
            try:
                # Parse deployment timing
                deploy_started = hist_entry.get('deployStartedAt')
                deploy_finished = hist_entry.get('deployedAt')
                
                if not deploy_started or not deploy_finished:
                    continue
                
                start_time = datetime.fromisoformat(deploy_started.replace('Z', '+00:00'))
                finish_time = datetime.fromisoformat(deploy_finished.replace('Z', '+00:00'))
                duration = (finish_time - start_time).total_seconds() / 60.0  # minutes
                
                # Get initiator
                initiator = hist_entry.get('initiatedBy', {}).get('username', 'unknown')
                git_revision = hist_entry.get('revisions', ['unknown'])[0][:8] if hist_entry.get('revisions') else 'unknown'
                
                # Determine success/failure based on current app status and history
                # If this is the latest deployment and app is healthy, it's successful
                is_latest = hist_entry == history[-1] if history else False
                current_health = app.get('status', {}).get('health', {}).get('status', 'Unknown')
                current_sync = app.get('status', {}).get('sync', {}).get('status', 'Unknown')
                
                # Check last operation state to catch deployment failures
                operation_state = app.get('status', {}).get('operationState', {})
                last_operation_failed = operation_state.get('phase') == 'Failed' if operation_state else False
                
                # Enhanced success logic: 
                # - Latest deployment must be Healthy AND not have failed operation
                # - Older deployments are considered successful if completed
                is_successful = False
                if is_latest:
                    is_successful = (current_health == 'Healthy' and not last_operation_failed)
                else:
                    is_successful = True  # Historical deployments assumed successful if completed
                
                # Create deployment start event
                start_event = DeploymentEvent(
                    timestamp=start_time,
                    app_name=app_name,
                    namespace=namespace,
                    event_type='deployment_start',
                    health_before='Unknown',  # Historical data doesn't have before state
                    sync_before='Unknown',
                    initiator=initiator,
                    git_revision=git_revision
                )
                events.append(start_event)
                
                # Create deployment completion event
                completion_event = DeploymentEvent(
                    timestamp=finish_time,
                    app_name=app_name,
                    namespace=namespace,
                    event_type='deployment_success' if is_successful else 'deployment_failed',
                    duration_minutes=duration,
                    health_before='Unknown',
                    health_after=current_health if is_latest else 'Unknown',
                    sync_before='Unknown',
                    sync_after=current_sync if is_latest else 'Unknown',
                    initiator=initiator,
                    git_revision=git_revision
                )
                events.append(completion_event)
                
            except Exception as e:
                print(f"⚠️  Error parsing history entry for {app_name}: {e}")
                continue
        
        return events
    
    def _extract_from_operation_state(self, app: Dict, app_name: str, namespace: str) -> List[DeploymentEvent]:
        """Extract deployment events from current operation state"""
        events = []
        
        operation_state = app.get('status', {}).get('operationState', {})
        if not operation_state:
            return events
        
        try:
            # Parse operation timing
            started_at = operation_state.get('startedAt')
            finished_at = operation_state.get('finishedAt')
            
            if not started_at:
                return events
            
            start_time = datetime.fromisoformat(started_at.replace('Z', '+00:00'))
            
            # Get operation details
            operation = operation_state.get('operation', {})
            initiator = operation.get('initiatedBy', {}).get('username', 'unknown')
            phase = operation_state.get('phase', 'Unknown')
            
            # Get revision from sync sources
            sources = operation.get('sync', {}).get('sources', [])
            git_revision = 'unknown'
            if sources and len(sources) > 0:
                revisions = operation_state.get('syncResult', {}).get('revisions', [])
                if revisions:
                    git_revision = revisions[0][:8]
            
            # Current app status
            current_health = app.get('status', {}).get('health', {}).get('status', 'Unknown')
            current_sync = app.get('status', {}).get('sync', {}).get('status', 'Unknown')
            
            # Create deployment start event
            start_event = DeploymentEvent(
                timestamp=start_time,
                app_name=app_name,
                namespace=namespace,
                event_type='deployment_start',
                health_before='Unknown',
                sync_before='Unknown',
                initiator=initiator,
                git_revision=git_revision
            )
            events.append(start_event)
            
            # If operation is finished, create completion event
            if finished_at:
                finish_time = datetime.fromisoformat(finished_at.replace('Z', '+00:00'))
                duration = (finish_time - start_time).total_seconds() / 60.0  # minutes
                
                # Determine success based on phase and current health
                # Even if phase shows 'Succeeded', check if current health is actually good
                phase_successful = phase in ['Succeeded', 'Running']
                health_good = current_health in ['Healthy', 'Progressing']
                
                # More strict success criteria: both phase and health must be good
                is_successful = phase_successful and health_good
                
                completion_event = DeploymentEvent(
                    timestamp=finish_time,
                    app_name=app_name,
                    namespace=namespace,
                    event_type='deployment_success' if is_successful else 'deployment_failed',
                    duration_minutes=duration,
                    health_before='Unknown',
                    health_after=current_health,
                    sync_before='Unknown',
                    sync_after=current_sync,
                    initiator=initiator,
                    git_revision=git_revision
                )
                events.append(completion_event)
            
        except Exception as e:
            print(f"⚠️  Error parsing operation state for {app_name}: {e}")
        
        return events
    
    def detect_hidden_deployment_failures(self, apps: List[Dict], time_window_days: int = None) -> List[Dict]:
        """
        Detect applications that appear healthy but have failed deployment operations
        This catches cases like promotion-limitedduration where status=Healthy but last sync failed
        
        Args:
            apps: List of ArgoCD applications
            time_window_days: If specified, only check apps with recent deployment activity
        """
        from datetime import timezone
        hidden_failures = []
        
        # If time window specified, filter to apps with recent activity
        if time_window_days:
            cutoff_time = datetime.now(timezone.utc) - timedelta(days=time_window_days)
            recent_apps = []
            
            for app in apps:
                # Check if app has recent deployment activity
                has_recent_activity = False
                
                # Check history for recent deployments
                history = app.get('status', {}).get('history', [])
                for hist_entry in history:
                    deploy_time = hist_entry.get('deployedAt')
                    if deploy_time:
                        try:
                            deploy_timestamp = datetime.fromisoformat(deploy_time.replace('Z', '+00:00'))
                            if deploy_timestamp >= cutoff_time:
                                has_recent_activity = True
                                break
                        except:
                            continue
                
                # Check operation state for recent activity
                if not has_recent_activity:
                    operation_state = app.get('status', {}).get('operationState', {})
                    if operation_state:
                        started_at = operation_state.get('startedAt')
                        if started_at:
                            try:
                                start_time = datetime.fromisoformat(started_at.replace('Z', '+00:00'))
                                if start_time >= cutoff_time:
                                    has_recent_activity = True
                            except:
                                pass
                
                if has_recent_activity:
                    recent_apps.append(app)
            
            apps = recent_apps
            print(f"🔍 Hidden failure detection: Checking {len(apps)} apps with recent activity (last {time_window_days} days)")
        
        for app in apps:
            app_name = app['metadata']['name']
            namespace = app['metadata'].get('namespace', 'default')
            
            # Get current status
            status = app.get('status', {})
            health_status = status.get('health', {}).get('status', 'Unknown')
            sync_status = status.get('sync', {}).get('status', 'Unknown')
            
            # Check operation state for failures
            operation_state = status.get('operationState', {})
            if operation_state:
                phase = operation_state.get('phase', 'Unknown')
                message = operation_state.get('message', '')
                started_at = operation_state.get('startedAt')
                finished_at = operation_state.get('finishedAt')
                
                # Detect contradiction: appears healthy but operation failed
                appears_healthy = health_status in ['Healthy', 'Progressing'] and sync_status in ['Synced', 'OutOfSync']
                operation_failed = phase == 'Failed'
                
                if appears_healthy and operation_failed:
                    failure_info = {
                        'app_name': app_name,
                        'namespace': namespace,
                        'health_status': health_status,
                        'sync_status': sync_status,
                        'operation_phase': phase,
                        'failure_message': message,
                        'started_at': started_at,
                        'finished_at': finished_at,
                        'failure_type': 'hidden_deployment_failure',
                        'severity': 'HIGH'
                    }
                    hidden_failures.append(failure_info)
        
        return hidden_failures
    
    def calculate_success_metrics(self, events: List[DeploymentEvent], time_window_days: int = 7) -> Dict[str, SuccessRateMetrics]:
        """Calculate success rate metrics for each application"""
        from datetime import timezone
        cutoff_time = datetime.now(timezone.utc) - timedelta(days=time_window_days)
        recent_events = [e for e in events if e.timestamp >= cutoff_time]
        
        # Group events by application
        app_events = defaultdict(list)
        for event in recent_events:
            if event.event_type in ['deployment_success', 'deployment_failed']:
                app_events[f"{event.namespace}/{event.app_name}"].append(event)
        
        metrics = {}
        for app_key, app_event_list in app_events.items():
            if not app_event_list:
                continue
                
            app_name = app_event_list[0].app_name
            namespace = app_event_list[0].namespace
            
            total_deployments = len(app_event_list)
            successful_deployments = len([e for e in app_event_list if e.event_type == 'deployment_success'])
            failed_deployments = total_deployments - successful_deployments
            
            success_rate = (successful_deployments / total_deployments * 100) if total_deployments > 0 else 0.0
            
            # Calculate timing metrics
            durations = [e.duration_minutes for e in app_event_list if e.duration_minutes > 0]
            avg_deployment_time = statistics.mean(durations) if durations else 0.0
            fastest_deployment = min(durations) if durations else 0.0
            slowest_deployment = max(durations) if durations else 0.0
            
            # Calculate MTTR (Mean Time To Recovery) for failed deployments
            failed_events = [e for e in app_event_list if e.event_type == 'deployment_failed']
            mttr = statistics.mean([e.duration_minutes for e in failed_events]) if failed_events else 0.0
            
            # Calculate deployment frequency
            time_span_days = time_window_days
            deployment_frequency = total_deployments / time_span_days if time_span_days > 0 else 0.0
            
            metrics[app_key] = SuccessRateMetrics(
                app_name=app_name,
                namespace=namespace,
                total_deployments=total_deployments,
                successful_deployments=successful_deployments,
                failed_deployments=failed_deployments,
                success_rate=success_rate,
                avg_deployment_time=avg_deployment_time,
                fastest_deployment=fastest_deployment,
                slowest_deployment=slowest_deployment,
                mttr_minutes=mttr,
                deployment_frequency=deployment_frequency
            )
        
        return metrics
    
    def analyze_success_trends(self, events: List[DeploymentEvent], days_back: int = 7) -> Dict[str, List[TrendPoint]]:
        """Analyze success rate trends over time"""
        from datetime import timezone
        trends = defaultdict(list)
        current_time = datetime.now(timezone.utc)
        
        # Create daily trend points
        for day_offset in range(days_back, 0, -1):
            day_start = current_time - timedelta(days=day_offset)
            day_end = day_start + timedelta(days=1)
            
            # Get events for this day
            day_events = [e for e in events if day_start <= e.timestamp < day_end 
                         and e.event_type in ['deployment_success', 'deployment_failed']]
            
            # Group by application
            app_day_events = defaultdict(list)
            for event in day_events:
                app_key = f"{event.namespace}/{event.app_name}"
                app_day_events[app_key].append(event)
            
            # Calculate metrics for each app for this day
            for app_key, app_events in app_day_events.items():
                if not app_events:
                    continue
                
                total_deployments = len(app_events)
                successful_deployments = len([e for e in app_events if e.event_type == 'deployment_success'])
                success_rate = (successful_deployments / total_deployments * 100) if total_deployments > 0 else 0.0
                failure_rate = 100.0 - success_rate
                
                durations = [e.duration_minutes for e in app_events if e.duration_minutes > 0]
                avg_deployment_time = statistics.mean(durations) if durations else 0.0
                
                trend_point = TrendPoint(
                    timestamp=day_start,
                    success_rate=success_rate,
                    deployment_count=total_deployments,
                    avg_deployment_time=avg_deployment_time,
                    failure_rate=failure_rate
                )
                
                trends[app_key].append(trend_point)
        
        return dict(trends)
    
    def detect_success_rate_regressions(self, trends: Dict[str, List[TrendPoint]], threshold: float = 10.0) -> Dict[str, Dict]:
        """Detect applications with declining success rates"""
        regressions = {}
        
        for app_key, trend_points in trends.items():
            if len(trend_points) < 3:
                continue
            
            # Compare recent success rate with baseline
            recent_points = trend_points[-3:]  # Last 3 days
            baseline_points = trend_points[:3] if len(trend_points) >= 6 else trend_points[:-3]
            
            if not baseline_points:
                continue
            
            recent_avg = statistics.mean([p.success_rate for p in recent_points])
            baseline_avg = statistics.mean([p.success_rate for p in baseline_points])
            
            decline = baseline_avg - recent_avg
            
            if decline >= threshold:
                app_name = app_key.split('/')[-1]
                regressions[app_key] = {
                    'app_name': app_name,
                    'baseline_success_rate': baseline_avg,
                    'recent_success_rate': recent_avg,
                    'decline_percentage': decline,
                    'severity': 'Critical' if decline >= 20 else 'Warning',
                    'recent_failures': sum([p.deployment_count - (p.deployment_count * p.success_rate / 100) 
                                          for p in recent_points])
                }
        
        return regressions
    
    def generate_success_report(self, metrics: Dict[str, SuccessRateMetrics], 
                               trends: Dict[str, List[TrendPoint]], 
                               regressions: Dict[str, Dict],
                               hidden_failures: List[Dict] = None) -> Dict:
        """Generate comprehensive success rate report"""
        
        # Overall statistics
        all_metrics = list(metrics.values())
        total_deployments = sum([m.total_deployments for m in all_metrics])
        total_successful = sum([m.successful_deployments for m in all_metrics])
        overall_success_rate = (total_successful / total_deployments * 100) if total_deployments > 0 else 0.0
        
        # Top performers and problematic apps
        sorted_by_success = sorted(all_metrics, key=lambda x: x.success_rate, reverse=True)
        top_performers = sorted_by_success[:5]
        problematic_apps = sorted_by_success[-5:]
        
        # Fastest and slowest deployments
        sorted_by_speed = sorted(all_metrics, key=lambda x: x.avg_deployment_time)
        fastest_apps = sorted_by_speed[:5]
        slowest_apps = sorted_by_speed[-5:]
        
        # Most active applications
        sorted_by_frequency = sorted(all_metrics, key=lambda x: x.deployment_frequency, reverse=True)
        most_active = sorted_by_frequency[:5]
        
        # Get analysis period from report context or default
        analysis_days = getattr(self, '_analysis_days', 45)
        
        # Add namespace and configuration info
        target_namespace = getattr(self, '_target_namespace', None)
        
        report = {
            'timestamp': datetime.now().isoformat(),
            'analysis_period_days': analysis_days,
            'target_namespace': target_namespace,
            'scope': f"Namespace: {target_namespace}" if target_namespace else "All Namespaces",
            'summary': {
                'total_applications': len(metrics),
                'total_deployments': total_deployments,
                'successful_deployments': total_successful,
                'failed_deployments': total_deployments - total_successful,
                'overall_success_rate': round(overall_success_rate, 2),
                'applications_with_regressions': len(regressions)
            },
            'top_performers': [
                {
                    'app_name': m.app_name,
                    'namespace': m.namespace,
                    'success_rate': round(m.success_rate, 2),
                    'total_deployments': m.total_deployments,
                    'avg_deployment_time': round(m.avg_deployment_time, 2)
                } for m in top_performers
            ],
            'problematic_applications': [
                {
                    'app_name': m.app_name,
                    'namespace': m.namespace,
                    'success_rate': round(m.success_rate, 2),
                    'failed_deployments': m.failed_deployments,
                    'mttr_minutes': round(m.mttr_minutes, 2)
                } for m in problematic_apps if m.success_rate < 90
            ],
            'fastest_deployments': [
                {
                    'app_name': m.app_name,
                    'namespace': m.namespace,
                    'avg_deployment_time': round(m.avg_deployment_time, 2),
                    'fastest_deployment': round(m.fastest_deployment, 2),
                    'success_rate': round(m.success_rate, 2)
                } for m in fastest_apps
            ],
            'slowest_deployments': [
                {
                    'app_name': m.app_name,
                    'namespace': m.namespace,
                    'avg_deployment_time': round(m.avg_deployment_time, 2),
                    'slowest_deployment': round(m.slowest_deployment, 2),
                    'success_rate': round(m.success_rate, 2)
                } for m in slowest_apps
            ],
            'most_active_applications': [
                {
                    'app_name': m.app_name,
                    'namespace': m.namespace,
                    'deployment_frequency': round(m.deployment_frequency, 2),
                    'total_deployments': m.total_deployments,
                    'success_rate': round(m.success_rate, 2)
                } for m in most_active
            ],
            'success_rate_regressions': dict(regressions),
            'hidden_deployment_failures': hidden_failures or [],
            'recommendations': self._generate_recommendations(metrics, regressions, hidden_failures)
        }
        
        return report
    
    def _generate_recommendations(self, metrics: Dict[str, SuccessRateMetrics], 
                                regressions: Dict[str, Dict],
                                hidden_failures: List[Dict] = None) -> List[str]:
        """Generate actionable recommendations based on success rate analysis"""
        recommendations = []
        
        all_metrics = list(metrics.values())
        
        # Overall success rate recommendations
        overall_success = statistics.mean([m.success_rate for m in all_metrics]) if all_metrics else 0
        if overall_success < 85:
            recommendations.append("🚨 Overall success rate is below 85%. Consider implementing deployment validation and rollback strategies.")
        
        # Slow deployment recommendations
        slow_apps = [m for m in all_metrics if m.avg_deployment_time > 15]
        if slow_apps:
            recommendations.append(f"⏱️ {len(slow_apps)} applications have deployment times >15min. Review deployment pipelines and resource allocation.")
        
        # High failure rate recommendations
        problematic_apps = [m for m in all_metrics if m.success_rate < 80]
        if problematic_apps:
            recommendations.append(f"🔴 {len(problematic_apps)} applications have success rates <80%. Implement pre-deployment testing and validation.")
        
        # Regression recommendations
        if regressions:
            critical_regressions = [r for r in regressions.values() if r['severity'] == 'Critical']
            if critical_regressions:
                recommendations.append(f"🚨 {len(critical_regressions)} applications show critical success rate decline (>20%). Immediate investigation required.")
        
        # MTTR recommendations
        high_mttr_apps = [m for m in all_metrics if m.mttr_minutes > 30]
        if high_mttr_apps:
            recommendations.append(f"🩺 {len(high_mttr_apps)} applications have MTTR >30min. Improve rollback procedures and monitoring.")
        
        # Deployment frequency recommendations
        low_frequency_apps = [m for m in all_metrics if m.deployment_frequency < 0.5]  # Less than 1 deployment per 2 days
        if len(low_frequency_apps) > len(all_metrics) * 0.3:  # If >30% of apps have low frequency
            recommendations.append("📈 Many applications have low deployment frequency. Consider implementing CI/CD automation.")
        
        # Hidden failure recommendations
        if hidden_failures:
            recommendations.append(f"🎭 {len(hidden_failures)} applications have hidden deployment failures (appear healthy but operation failed). Review ArgoCD operation logs.")
        
        return recommendations
    
    def display_success_analysis(self, report: Dict):
        """Display comprehensive success rate analysis"""
        print("🎯 DEPLOYMENT SUCCESS RATE ANALYSIS")
        print("=" * 50)
        
        # Summary
        summary = report['summary']
        print(f"\n📊 OVERALL SUMMARY")
        print("-" * 25)
        print(f"Analysis Scope      : {report['scope']}")
        print(f"Analysis Period     : {report['analysis_period_days']} days")
        print(f"Total Applications  : {summary['total_applications']}")
        print(f"Total Deployments   : {summary['total_deployments']}")
        print(f"Successful         : {summary['successful_deployments']} ({summary['overall_success_rate']}%)")
        print(f"Failed             : {summary['failed_deployments']}")
        print(f"Regressions Found   : {summary['applications_with_regressions']}")
        
        # Success rate indicator
        success_rate = summary['overall_success_rate']
        if success_rate >= 95:
            indicator = "🟢 Excellent"
        elif success_rate >= 85:
            indicator = "🟡 Good"
        elif success_rate >= 70:
            indicator = "🟠 Needs Improvement"
        else:
            indicator = "🔴 Critical"
        
        print(f"Overall Health      : {indicator}")
        
        # Top performers
        if report['top_performers']:
            print(f"\n🏆 TOP PERFORMING APPLICATIONS")
            print("-" * 35)
            for app in report['top_performers']:
                print(f"  ✅ {app['app_name']:<25} Success: {app['success_rate']:5.1f}% | Deployments: {app['total_deployments']:2d} | Avg Time: {app['avg_deployment_time']:4.1f}min")
        else:
            print(f"\n🏆 TOP PERFORMING APPLICATIONS")
            print("-" * 35)
            print(f"  📭 No deployment activity found in the last {report['analysis_period_days']} days")
        
        # Problematic applications
        if report['problematic_applications']:
            print(f"\n🚨 PROBLEMATIC APPLICATIONS")
            print("-" * 30)
            for app in report['problematic_applications']:
                print(f"  ❌ {app['app_name']:<25} Success: {app['success_rate']:5.1f}% | Failures: {app['failed_deployments']:2d} | MTTR: {app['mttr_minutes']:4.1f}min")
        
        # Success rate regressions
        if report['success_rate_regressions']:
            print(f"\n📉 SUCCESS RATE REGRESSIONS")
            print("-" * 32)
            for app_key, regression in report['success_rate_regressions'].items():
                severity_icon = "🚨" if regression['severity'] == 'Critical' else "⚠️"
                print(f"  {severity_icon} {regression['app_name']:<25} Decline: {regression['decline_percentage']:5.1f}% ({regression['baseline_success_rate']:4.1f}% → {regression['recent_success_rate']:4.1f}%)")
        
        # Performance insights
        print(f"\n⚡ DEPLOYMENT PERFORMANCE")
        print("-" * 28)
        if report['fastest_deployments']:
            print("  🚀 FASTEST DEPLOYMENTS:")
            for app in report['fastest_deployments'][:3]:
                print(f"    {app['app_name']:<25} Avg: {app['avg_deployment_time']:4.1f}min | Best: {app['fastest_deployment']:4.1f}min")
            
            print("  🐌 SLOWEST DEPLOYMENTS:")
            for app in report['slowest_deployments'][:3]:
                print(f"    {app['app_name']:<25} Avg: {app['avg_deployment_time']:4.1f}min | Worst: {app['slowest_deployment']:4.1f}min")
        else:
            print(f"  📭 No deployment performance data available for the last {report['analysis_period_days']} days")
        
        # Activity insights
        print(f"\n📈 DEPLOYMENT ACTIVITY")
        print("-" * 22)
        if report['most_active_applications']:
            for app in report['most_active_applications'][:5]:
                print(f"  🔄 {app['app_name']:<25} Frequency: {app['deployment_frequency']:4.1f}/day | Total: {app['total_deployments']:2d} | Success: {app['success_rate']:5.1f}%")
        else:
            print(f"  📭 No deployment activity found in the last {report['analysis_period_days']} days")
        
        # Hidden deployment failures
        if report.get('hidden_deployment_failures'):
            print(f"\n🎭 HIDDEN DEPLOYMENT FAILURES")
            print("-" * 32)
            for failure in report['hidden_deployment_failures']:
                print(f"  🚨 {failure['app_name']:<25} Status: {failure['health_status']}/{failure['sync_status']} | Operation: {failure['operation_phase']}")
                if failure.get('failure_message'):
                    print(f"      Message: {failure['failure_message'][:80]}...")
        
        # Recommendations
        if report['recommendations']:
            print(f"\n💡 RECOMMENDATIONS")
            print("-" * 18)
            for i, rec in enumerate(report['recommendations'], 1):
                print(f"  {i}. {rec}")
        
        print()
    
    def save_report(self, report: Dict, filename: str = None):
        """Save success rate report to file"""
        if not filename:
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            filename = f"reports/deployment_success_report_{timestamp}.json"
        
        # Ensure reports directory exists
        os.makedirs("reports", exist_ok=True)
        
        try:
            with open(filename, 'w') as f:
                json.dump(report, f, indent=2, default=str)
            print(f"📄 Success rate report saved to: {filename}")
        except Exception as e:
            print(f"❌ Error saving report: {e}")

def main():
    """Main function for testing deployment success analytics with real ArgoCD data"""
    import argparse
    
    # Parse command line arguments
    parser = argparse.ArgumentParser(description='ArgoCD Deployment Success Rate Analytics')
    parser.add_argument('--namespace', '-n', type=str, help='Analyze specific namespace only (e.g., rt)')
    parser.add_argument('--days', '-d', type=int, default=45, help='Analysis period in days (default: 45)')
    parser.add_argument('--list-namespaces', action='store_true', help='List all available namespaces and exit')
    
    args = parser.parse_args()
    
    print("🎯 Deployment Success Rate Analytics - REAL DATA Implementation")
    print("=" * 65)
    
    if args.namespace:
        print(f"🎯 Target Namespace: {args.namespace}")
    else:
        print("🌐 Analyzing ALL namespaces")
    
    print(f"📅 Analysis Period: {args.days} days")
    print()
    
    analyzer = DeploymentSuccessAnalyzer()
    
    # Authenticate
    print("🔐 Authenticating with ArgoCD...")
    if not analyzer.authenticate():
        print("❌ Authentication failed. Please check your credentials.")
        return
    
    print("✅ Authentication successful!")
    
    # Get applications for testing
    print("📡 Fetching applications...")
    try:
        analyzer.checker.test_permissions()
        apps = analyzer.checker.cached_applications or []
        print(f"✅ Found {len(apps)} applications")
        
        if not apps:
            print("❌ No applications found. Cannot proceed with analysis.")
            return
        
        # Filter by namespace if specified
        if args.namespace:
            print(f"🔍 Filtering applications by namespace: {args.namespace}")
            original_count = len(apps)
            apps = [app for app in apps if app['metadata'].get('namespace') == args.namespace]
            print(f"✅ Filtered to {len(apps)} applications (from {original_count} total)")
            
            if not apps:
                print(f"❌ No applications found in namespace '{args.namespace}'.")
                available_namespaces = list(set([app['metadata'].get('namespace', 'default') for app in analyzer.checker.cached_applications]))
                print(f"💡 Available namespaces: {', '.join(sorted(available_namespaces))}")
                return
        
        # List namespaces if requested
        if args.list_namespaces:
            namespaces = list(set([app['metadata'].get('namespace', 'default') for app in analyzer.checker.cached_applications]))
            print(f"\n📋 Available Namespaces ({len(namespaces)}):")
            print("-" * 40)
            for ns in sorted(namespaces):
                ns_apps = [app for app in analyzer.checker.cached_applications if app['metadata'].get('namespace') == ns]
                print(f"  📁 {ns:<30} ({len(ns_apps)} applications)")
            return
        
    except Exception as e:
        print(f"❌ Error fetching applications: {e}")
        return
    
    # Extract real deployment events from ArgoCD
    print("📊 Extracting real deployment events from ArgoCD...")
    events = analyzer.extract_real_deployment_events(apps)
    print(f"✅ Extracted {len(events)} real deployment events from ArgoCD")
    
    # Calculate success metrics (use configurable days to capture real data)
    print("📊 Calculating success rate metrics...")
    metrics = analyzer.calculate_success_metrics(events, time_window_days=args.days)
    print(f"✅ Analyzed {len(metrics)} applications")
    
    # Analyze trends
    print("📈 Analyzing success rate trends...")
    trends = analyzer.analyze_success_trends(events, days_back=args.days)
    print(f"✅ Generated trend data for {len(trends)} applications")
    
    # Detect regressions
    print("🔍 Detecting success rate regressions...")
    regressions = analyzer.detect_success_rate_regressions(trends)
    print(f"✅ Found {len(regressions)} applications with success rate regressions")
    
    # Detect hidden deployment failures
    print("🎭 Detecting hidden deployment failures...")
    hidden_failures = analyzer.detect_hidden_deployment_failures(apps, time_window_days=args.days)
    print(f"✅ Found {len(hidden_failures)} applications with hidden deployment failures")
    
    # Generate comprehensive report
    print("📝 Generating comprehensive success rate report...")
    analyzer._analysis_days = args.days  # Pass days to report generation
    analyzer._target_namespace = args.namespace  # Pass namespace info
    report = analyzer.generate_success_report(metrics, trends, regressions, hidden_failures)
    
    # Display analysis
    analyzer.display_success_analysis(report)
    
    # Save report
    analyzer.save_report(report)
    
    print("\n✅ Deployment Success Rate Analytics test completed!")

if __name__ == "__main__":
    main()
