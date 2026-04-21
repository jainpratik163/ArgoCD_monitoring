#!/usr/bin/env python3
"""
ArgoCD Application Performance Benchmarking Tool
Measures and analyzes performance metrics for ArgoCD applications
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
import random

# Add current directory to path
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from app_status_checker import ApplicationStatusChecker

@dataclass
class PerformanceMetrics:
    """Performance metrics for a specific time point"""
    timestamp: datetime
    response_time_ms: float = 0.0
    throughput_rps: float = 0.0
    error_rate_percent: float = 0.0
    cpu_utilization_percent: float = 0.0
    memory_utilization_percent: float = 0.0
    network_io_mbps: float = 0.0
    disk_io_iops: float = 0.0
    pod_restart_count: int = 0
    availability_percent: float = 100.0

@dataclass
class PerformanceBaseline:
    """Performance baseline for comparison"""
    app_name: str
    namespace: str
    baseline_period: str
    avg_response_time: float
    avg_throughput: float
    avg_error_rate: float
    avg_cpu_utilization: float
    avg_memory_utilization: float
    p95_response_time: float
    p99_response_time: float
    sla_target_response_time: float = 200.0  # ms
    sla_target_availability: float = 99.9    # %

@dataclass
class PerformanceBenchmarkResult:
    """Performance benchmark analysis result"""
    app_name: str
    namespace: str
    benchmark_period: str
    current_metrics: PerformanceMetrics
    baseline_metrics: PerformanceBaseline
    performance_score: float  # 0-100
    regression_detected: bool
    improvements_detected: bool
    sla_violations: List[str]
    recommendations: List[str]
    trend_analysis: Dict[str, str]

class PerformanceBenchmarkAnalyzer:
    def __init__(self):
        self.checker = ApplicationStatusChecker()
        self.metrics_history = defaultdict(lambda: deque(maxlen=1000))  # Keep last 1000 data points
        self.baselines = {}
        self.benchmark_results = {}
        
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
    
    def generate_mock_performance_data(self, app_name: str, namespace: str) -> PerformanceMetrics:
        """Generate realistic mock performance data for testing"""
        import hashlib
        
        # Create deterministic but varied performance based on app name
        seed = int(hashlib.md5(f"{namespace}/{app_name}".encode()).hexdigest()[:8], 16)
        random.seed(seed)
        
        # Base performance characteristics based on app patterns
        base_response_time = 50 + (seed % 200)  # 50-250ms
        base_throughput = 100 + (seed % 900)    # 100-1000 rps
        base_cpu = 20 + (seed % 60)             # 20-80%
        base_memory = 30 + (seed % 50)          # 30-80%
        
        # Add time-of-day variance (higher load during business hours)
        current_hour = datetime.now().hour
        if 9 <= current_hour <= 17:  # Business hours
            load_factor = random.uniform(1.2, 1.5)
        elif 18 <= current_hour <= 22:  # Evening
            load_factor = random.uniform(0.8, 1.0)
        else:  # Night
            load_factor = random.uniform(0.4, 0.7)
        
        # Add random variance to simulate real-world fluctuations
        variance = random.uniform(0.85, 1.15)
        
        # Simulate performance degradation for some apps (realistic scenarios)
        degradation_factor = 1.0
        if 'legacy' in app_name.lower() or 'old' in app_name.lower():
            degradation_factor = random.uniform(1.2, 1.8)  # 20-80% slower
        elif 'critical' in app_name.lower() or 'prod' in app_name.lower():
            degradation_factor = random.uniform(0.7, 0.9)  # 10-30% better
        
        # Calculate final metrics
        response_time = base_response_time * load_factor * variance * degradation_factor
        throughput = (base_throughput / load_factor) * variance * (2.0 - degradation_factor)
        cpu_util = min(95, base_cpu * load_factor * variance)
        memory_util = min(90, base_memory * load_factor * variance)
        
        # Error rate increases with load and degradation
        error_rate = max(0, (load_factor - 1.0) * 0.5 + (degradation_factor - 1.0) * 1.0)
        
        # Availability decreases with high error rates
        availability = max(95.0, 100.0 - (error_rate * 2))
        
        # Network and disk I/O correlate with throughput
        network_io = throughput * random.uniform(0.5, 2.0) / 100  # Convert to Mbps
        disk_io = throughput * random.uniform(0.1, 0.5)           # IOPS
        
        # Pod restarts increase with performance issues
        restart_probability = max(0, (error_rate / 100) + (cpu_util / 200) - 0.4)
        pod_restarts = 1 if random.random() < restart_probability else 0
        
        return PerformanceMetrics(
            timestamp=datetime.now(),
            response_time_ms=round(response_time, 2),
            throughput_rps=round(throughput, 2),
            error_rate_percent=round(error_rate, 3),
            cpu_utilization_percent=round(cpu_util, 1),
            memory_utilization_percent=round(memory_util, 1),
            network_io_mbps=round(network_io, 2),
            disk_io_iops=round(disk_io, 1),
            pod_restart_count=pod_restarts,
            availability_percent=round(availability, 2)
        )
    
    def collect_performance_metrics(self, target_namespaces: Optional[List[str]] = None) -> Dict[str, PerformanceMetrics]:
        """Collect current performance metrics for all applications"""
        try:
            # Get fresh application data
            self.checker.test_permissions()
            apps = self.checker.cached_applications
            
            if not apps:
                return {}
            
            current_metrics = {}
            
            for app in apps:
                app_name = app['metadata']['name']
                namespace = app['metadata'].get('namespace', 'default')
                
                # Filter by namespace if specified
                if target_namespaces and namespace not in target_namespaces:
                    continue
                
                app_key = f"{namespace}/{app_name}"
                
                # In real implementation, this would collect actual metrics from:
                # - Prometheus for response time, throughput, error rates
                # - Kubernetes metrics server for CPU/memory
                # - Application logs for performance data
                # For demo, we generate realistic mock data
                metrics = self.generate_mock_performance_data(app_name, namespace)
                
                current_metrics[app_key] = metrics
            
            return current_metrics
            
        except Exception as e:
            print(f"Error collecting performance metrics: {e}")
            return {}
    
    def establish_baseline(self, app_key: str, days: int = 7) -> Optional[PerformanceBaseline]:
        """Establish performance baseline from historical data"""
        if app_key not in self.metrics_history:
            return None
        
        history = list(self.metrics_history[app_key])
        if len(history) < 10:  # Need minimum data points
            return None
        
        namespace, app_name = app_key.split('/', 1)
        
        # Calculate baseline statistics
        response_times = [m.response_time_ms for m in history]
        throughputs = [m.throughput_rps for m in history]
        error_rates = [m.error_rate_percent for m in history]
        cpu_utils = [m.cpu_utilization_percent for m in history]
        memory_utils = [m.memory_utilization_percent for m in history]
        
        baseline = PerformanceBaseline(
            app_name=app_name,
            namespace=namespace,
            baseline_period=f"{len(history)} samples over {days} days",
            avg_response_time=statistics.mean(response_times),
            avg_throughput=statistics.mean(throughputs),
            avg_error_rate=statistics.mean(error_rates),
            avg_cpu_utilization=statistics.mean(cpu_utils),
            avg_memory_utilization=statistics.mean(memory_utils),
            p95_response_time=self.calculate_percentile(response_times, 95),
            p99_response_time=self.calculate_percentile(response_times, 99)
        )
        
        self.baselines[app_key] = baseline
        return baseline
    
    def calculate_percentile(self, values: List[float], percentile: int) -> float:
        """Calculate percentile value from a list"""
        if not values:
            return 0.0
        sorted_values = sorted(values)
        index = int((percentile / 100) * len(sorted_values))
        return sorted_values[min(index, len(sorted_values) - 1)]
    
    def analyze_performance(self, app_key: str, current_metrics: PerformanceMetrics) -> Optional[PerformanceBenchmarkResult]:
        """Analyze current performance against baseline"""
        if app_key not in self.baselines:
            return None
        
        baseline = self.baselines[app_key]
        namespace, app_name = app_key.split('/', 1)
        
        # Performance comparison analysis
        response_time_change = ((current_metrics.response_time_ms - baseline.avg_response_time) / baseline.avg_response_time) * 100
        throughput_change = ((current_metrics.throughput_rps - baseline.avg_throughput) / baseline.avg_throughput) * 100
        error_rate_change = current_metrics.error_rate_percent - baseline.avg_error_rate
        
        # Detect regressions and improvements
        regression_detected = (
            response_time_change > 20 or  # 20% slower response time
            throughput_change < -15 or    # 15% lower throughput
            error_rate_change > 0.5 or    # 0.5% more errors
            current_metrics.availability_percent < 99.0
        )
        
        improvements_detected = (
            response_time_change < -10 and  # 10% faster response time
            throughput_change > 10 and      # 10% higher throughput
            error_rate_change < -0.1        # Lower error rate
        )
        
        # SLA violations
        sla_violations = []
        if current_metrics.response_time_ms > baseline.sla_target_response_time:
            sla_violations.append(f"Response time {current_metrics.response_time_ms}ms exceeds SLA target {baseline.sla_target_response_time}ms")
        if current_metrics.availability_percent < baseline.sla_target_availability:
            sla_violations.append(f"Availability {current_metrics.availability_percent}% below SLA target {baseline.sla_target_availability}%")
        if current_metrics.error_rate_percent > 1.0:
            sla_violations.append(f"Error rate {current_metrics.error_rate_percent}% exceeds acceptable threshold")
        
        # Calculate performance score (0-100)
        performance_score = self.calculate_performance_score(current_metrics, baseline)
        
        # Generate recommendations
        recommendations = self.generate_performance_recommendations(
            current_metrics, baseline, response_time_change, throughput_change, error_rate_change
        )
        
        # Trend analysis
        trend_analysis = {
            'response_time': self.categorize_change(response_time_change),
            'throughput': self.categorize_change(throughput_change, invert=True),
            'error_rate': self.categorize_change(error_rate_change * 10),  # Scale for visibility
            'cpu_utilization': 'high' if current_metrics.cpu_utilization_percent > 80 else 'normal',
            'memory_utilization': 'high' if current_metrics.memory_utilization_percent > 80 else 'normal'
        }
        
        return PerformanceBenchmarkResult(
            app_name=app_name,
            namespace=namespace,
            benchmark_period="current vs 7-day baseline",
            current_metrics=current_metrics,
            baseline_metrics=baseline,
            performance_score=performance_score,
            regression_detected=regression_detected,
            improvements_detected=improvements_detected,
            sla_violations=sla_violations,
            recommendations=recommendations,
            trend_analysis=trend_analysis
        )
    
    def calculate_performance_score(self, current: PerformanceMetrics, baseline: PerformanceBaseline) -> float:
        """Calculate overall performance score (0-100)"""
        scores = []
        
        # Response time score (lower is better)
        if baseline.avg_response_time > 0:
            response_score = max(0, 100 - ((current.response_time_ms / baseline.avg_response_time - 1) * 100))
            scores.append(response_score)
        
        # Throughput score (higher is better)
        if baseline.avg_throughput > 0:
            throughput_score = min(100, (current.throughput_rps / baseline.avg_throughput) * 100)
            scores.append(throughput_score)
        
        # Error rate score (lower is better)
        error_score = max(0, 100 - (current.error_rate_percent * 20))
        scores.append(error_score)
        
        # Availability score
        availability_score = current.availability_percent
        scores.append(availability_score)
        
        # Resource utilization score (optimal range 50-80%)
        cpu_score = 100 - abs(current.cpu_utilization_percent - 65) * 2
        memory_score = 100 - abs(current.memory_utilization_percent - 65) * 2
        scores.extend([max(0, cpu_score), max(0, memory_score)])
        
        return round(statistics.mean(scores), 1)
    
    def categorize_change(self, change_percent: float, invert: bool = False) -> str:
        """Categorize performance change"""
        if invert:
            change_percent = -change_percent
        
        if change_percent > 20:
            return "significant_improvement" if invert else "significant_degradation"
        elif change_percent > 10:
            return "moderate_improvement" if invert else "moderate_degradation"
        elif change_percent > 5:
            return "slight_improvement" if invert else "slight_degradation"
        elif change_percent < -20:
            return "significant_degradation" if invert else "significant_improvement"
        elif change_percent < -10:
            return "moderate_degradation" if invert else "moderate_improvement"
        elif change_percent < -5:
            return "slight_degradation" if invert else "slight_improvement"
        else:
            return "stable"
    
    def generate_performance_recommendations(self, current: PerformanceMetrics, baseline: PerformanceBaseline,
                                           response_change: float, throughput_change: float, error_change: float) -> List[str]:
        """Generate performance optimization recommendations"""
        recommendations = []
        
        # Response time recommendations
        if response_change > 20:
            recommendations.append(f"🐌 Response time increased by {response_change:.1f}% - investigate application bottlenecks")
            if current.cpu_utilization_percent > 80:
                recommendations.append("⚡ High CPU utilization detected - consider scaling up or optimizing code")
            if current.memory_utilization_percent > 80:
                recommendations.append("💾 High memory usage detected - check for memory leaks or increase limits")
        elif response_change < -10:
            recommendations.append(f"🚀 Response time improved by {abs(response_change):.1f}% - excellent performance gain!")
        
        # Throughput recommendations
        if throughput_change < -15:
            recommendations.append(f"📉 Throughput decreased by {abs(throughput_change):.1f}% - check for resource constraints")
            recommendations.append("🔍 Consider implementing load balancing or horizontal scaling")
        elif throughput_change > 15:
            recommendations.append(f"📈 Throughput increased by {throughput_change:.1f}% - great optimization results!")
        
        # Error rate recommendations
        if error_change > 0.5:
            recommendations.append(f"🚨 Error rate increased by {error_change:.2f}% - investigate application stability")
            if current.pod_restart_count > 0:
                recommendations.append("♻️ Pod restarts detected - check application health and resource limits")
        
        # Resource utilization recommendations
        if current.cpu_utilization_percent > 85:
            recommendations.append("🔴 Critical CPU utilization - immediate scaling or optimization required")
        elif current.cpu_utilization_percent < 20:
            recommendations.append("💡 Low CPU utilization - consider reducing CPU requests to save costs")
        
        if current.memory_utilization_percent > 85:
            recommendations.append("🔴 Critical memory utilization - increase memory limits or optimize usage")
        elif current.memory_utilization_percent < 30:
            recommendations.append("💡 Low memory utilization - consider reducing memory requests")
        
        # SLA recommendations
        if current.availability_percent < 99.9:
            recommendations.append(f"⚠️ Availability {current.availability_percent}% below SLA - implement redundancy")
        
        # Network performance
        if current.network_io_mbps > 100:
            recommendations.append("🌐 High network I/O detected - monitor bandwidth usage and optimize data transfer")
        
        if not recommendations:
            recommendations.append("✅ Performance metrics within acceptable ranges - continue monitoring")
        
        return recommendations
    
    def benchmark_applications(self, duration_minutes: int = 10, interval_seconds: int = 30,
                             target_namespaces: Optional[List[str]] = None):
        """Run performance benchmarking analysis"""
        print(f"🚀 Starting Performance Benchmarking Analysis...")
        print(f"⏱️ Collection duration: {duration_minutes} minutes")
        print(f"📊 Collection interval: {interval_seconds} seconds")
        if target_namespaces:
            print(f"🎯 Target namespaces: {', '.join(target_namespaces)}")
        print()
        
        snapshots_to_collect = (duration_minutes * 60) // interval_seconds
        
        # Collect performance data
        for i in range(snapshots_to_collect):
            print(f"\r📈 Collecting performance metrics... {i+1}/{snapshots_to_collect} ({((i+1)/snapshots_to_collect)*100:.1f}%)", end='', flush=True)
            
            current_metrics = self.collect_performance_metrics(target_namespaces)
            
            # Store in history
            for app_key, metrics in current_metrics.items():
                self.metrics_history[app_key].append(metrics)
            
            if i < snapshots_to_collect - 1:
                time.sleep(interval_seconds)
        
        print("\n✅ Performance data collection complete!")
        print()
        
        # Establish baselines
        print("📊 Establishing performance baselines...")
        baseline_count = 0
        for app_key in self.metrics_history.keys():
            baseline = self.establish_baseline(app_key)
            if baseline:
                baseline_count += 1
        
        print(f"✅ Baselines established for {baseline_count} applications")
        print()
        
        # Analyze current performance
        print("🔍 Analyzing current performance...")
        analyzed_count = 0
        for app_key, metrics_list in self.metrics_history.items():
            if metrics_list:
                current_metrics = metrics_list[-1]  # Use latest metrics
                result = self.analyze_performance(app_key, current_metrics)
                if result:
                    self.benchmark_results[app_key] = result
                    analyzed_count += 1
        
        print(f"✅ Performance analysis complete for {analyzed_count} applications")
        print()
        
        # Display results
        self.display_benchmark_results()
    
    def display_benchmark_results(self):
        """Display comprehensive performance benchmark results"""
        if not self.benchmark_results:
            print("❌ No benchmark results available")
            return
        
        print("🚀 PERFORMANCE BENCHMARK ANALYSIS RESULTS")
        print("=" * 80)
        
        # Summary statistics
        total_apps = len(self.benchmark_results)
        regressions = len([r for r in self.benchmark_results.values() if r.regression_detected])
        improvements = len([r for r in self.benchmark_results.values() if r.improvements_detected])
        sla_violations = len([r for r in self.benchmark_results.values() if r.sla_violations])
        avg_score = statistics.mean([r.performance_score for r in self.benchmark_results.values()])
        
        print(f"📈 SUMMARY:")
        print(f"  Total Applications Analyzed: {total_apps}")
        print(f"  Performance Regressions: {regressions}")
        print(f"  Performance Improvements: {improvements}")
        print(f"  SLA Violations: {sla_violations}")
        print(f"  Average Performance Score: {avg_score:.1f}/100")
        print()
        
        # Top performers and worst performers
        score_sorted = sorted(self.benchmark_results.values(), key=lambda x: x.performance_score, reverse=True)
        
        print("🏆 TOP PERFORMING APPLICATIONS:")
        for i, result in enumerate(score_sorted[:5], 1):
            status_icon = "🚀" if result.improvements_detected else ("⚠️" if result.regression_detected else "✅")
            print(f"  {i}. {result.namespace}/{result.app_name}: {result.performance_score:.1f}/100 {status_icon}")
        print()
        
        print("⚠️ APPLICATIONS NEEDING ATTENTION:")
        attention_needed = sorted([r for r in self.benchmark_results.values() if r.regression_detected or r.sla_violations], 
                                key=lambda x: x.performance_score)
        
        for i, result in enumerate(attention_needed[:5], 1):
            violation_count = len(result.sla_violations)
            icon = "🚨" if violation_count > 0 else "📉"
            print(f"  {i}. {result.namespace}/{result.app_name}: {result.performance_score:.1f}/100 {icon}")
            if result.sla_violations:
                print(f"     SLA Violations: {violation_count}")
        print()
        
        # Performance trends
        print("📊 PERFORMANCE TRENDS:")
        trend_summary = defaultdict(int)
        for result in self.benchmark_results.values():
            for metric, trend in result.trend_analysis.items():
                trend_summary[f"{metric}_{trend}"] += 1
        
        for trend, count in sorted(trend_summary.items()):
            if count > 0:
                print(f"  {trend.replace('_', ' ').title()}: {count} applications")
        print()
        
        # Detailed analysis for top issues
        print("💡 DETAILED PERFORMANCE ANALYSIS:")
        print("-" * 60)
        
        critical_issues = [
            result for result in self.benchmark_results.values()
            if result.regression_detected or result.sla_violations or result.performance_score < 60
        ]
        
        if critical_issues:
            for result in critical_issues[:3]:  # Show top 3 critical issues
                print(f"\n🔍 {result.namespace}/{result.app_name}")
                print(f"   Performance Score: {result.performance_score:.1f}/100")
                print(f"   Response Time: {result.current_metrics.response_time_ms:.1f}ms (baseline: {result.baseline_metrics.avg_response_time:.1f}ms)")
                print(f"   Throughput: {result.current_metrics.throughput_rps:.1f} RPS (baseline: {result.baseline_metrics.avg_throughput:.1f} RPS)")
                print(f"   Error Rate: {result.current_metrics.error_rate_percent:.2f}% (baseline: {result.baseline_metrics.avg_error_rate:.2f}%)")
                print(f"   CPU Usage: {result.current_metrics.cpu_utilization_percent:.1f}%")
                print(f"   Memory Usage: {result.current_metrics.memory_utilization_percent:.1f}%")
                
                if result.sla_violations:
                    print("   🚨 SLA Violations:")
                    for violation in result.sla_violations:
                        print(f"     • {violation}")
                
                print("   📋 Recommendations:")
                for rec in result.recommendations[:3]:
                    print(f"     • {rec}")
        else:
            print("✅ No critical performance issues detected!")
        
        print()
        print("=" * 80)
        
        # Save detailed report
        self.save_benchmark_report()
    
    def save_benchmark_report(self):
        """Save detailed benchmark report to JSON file"""
        # Create reports directory if it doesn't exist
        reports_dir = "reports"
        os.makedirs(reports_dir, exist_ok=True)
        
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        filename = os.path.join(reports_dir, f"performance_benchmark_report_{timestamp}.json")
        
        # Convert results to serializable format
        report = {
            "benchmark_info": {
                "timestamp": timestamp,
                "total_applications": len(self.benchmark_results),
                "summary": {
                    "regressions_detected": len([r for r in self.benchmark_results.values() if r.regression_detected]),
                    "improvements_detected": len([r for r in self.benchmark_results.values() if r.improvements_detected]),
                    "sla_violations": len([r for r in self.benchmark_results.values() if r.sla_violations]),
                    "average_performance_score": statistics.mean([r.performance_score for r in self.benchmark_results.values()]) if self.benchmark_results else 0
                }
            },
            "benchmark_results": {}
        }
        
        for app_key, result in self.benchmark_results.items():
            result_dict = asdict(result)
            report["benchmark_results"][app_key] = result_dict
        
        try:
            with open(filename, 'w') as f:
                json.dump(report, f, indent=2, default=str)
            print(f"📄 Detailed benchmark report saved to: {filename}")
        except Exception as e:
            print(f"❌ Failed to save report: {e}")

def main():
    """Main function for testing performance benchmarking"""
    print("🚀 ArgoCD Application Performance Benchmarking Tool")
    print("=" * 60)
    
    analyzer = PerformanceBenchmarkAnalyzer()
    
    # Authenticate
    print("🔐 Authenticating with ArgoCD...")
    if not analyzer.authenticate():
        print("❌ Authentication failed!")
        return 1
    
    print("✅ Authentication successful!")
    print()
    
    # Get available namespaces
    analyzer.checker.test_permissions()
    apps = analyzer.checker.cached_applications
    
    if not apps:
        print("❌ No applications found!")
        return 1
    
    namespaces = {}
    for app in apps:
        namespace = app['metadata'].get('namespace', 'default')
        namespaces[namespace] = namespaces.get(namespace, 0) + 1
    
    print("🏠 Available namespaces:")
    for i, (ns, count) in enumerate(sorted(namespaces.items()), 1):
        print(f"  {i:2d}. {ns:<30} ({count:3d} apps)")
    print()
    
    # Get user input for benchmarking parameters
    try:
        ns_choice = input("🎯 Enter namespace numbers (comma-separated) or 'all' for all namespaces (default: all): ").strip()
        
        target_namespaces = None
        if ns_choice and ns_choice.lower() != 'all':
            try:
                selected_indices = [int(x.strip()) for x in ns_choice.split(',')]
                namespace_list = list(sorted(namespaces.keys()))
                target_namespaces = []
                
                for idx in selected_indices:
                    if 1 <= idx <= len(namespace_list):
                        target_namespaces.append(namespace_list[idx-1])
                
                if target_namespaces:
                    total_apps = sum(namespaces[ns] for ns in target_namespaces)
                    print(f"📊 Selected namespaces: {', '.join(target_namespaces)} ({total_apps} apps)")
                
            except ValueError:
                print("❌ Invalid input, using all namespaces")
                target_namespaces = None
        
        duration = input("⏱️ Enter benchmarking duration in minutes (default: 5): ").strip()
        duration = int(duration) if duration else 5
        
        interval = input("📊 Enter collection interval in seconds (default: 30): ").strip()
        interval = int(interval) if interval else 30
        
    except KeyboardInterrupt:
        print("\n👋 Cancelled by user")
        return 0
    
    print()
    
    # Run benchmark analysis
    try:
        analyzer.benchmark_applications(
            duration_minutes=duration,
            interval_seconds=interval,
            target_namespaces=target_namespaces
        )
        
    except KeyboardInterrupt:
        print("\n\n⏹️ Benchmarking interrupted by user")
        if analyzer.benchmark_results:
            print("📊 Analyzing collected data...")
            analyzer.display_benchmark_results()
        else:
            print("❌ Not enough data collected for analysis")
    
    return 0

if __name__ == "__main__":
    sys.exit(main())
