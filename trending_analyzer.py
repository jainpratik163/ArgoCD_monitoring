#!/usr/bin/env python3
"""
Real Data Historical & Trending Analysis for ArgoCD Applications
Uses actual ArgoCD data to show trending insights
"""

import os
import sys
import time
import json
from datetime import datetime, timedelta
from collections import defaultdict, deque
from dotenv import load_dotenv

# Add current directory to path
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

# Load environment variables
load_dotenv()

# Import our existing modules
from app_status_checker import ApplicationStatusChecker

class RealDataTrendingAnalyzer:
    def __init__(self):
        self.checker = ApplicationStatusChecker()
        self.historical_snapshots = []
        self.collection_interval = 30  # seconds between snapshots
        self.max_snapshots = 200  # Keep last 200 snapshots (~100 minutes of data)
        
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
    
    def get_available_namespaces(self):
        """Get list of available namespaces and their app counts"""
        try:
            self.checker.test_permissions()  # Refresh data
            apps = self.checker.cached_applications
            
            if not apps:
                return {}
            
            namespace_counts = defaultdict(int)
            for app in apps:
                namespace = app['metadata'].get('namespace', 'default')
                namespace_counts[namespace] += 1
            
            return dict(namespace_counts)
            
        except Exception as e:
            print(f"Error getting namespaces: {e}")
            return {}
    
    def collect_snapshot(self, target_namespaces=None):
        """Collect a single snapshot of applications from specified namespaces"""
        try:
            # Get fresh data
            self.checker.test_permissions()  # This refreshes cached_applications
            apps = self.checker.cached_applications
            
            if not apps:
                return None
                
            snapshot = {
                'timestamp': datetime.now(),
                'apps': {}
            }
            
            filtered_count = 0
            for app in apps:
                app_name = app['metadata']['name']
                namespace = app['metadata'].get('namespace', 'default')
                
                # Filter by namespace if specified
                if target_namespaces and namespace not in target_namespaces:
                    continue
                
                filtered_count += 1
                key = f"{namespace}/{app_name}"
                
                # Extract current status
                health_status = app.get('status', {}).get('health', {}).get('status', 'Unknown')
                sync_status = app.get('status', {}).get('sync', {}).get('status', 'Unknown')
                
                snapshot['apps'][key] = {
                    'name': app_name,
                    'namespace': namespace,
                    'health': health_status,
                    'sync': sync_status,
                    'repo': app.get('spec', {}).get('source', {}).get('repoURL', ''),
                    'last_sync': app.get('status', {}).get('operationState', {}).get('finishedAt', '')
                }
            
            return snapshot
            
        except Exception as e:
            print(f"Error collecting snapshot: {e}")
            return None
    
    def collect_historical_data(self, duration_minutes=60, interval_seconds=30, target_namespaces=None):
        """Collect historical data for the specified duration"""
        if target_namespaces:
            print(f"🔄 Collecting real-time data for {duration_minutes} minutes from namespaces: {', '.join(target_namespaces)}")
        else:
            print(f"🔄 Collecting real-time data for {duration_minutes} minutes from ALL namespaces...")
        print(f"📊 Taking snapshots every {interval_seconds} seconds")
        print("⏳ This will give us actual trending data from your ArgoCD environment")
        print()
        
        snapshots_to_collect = (duration_minutes * 60) // interval_seconds
        
        for i in range(snapshots_to_collect):
            snapshot = self.collect_snapshot(target_namespaces)
            if snapshot:
                self.historical_snapshots.append(snapshot)
                
                # Keep only the most recent snapshots
                if len(self.historical_snapshots) > self.max_snapshots:
                    self.historical_snapshots.pop(0)
                
                # Progress indicator
                progress = (i + 1) / snapshots_to_collect * 100
                apps_count = len(snapshot['apps'])
                print(f"\r📈 Progress: {progress:5.1f}% | Snapshot {i+1:3d}/{snapshots_to_collect} | Apps: {apps_count:3d} | Time: {snapshot['timestamp'].strftime('%H:%M:%S')}", end='', flush=True)
            
            if i < snapshots_to_collect - 1:  # Don't sleep after last iteration
                time.sleep(interval_seconds)
        
        print("\n✅ Data collection complete!")
        print()
    
    def analyze_real_trends(self):
        """Analyze trends from real collected data"""
        if len(self.historical_snapshots) < 2:
            print("❌ Not enough historical data for analysis")
            return
        
        print("🔍 REAL ARGOCD APPLICATIONS - HISTORICAL & TRENDING ANALYSIS")
        print("=" * 70)
        
        # Get time range
        start_time = self.historical_snapshots[0]['timestamp']
        end_time = self.historical_snapshots[-1]['timestamp']
        duration = end_time - start_time
        
        print(f"📅 Analysis Period: {start_time.strftime('%H:%M:%S')} to {end_time.strftime('%H:%M:%S')}")
        print(f"⏱️  Duration: {duration.total_seconds()/60:.1f} minutes")
        print(f"📊 Snapshots: {len(self.historical_snapshots)}")
        print()
        
        # Track all apps and their changes
        all_apps = set()
        for snapshot in self.historical_snapshots:
            all_apps.update(snapshot['apps'].keys())
        
        print(f"🎯 Applications Monitored: {len(all_apps)}")
        print()
        
        # Analyze each application
        app_analysis = {}
        status_changes_detected = 0
        apps_with_issues = 0
        
        for app_key in all_apps:
            app_data = []
            
            # Collect all data points for this app
            for snapshot in self.historical_snapshots:
                if app_key in snapshot['apps']:
                    app_info = snapshot['apps'][app_key]
                    app_data.append({
                        'timestamp': snapshot['timestamp'],
                        'health': app_info['health'],
                        'sync': app_info['sync'],
                        'name': app_info['name'],
                        'namespace': app_info['namespace']
                    })
            
            if len(app_data) < 2:
                continue
                
            # Analyze status changes
            health_changes = 0
            sync_changes = 0
            prev_health = None
            prev_sync = None
            current_status = app_data[-1]  # Latest status
            
            degraded_periods = []
            progressing_periods = []
            
            for point in app_data:
                # Count health changes
                if prev_health and prev_health != point['health']:
                    health_changes += 1
                    status_changes_detected += 1
                    
                # Count sync changes  
                if prev_sync and prev_sync != point['sync']:
                    sync_changes += 1
                
                prev_health = point['health']
                prev_sync = point['sync']
            
            # Calculate health percentage
            healthy_count = len([p for p in app_data if p['health'] == 'Healthy'])
            health_percentage = (healthy_count / len(app_data)) * 100 if app_data else 0
            
            # Check if app had issues
            had_issues = any(p['health'] in ['Degraded', 'Progressing'] for p in app_data)
            if had_issues:
                apps_with_issues += 1
            
            app_analysis[app_key] = {
                'name': current_status['name'],
                'namespace': current_status['namespace'],
                'current_health': current_status['health'],
                'current_sync': current_status['sync'],
                'health_changes': health_changes,
                'sync_changes': sync_changes,
                'health_percentage': health_percentage,
                'data_points': len(app_data),
                'had_issues': had_issues,
                'latest_timestamp': app_data[-1]['timestamp']
            }
        
        # Summary Statistics
        print("📊 REAL-TIME ANALYSIS SUMMARY")
        print("-" * 40)
        print(f"  🔢 Total Applications: {len(all_apps)}")
        print(f"  ⚡ Total Status Changes: {status_changes_detected}")
        print(f"  🚨 Apps with Issues: {apps_with_issues}")
        print(f"  ✅ Stable Apps: {len(all_apps) - apps_with_issues}")
        print()
        
        # Current Status Distribution
        current_health_dist = defaultdict(int)
        current_sync_dist = defaultdict(int)
        
        for app_key, analysis in app_analysis.items():
            current_health_dist[analysis['current_health']] += 1
            current_sync_dist[analysis['current_sync']] += 1
        
        print("🎯 CURRENT STATUS DISTRIBUTION")
        print("-" * 40)
        print("  Health Status:")
        for status, count in sorted(current_health_dist.items()):
            percentage = (count / len(all_apps)) * 100
            icon = "🟢" if status == "Healthy" else ("🔴" if status == "Degraded" else ("🟡" if status == "Progressing" else "⚪"))
            print(f"    {icon} {status:<12} {count:>3} apps ({percentage:5.1f}%)")
        
        print("  Sync Status:")
        for status, count in sorted(current_sync_dist.items()):
            percentage = (count / len(all_apps)) * 100
            icon = "✅" if status == "Synced" else "🔄"
            print(f"    {icon} {status:<12} {count:>3} apps ({percentage:5.1f}%)")
        print()
        
        # Most Active Applications (those with changes)
        active_apps = [(k, v) for k, v in app_analysis.items() if v['health_changes'] > 0]
        active_apps.sort(key=lambda x: x[1]['health_changes'], reverse=True)
        
        if active_apps:
            print("⚡ MOST ACTIVE APPLICATIONS (During Collection Period)")
            print("-" * 40)
            for app_key, analysis in active_apps[:10]:  # Top 10
                health_icon = "🟢" if analysis['current_health'] == "Healthy" else ("🔴" if analysis['current_health'] == "Degraded" else "🟡")
                print(f"  {health_icon} {analysis['name']:<25} {analysis['health_changes']:>2} changes | {analysis['health_percentage']:>5.1f}% healthy | {analysis['namespace']}")
            print()
        else:
            print("✅ NO STATUS CHANGES DETECTED")
            print("-" * 40)
            print("  🎉 All applications remained stable during monitoring period!")
            print("  💡 This indicates a healthy, stable ArgoCD environment")
            print()
        
        # Applications with Issues
        problem_apps = [(k, v) for k, v in app_analysis.items() if v['health_percentage'] < 100]
        problem_apps.sort(key=lambda x: x[1]['health_percentage'])
        
        if problem_apps:
            print("🚨 APPLICATIONS WITH ISSUES")
            print("-" * 40)
            for app_key, analysis in problem_apps[:10]:  # Top 10 problematic
                health_icon = "🔴" if analysis['current_health'] == "Degraded" else ("🟡" if analysis['current_health'] == "Progressing" else "⚪")
                print(f"  {health_icon} {analysis['name']:<25} {analysis['health_percentage']:>5.1f}% healthy | Current: {analysis['current_health']} | {analysis['namespace']}")
            print()
        
        # Namespace Analysis
        namespace_stats = defaultdict(lambda: {'total': 0, 'healthy': 0, 'issues': 0})
        
        for app_key, analysis in app_analysis.items():
            ns = analysis['namespace']
            namespace_stats[ns]['total'] += 1
            if analysis['current_health'] == 'Healthy':
                namespace_stats[ns]['healthy'] += 1
            if analysis['had_issues']:
                namespace_stats[ns]['issues'] += 1
        
        print("🏠 NAMESPACE ANALYSIS")
        print("-" * 40)
        for ns, stats in sorted(namespace_stats.items()):
            health_rate = (stats['healthy'] / stats['total']) * 100 if stats['total'] > 0 else 0
            icon = "🟢" if health_rate > 95 else ("⚠️" if health_rate > 80 else "🚨")
            print(f"  {icon} {ns:<30} {stats['total']:>3} apps | {stats['healthy']:>3} healthy ({health_rate:5.1f}%) | {stats['issues']:>2} had issues")
        print()
        
        # Recommendations
        print("💡 RECOMMENDATIONS BASED ON REAL DATA")
        print("-" * 40)
        if status_changes_detected > 0:
            print(f"  🔍 Monitor the {len(active_apps)} applications that changed status")
        if apps_with_issues > 0:
            print(f"  🚨 Investigate {apps_with_issues} applications that experienced issues")
        if len(active_apps) == 0:
            print("  🎉 Excellent! No status changes detected - very stable environment")
            print("  📈 Consider running for longer periods to capture more data")
        
        most_problematic_ns = min(namespace_stats.items(), key=lambda x: x[1]['healthy']/x[1]['total'] if x[1]['total'] > 0 else 1)
        if most_problematic_ns[1]['issues'] > 0:
            print(f"  🏠 Focus attention on namespace: {most_problematic_ns[0]} ({most_problematic_ns[1]['issues']} issues)")
        
        print("=" * 70)
        
        # Enhanced analysis sections
        print()
        self.analyze_deployment_patterns()
        self.analyze_sync_patterns() 
        self.generate_recommendations()
        
        # Save detailed report
        report_file = self.save_analysis_report()
        print(f"📊 Complete analysis saved to {report_file}")
        print("=" * 70)
    
    def analyze_deployment_patterns(self):
        """Analyze deployment and recovery patterns"""
        print("🚀 DEPLOYMENT & RECOVERY PATTERNS")
        print("-" * 40)
        
        deployment_metrics = {}
        recovery_metrics = {}
        
        for app_key in set().union(*[snapshot['apps'].keys() for snapshot in self.historical_snapshots]):
            app_timeline = []
            
            # Build timeline for this app
            for snapshot in self.historical_snapshots:
                if app_key in snapshot['apps']:
                    app_info = snapshot['apps'][app_key]
                    app_timeline.append({
                        'timestamp': snapshot['timestamp'],
                        'health': app_info['health'],
                        'sync': app_info['sync']
                    })
            
            if len(app_timeline) < 3:
                continue
            
            # Analyze deployment patterns (Progressing periods)
            progressing_periods = []
            current_progressing_start = None
            
            # Analyze recovery patterns (Degraded to Healthy)
            recovery_periods = []
            current_degraded_start = None
            
            for point in app_timeline:
                # Track Progressing periods (deployments)
                if point['health'] == 'Progressing' and current_progressing_start is None:
                    current_progressing_start = point['timestamp']
                elif point['health'] != 'Progressing' and current_progressing_start:
                    duration = (point['timestamp'] - current_progressing_start).total_seconds() / 60
                    progressing_periods.append(duration)
                    current_progressing_start = None
                
                # Track Degraded to Healthy recovery
                if point['health'] == 'Degraded' and current_degraded_start is None:
                    current_degraded_start = point['timestamp']
                elif point['health'] == 'Healthy' and current_degraded_start:
                    duration = (point['timestamp'] - current_degraded_start).total_seconds() / 60
                    recovery_periods.append(duration)
                    current_degraded_start = None
            
            # Store metrics
            if progressing_periods:
                app_name = app_timeline[0].get('name', app_key.split('/')[-1])
                deployment_metrics[app_name] = {
                    'avg_deployment_time': sum(progressing_periods) / len(progressing_periods),
                    'max_deployment_time': max(progressing_periods),
                    'deployment_count': len(progressing_periods)
                }
            
            if recovery_periods:
                app_name = app_timeline[0].get('name', app_key.split('/')[-1])
                recovery_metrics[app_name] = {
                    'avg_recovery_time': sum(recovery_periods) / len(recovery_periods),
                    'max_recovery_time': max(recovery_periods),
                    'failure_count': len(recovery_periods)
                }
        
        # Display deployment metrics
        if deployment_metrics:
            print("  📦 DEPLOYMENT PERFORMANCE:")
            sorted_deployments = sorted(deployment_metrics.items(), 
                                      key=lambda x: x[1]['avg_deployment_time'], reverse=True)
            for app_name, metrics in sorted_deployments[:5]:
                print(f"    🔄 {app_name:<25} Avg: {metrics['avg_deployment_time']:4.1f}min | Max: {metrics['max_deployment_time']:4.1f}min | Count: {metrics['deployment_count']}")
        else:
            print("  📦 No deployment activity detected during monitoring period")
        
        print()
        
        # Display recovery metrics
        if recovery_metrics:
            print("  ⚡ FAILURE RECOVERY PERFORMANCE:")
            sorted_recoveries = sorted(recovery_metrics.items(), 
                                     key=lambda x: x[1]['avg_recovery_time'], reverse=True)
            for app_name, metrics in sorted_recoveries[:5]:
                print(f"    🩺 {app_name:<25} Avg: {metrics['avg_recovery_time']:4.1f}min | Max: {metrics['max_recovery_time']:4.1f}min | Failures: {metrics['failure_count']}")
        else:
            print("  ⚡ No failure recovery events detected during monitoring period")
        
        print()
    
    def analyze_sync_patterns(self):
        """Analyze sync behavior patterns"""
        print("🔄 SYNC BEHAVIOR ANALYSIS")
        print("-" * 40)
        
        sync_issues = {}
        sync_flapping = {}
        
        for app_key in set().union(*[snapshot['apps'].keys() for snapshot in self.historical_snapshots]):
            app_timeline = []
            
            # Build timeline for this app
            for snapshot in self.historical_snapshots:
                if app_key in snapshot['apps']:
                    app_info = snapshot['apps'][app_key]
                    app_timeline.append({
                        'timestamp': snapshot['timestamp'],
                        'sync': app_info['sync'],
                        'name': app_info.get('name', app_key.split('/')[-1])
                    })
            
            if len(app_timeline) < 3:
                continue
            
            # Count sync changes
            sync_changes = 0
            out_of_sync_periods = []
            current_out_of_sync_start = None
            
            prev_sync = None
            for point in app_timeline:
                # Count sync changes
                if prev_sync and prev_sync != point['sync']:
                    sync_changes += 1
                
                # Track out-of-sync periods
                if point['sync'] != 'Synced' and current_out_of_sync_start is None:
                    current_out_of_sync_start = point['timestamp']
                elif point['sync'] == 'Synced' and current_out_of_sync_start:
                    duration = (point['timestamp'] - current_out_of_sync_start).total_seconds() / 60
                    out_of_sync_periods.append(duration)
                    current_out_of_sync_start = None
                
                prev_sync = point['sync']
            
            app_name = app_timeline[0]['name']
            
            # Identify sync issues
            if out_of_sync_periods:
                sync_issues[app_name] = {
                    'avg_out_of_sync_time': sum(out_of_sync_periods) / len(out_of_sync_periods),
                    'max_out_of_sync_time': max(out_of_sync_periods),
                    'out_of_sync_count': len(out_of_sync_periods)
                }
            
            # Identify sync flapping
            if sync_changes > 2:  # More than 2 sync changes indicates potential flapping
                sync_flapping[app_name] = {
                    'sync_changes': sync_changes,
                    'changes_per_hour': sync_changes / (len(app_timeline) * 20 / 3600)  # Based on 20-second intervals
                }
        
        # Display sync issues
        if sync_issues:
            print("  🚨 APPLICATIONS WITH SYNC ISSUES:")
            sorted_sync_issues = sorted(sync_issues.items(), 
                                       key=lambda x: x[1]['avg_out_of_sync_time'], reverse=True)
            for app_name, metrics in sorted_sync_issues[:5]:
                print(f"    ❌ {app_name:<25} Avg: {metrics['avg_out_of_sync_time']:4.1f}min | Max: {metrics['max_out_of_sync_time']:4.1f}min | Events: {metrics['out_of_sync_count']}")
        else:
            print("  ✅ No significant sync issues detected")
        
        print()
        
        # Display sync flapping
        if sync_flapping:
            print("  ⚡ SYNC FLAPPING DETECTION:")
            sorted_flapping = sorted(sync_flapping.items(), 
                                   key=lambda x: x[1]['changes_per_hour'], reverse=True)
            for app_name, metrics in sorted_flapping[:5]:
                print(f"    🔄 {app_name:<25} Changes: {metrics['sync_changes']} | Rate: {metrics['changes_per_hour']:4.1f}/hour")
        else:
            print("  ✅ No sync flapping detected")
        
        print()
    
    def generate_recommendations(self):
        """Generate actionable recommendations based on analysis"""
        print("💡 ADVANCED RECOMMENDATIONS")
        print("-" * 40)
        
        # Analyze all data to generate smart recommendations
        total_apps = len(set().union(*[snapshot['apps'].keys() for snapshot in self.historical_snapshots]))
        
        # Calculate overall stability
        stable_apps = 0
        problematic_apps = 0
        
        for app_key in set().union(*[snapshot['apps'].keys() for snapshot in self.historical_snapshots]):
            app_health_states = []
            for snapshot in self.historical_snapshots:
                if app_key in snapshot['apps']:
                    app_health_states.append(snapshot['apps'][app_key]['health'])
            
            if app_health_states:
                healthy_ratio = app_health_states.count('Healthy') / len(app_health_states)
                if healthy_ratio > 0.95:
                    stable_apps += 1
                elif healthy_ratio < 0.8:
                    problematic_apps += 1
        
        stability_ratio = stable_apps / total_apps if total_apps > 0 else 0
        
        # Generate recommendations based on analysis
        if stability_ratio > 0.95:
            print("  🎉 EXCELLENT ENVIRONMENT HEALTH!")
            print("  📈 Consider extending monitoring periods to catch rare issues")
            print("  🔍 Focus on performance optimization and resource tuning")
        elif stability_ratio > 0.85:
            print("  ✅ GOOD ENVIRONMENT HEALTH")
            print(f"  🔧 Investigate {problematic_apps} applications with stability issues")
            print("  📊 Monitor deployment patterns for optimization opportunities")
        else:
            print("  ⚠️  ENVIRONMENT NEEDS ATTENTION")
            print(f"  🚨 {problematic_apps} applications require immediate investigation")
            print("  🔧 Review resource allocation and health check configurations")
            print("  📋 Consider implementing automated alerting for degraded applications")
        
        # Time-based recommendations
        collection_duration = (self.historical_snapshots[-1]['timestamp'] - 
                             self.historical_snapshots[0]['timestamp']).total_seconds() / 60
        
        if collection_duration < 10:
            print(f"  ⏱️  Consider longer monitoring periods (current: {collection_duration:.1f}min)")
            print("  📈 Extended monitoring reveals more patterns and trends")
        
        print()
    
    def save_analysis_report(self):
        """Save detailed analysis to file"""
        # Create reports directory if it doesn't exist
        reports_dir = "reports"
        os.makedirs(reports_dir, exist_ok=True)
        
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        filename = os.path.join(reports_dir, f"argocd_trending_report_{timestamp}.json")
        
        # Analyze all apps for report data
        all_apps = set().union(*[snapshot['apps'].keys() for snapshot in self.historical_snapshots])
        app_analysis = {}
        status_changes_detected = 0
        apps_with_issues = 0
        
        # Rebuild analysis data for report
        for app_key in all_apps:
            app_data = []
            
            # Collect all data points for this app
            for snapshot in self.historical_snapshots:
                if app_key in snapshot['apps']:
                    app_info = snapshot['apps'][app_key]
                    app_data.append({
                        'timestamp': snapshot['timestamp'],
                        'health': app_info['health'],
                        'sync': app_info['sync'],
                        'name': app_info['name'],
                        'namespace': app_info['namespace']
                    })
            
            if len(app_data) < 2:
                continue
                
            # Analyze status changes
            health_changes = 0
            sync_changes = 0
            prev_health = None
            prev_sync = None
            current_status = app_data[-1]  # Latest status
            
            for point in app_data:
                # Count health changes
                if prev_health and prev_health != point['health']:
                    health_changes += 1
                    status_changes_detected += 1
                    
                # Count sync changes  
                if prev_sync and prev_sync != point['sync']:
                    sync_changes += 1
                
                prev_health = point['health']
                prev_sync = point['sync']
            
            # Calculate health percentage
            healthy_count = len([p for p in app_data if p['health'] == 'Healthy'])
            health_percentage = (healthy_count / len(app_data)) * 100 if app_data else 0
            
            # Check if app had issues
            had_issues = any(p['health'] in ['Degraded', 'Progressing'] for p in app_data)
            if had_issues:
                apps_with_issues += 1
            
            app_analysis[app_key] = {
                'name': current_status['name'],
                'namespace': current_status['namespace'],
                'current_health': current_status['health'],
                'current_sync': current_status['sync'],
                'health_changes': health_changes,
                'sync_changes': sync_changes,
                'health_percentage': health_percentage,
                'data_points': len(app_data),
                'had_issues': had_issues,
                'timeline': [{'timestamp': p['timestamp'].isoformat(), 
                             'health': p['health'], 
                             'sync': p['sync']} for p in app_data]
            }
        
        # Current Status Distribution
        current_health_dist = defaultdict(int)
        current_sync_dist = defaultdict(int)
        
        for app_key, analysis in app_analysis.items():
            current_health_dist[analysis['current_health']] += 1
            current_sync_dist[analysis['current_sync']] += 1
        
        # Namespace Analysis
        namespace_stats = defaultdict(lambda: {'total': 0, 'healthy': 0, 'issues': 0, 'apps': []})
        
        for app_key, analysis in app_analysis.items():
            ns = analysis['namespace']
            namespace_stats[ns]['total'] += 1
            namespace_stats[ns]['apps'].append(analysis['name'])
            if analysis['current_health'] == 'Healthy':
                namespace_stats[ns]['healthy'] += 1
            if analysis['had_issues']:
                namespace_stats[ns]['issues'] += 1
        
        # Calculate stability ratio
        stable_apps = 0
        problematic_apps = 0
        
        for app_key in all_apps:
            app_health_states = []
            for snapshot in self.historical_snapshots:
                if app_key in snapshot['apps']:
                    app_health_states.append(snapshot['apps'][app_key]['health'])
            
            if app_health_states:
                healthy_ratio = app_health_states.count('Healthy') / len(app_health_states)
                if healthy_ratio > 0.95:
                    stable_apps += 1
                elif healthy_ratio < 0.8:
                    problematic_apps += 1
        
        stability_ratio = stable_apps / len(all_apps) if len(all_apps) > 0 else 0
        
        # Generate recommendations
        recommendations = []
        if stability_ratio > 0.95:
            recommendations.extend([
                "EXCELLENT ENVIRONMENT HEALTH!",
                "Consider extending monitoring periods to catch rare issues",
                "Focus on performance optimization and resource tuning"
            ])
        elif stability_ratio > 0.85:
            recommendations.extend([
                "GOOD ENVIRONMENT HEALTH",
                f"Investigate {problematic_apps} applications with stability issues",
                "Monitor deployment patterns for optimization opportunities"
            ])
        else:
            recommendations.extend([
                "ENVIRONMENT NEEDS ATTENTION",
                f"{problematic_apps} applications require immediate investigation",
                "Review resource allocation and health check configurations",
                "Consider implementing automated alerting for degraded applications"
            ])
        
        if status_changes_detected > 0:
            recommendations.append(f"Monitor applications that changed status during collection")
        if apps_with_issues > 0:
            recommendations.append(f"Investigate {apps_with_issues} applications that experienced issues")
        
        # Compile comprehensive report
        report = {
            'analysis_info': {
                'timestamp': timestamp,
                'collection_period': {
                    'start': self.historical_snapshots[0]['timestamp'].isoformat(),
                    'end': self.historical_snapshots[-1]['timestamp'].isoformat(),
                    'duration_minutes': (self.historical_snapshots[-1]['timestamp'] - 
                                       self.historical_snapshots[0]['timestamp']).total_seconds() / 60,
                    'snapshots_count': len(self.historical_snapshots)
                }
            },
            'summary_stats': {
                'total_applications': len(all_apps),
                'status_changes_detected': status_changes_detected,
                'apps_with_issues': apps_with_issues,
                'stable_apps': len(all_apps) - apps_with_issues,
                'stability_ratio': stability_ratio,
                'health_distribution': dict(current_health_dist),
                'sync_distribution': dict(current_sync_dist)
            },
            'application_details': {app_key: analysis for app_key, analysis in app_analysis.items()},
            'namespace_analysis': {
                ns: {
                    'total': stats['total'],
                    'healthy': stats['healthy'],
                    'issues': stats['issues'],
                    'health_rate': (stats['healthy'] / stats['total']) * 100 if stats['total'] > 0 else 0,
                    'applications': stats['apps']
                } for ns, stats in namespace_stats.items()
            },
            'recommendations': recommendations
        }
        
        # Save the report
        try:
            with open(filename, 'w') as f:
                json.dump(report, f, indent=2, default=str)
            print(f"📄 Detailed report saved to: {filename}")
        except Exception as e:
            print(f"❌ Failed to save report: {e}")
        
        return filename

def main():
    """Main function"""
    print("🔍 Real Data ArgoCD Trending Analyzer")
    print("=" * 50)
    
    analyzer = RealDataTrendingAnalyzer()
    
    # Authenticate
    print("🔐 Authenticating with ArgoCD...")
    if not analyzer.authenticate():
        print("❌ Authentication failed!")
        return 1
    
    print("✅ Authentication successful!")
    print()
    
    # Get available namespaces
    print("🏠 Available namespaces:")
    namespaces = analyzer.get_available_namespaces()
    if not namespaces:
        print("❌ No namespaces found!")
        return 1
    
    for i, (ns, count) in enumerate(sorted(namespaces.items()), 1):
        print(f"  {i:2d}. {ns:<30} ({count:3d} apps)")
    print()
    
    # Ask user for namespace selection
    try:
        ns_choice = input("🎯 Enter namespace numbers (comma-separated) or 'all' for all namespaces (default: all): ").strip()
        
        target_namespaces = None
        if ns_choice and ns_choice.lower() != 'all':
            try:
                # Support both numbers and namespace names
                if ns_choice.isdigit() or ',' in ns_choice:
                    # Numbers provided
                    selected_indices = [int(x.strip()) for x in ns_choice.split(',')]
                    namespace_list = list(sorted(namespaces.keys()))
                    target_namespaces = []
                    
                    for idx in selected_indices:
                        if 1 <= idx <= len(namespace_list):
                            target_namespaces.append(namespace_list[idx-1])
                        else:
                            print(f"⚠️  Invalid namespace number: {idx}")
                else:
                    # Namespace name provided
                    if ns_choice in namespaces:
                        target_namespaces = [ns_choice]
                    else:
                        print(f"⚠️  Namespace '{ns_choice}' not found")
                        target_namespaces = None
                
                if target_namespaces:
                    total_apps = sum(namespaces[ns] for ns in target_namespaces)
                    print(f"📊 Selected namespaces: {', '.join(target_namespaces)} ({total_apps} apps)")
                else:
                    print("❌ No valid namespaces selected, using all")
                    target_namespaces = None
                    
            except ValueError:
                print("❌ Invalid input format, using all namespaces")
                target_namespaces = None
        else:
            total_apps = sum(namespaces.values())
            print(f"📊 Using all namespaces ({total_apps} apps)")
        
        print()
        
        duration = input("⏱️  Enter collection duration in minutes (default: 3): ").strip()
        duration = int(duration) if duration else 3
        
        interval = input("📊 Enter snapshot interval in seconds (default: 20): ").strip()  
        interval = int(interval) if interval else 20
        
    except KeyboardInterrupt:
        print("\n👋 Cancelled by user")
        return 0
    except ValueError:
        print("❌ Invalid input, using defaults")
        duration = 3
        interval = 20
        target_namespaces = None
    
    print()
    
    # Collect real data
    try:
        analyzer.collect_historical_data(duration_minutes=duration, interval_seconds=interval, target_namespaces=target_namespaces)
        
        # Analyze the collected data
        analyzer.analyze_real_trends()
        
    except KeyboardInterrupt:
        print("\n\n⏹️  Collection interrupted by user")
        if len(analyzer.historical_snapshots) >= 2:
            print("📊 Analyzing partial data...")
            analyzer.analyze_real_trends()
        else:
            print("❌ Not enough data collected for analysis")
    
    return 0

if __name__ == "__main__":
    sys.exit(main())
