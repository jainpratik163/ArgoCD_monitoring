#!/usr/bin/env python3
"""
ArgoCD Technical Compliance Reporter
Technical best practices compliance monitoring for Kubernetes and ArgoCD deployments
Focus: K8s security, operations, and ArgoCD best practices (no federal regulations)
"""

import os
import sys
import json
import time
import requests
from datetime import datetime, timedelta
from typing import Dict, List, Any, Optional, Tuple
from collections import defaultdict, Counter
from dataclasses import dataclass, asdict
import csv

# Add current directory to path
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from app_status_checker import ApplicationStatusChecker, Colors, ARGOCD_SERVER

@dataclass
class TechnicalComplianceRule:
    """Defines a technical compliance rule for K8s/ArgoCD"""
    rule_id: str
    category: str
    severity: str  # Critical, High, Medium, Low
    title: str
    description: str
    check_function: str
    remediation: str
    technical_framework: List[str]  # K8s-Security, ArgoCD-Best-Practices, etc.

@dataclass
class TechnicalViolation:
    """Represents a technical compliance violation"""
    rule_id: str
    application: str
    namespace: str
    severity: str
    category: str
    violation_details: str
    detected_at: str
    remediation_required: str
    technical_framework: List[str]

@dataclass
class TechnicalScore:
    """Technical compliance scoring"""
    total_rules: int
    passed_rules: int
    failed_rules: int
    critical_violations: int
    high_violations: int
    medium_violations: int
    low_violations: int
    compliance_percentage: float
    technical_maturity: str

class ArgoCDTechnicalComplianceReporter:
    """Technical compliance reporting focused on K8s and ArgoCD best practices"""
    
    def __init__(self):
        self.checker = ApplicationStatusChecker()
        # Ensure authentication is done
        self.checker.token = self.checker.get_token()
        if not self.checker.token:
            print(f"{Colors.RED}❌ Failed to authenticate with ArgoCD. Please check your credentials.{Colors.RESET}")
            sys.exit(1)
        
        self.compliance_rules = []
        self.violations = []
        self.compliance_scores = {}
        self._initialize_technical_rules()
    
    def _get_applications_in_namespace(self, namespace):
        """Get all applications in a specific namespace using available ArgoCD API"""
        try:
            print(f"{Colors.CYAN}🔍 Fetching applications in namespace: {namespace}{Colors.RESET}")
            
            # Use the ArgoCD API directly to get all applications
            url = f"{ARGOCD_SERVER}/api/v1/applications"
            headers = {"Authorization": f"Bearer {self.checker.token}"}
            resp = requests.get(url, headers=headers, verify=False, timeout=30)
            resp.raise_for_status()
            all_apps = resp.json()["items"]
            
            # Filter applications by namespace
            namespace_apps = []
            for app in all_apps:
                app_namespace = app["metadata"].get("namespace", "default")
                if app_namespace == namespace:
                    namespace_apps.append(app)
            
            print(f"{Colors.GREEN}✅ Found {len(namespace_apps)} applications in namespace '{namespace}'{Colors.RESET}")
            return namespace_apps
            
        except Exception as e:
            print(f"{Colors.RED}❌ Failed to fetch applications in namespace {namespace}: {e}{Colors.RESET}")
            return []
    
    def _get_all_applications(self):
        """Get all applications using available ArgoCD API"""
        try:
            print(f"{Colors.CYAN}🔍 Fetching all applications{Colors.RESET}")
            
            # Use the ArgoCD API directly to get all applications
            url = f"{ARGOCD_SERVER}/api/v1/applications"
            headers = {"Authorization": f"Bearer {self.checker.token}"}
            resp = requests.get(url, headers=headers, verify=False, timeout=30)
            resp.raise_for_status()
            all_apps = resp.json()["items"]
            
            print(f"{Colors.GREEN}✅ Found {len(all_apps)} total applications{Colors.RESET}")
            return all_apps
            
        except Exception as e:
            print(f"{Colors.RED}❌ Failed to fetch all applications: {e}{Colors.RESET}")
            return []
    
    def _initialize_technical_rules(self):
        """Initialize technical best practice rules"""
        self.compliance_rules = [
            # Kubernetes Security Rules
            TechnicalComplianceRule(
                rule_id="K8S-SEC-001",
                category="Kubernetes Security",
                severity="Critical",
                title="Pod Security Standards",
                description="Pods must follow Kubernetes Pod Security Standards",
                check_function="check_pod_security_standards",
                remediation="Configure non-root user, disable privilege escalation, set read-only filesystem",
                technical_framework=["K8s-Security", "CIS-Benchmark", "Pod-Security"]
            ),
            TechnicalComplianceRule(
                rule_id="K8S-SEC-002",
                category="Kubernetes Security",
                severity="High",
                title="Container Image Security",
                description="Container images must be scanned and use specific tags",
                check_function="check_container_image_security",
                remediation="Use specific image tags, scan for vulnerabilities, avoid :latest",
                technical_framework=["K8s-Security", "Container-Security", "Image-Scanning"]
            ),
            TechnicalComplianceRule(
                rule_id="K8S-SEC-003",
                category="Kubernetes Security",
                severity="High",
                title="Network Security",
                description="Network policies must be configured for micro-segmentation",
                check_function="check_network_security",
                remediation="Implement NetworkPolicies for ingress/egress traffic control",
                technical_framework=["K8s-Security", "Network-Security", "Micro-segmentation"]
            ),
            
            # Kubernetes Operations Rules
            TechnicalComplianceRule(
                rule_id="K8S-OPS-001",
                category="Kubernetes Operations",
                severity="Medium",
                title="Resource Management",
                description="Resource requests and limits must be defined",
                check_function="check_resource_management",
                remediation="Define CPU/memory requests and limits for all containers",
                technical_framework=["K8s-Operations", "Resource-Management", "QoS"]
            ),
            TechnicalComplianceRule(
                rule_id="K8S-OPS-002",
                category="Kubernetes Operations",
                severity="Medium",
                title="Health and Monitoring",
                description="Health probes and monitoring must be configured",
                check_function="check_health_monitoring",
                remediation="Configure liveness, readiness, and startup probes",
                technical_framework=["K8s-Operations", "Health-Checks", "Observability"]
            ),
            TechnicalComplianceRule(
                rule_id="K8S-OPS-003",
                category="Kubernetes Operations",
                severity="High",
                title="Backup Strategy",
                description="Critical workloads must have backup and recovery strategy",
                check_function="check_backup_strategy",
                remediation="Implement backup using Velero or similar tools",
                technical_framework=["K8s-Operations", "Disaster-Recovery", "Backup"]
            ),
            
            # ArgoCD Governance Rules
            TechnicalComplianceRule(
                rule_id="ARGO-GOV-001",
                category="ArgoCD Governance",
                severity="Medium",
                title="Application Organization",
                description="Applications must have proper labels and organization",
                check_function="check_application_organization",
                remediation="Add labels: app.kubernetes.io/name, app.kubernetes.io/component, team, environment",
                technical_framework=["ArgoCD-Best-Practices", "Application-Management"]
            ),
            TechnicalComplianceRule(
                rule_id="ARGO-GOV-002",
                category="ArgoCD Governance",
                severity="Low",
                title="Git Repository Standards",
                description="Git repositories must follow GitOps best practices",
                check_function="check_git_repository_standards",
                remediation="Use proper directory structure, implement Git workflow patterns",
                technical_framework=["GitOps", "Repository-Management"]
            ),
            
            # ArgoCD Security Rules
            TechnicalComplianceRule(
                rule_id="ARGO-SEC-001",
                category="ArgoCD Security",
                severity="High",
                title="RBAC Configuration",
                description="Proper RBAC must be configured for ArgoCD access",
                check_function="check_argocd_rbac",
                remediation="Configure fine-grained RBAC policies, avoid admin access",
                technical_framework=["ArgoCD-Security", "RBAC", "Access-Control"]
            ),
            TechnicalComplianceRule(
                rule_id="ARGO-SEC-002",
                category="ArgoCD Security",
                severity="Critical",
                title="Secret Management",
                description="Secrets must be managed securely, not hardcoded",
                check_function="check_secret_management",
                remediation="Use External Secrets Operator, Sealed Secrets, or Kubernetes secrets",
                technical_framework=["ArgoCD-Security", "Secret-Management", "External-Secrets"]
            ),
            
            # ArgoCD Operations Rules
            TechnicalComplianceRule(
                rule_id="ARGO-OPS-001",
                category="ArgoCD Operations",
                severity="Medium",
                title="Sync Management",
                description="Sync policies and health checks must be properly configured",
                check_function="check_sync_management",
                remediation="Configure appropriate sync policies, health checks, and retry logic",
                technical_framework=["ArgoCD-Operations", "Sync-Policies", "Health-Checks"]
            ),
            TechnicalComplianceRule(
                rule_id="ARGO-OPS-002",
                category="ArgoCD Operations",
                severity="Medium",
                title="Configuration Drift",
                description="Configuration drift must be monitored and managed",
                check_function="check_configuration_drift",
                remediation="Enable auto-sync or implement drift detection alerts",
                technical_framework=["ArgoCD-Operations", "Configuration-Management", "Drift-Detection"]
            )
        ]
    
    def generate_compliance_report(self, namespace: Optional[str] = None, 
                                  frameworks: Optional[List[str]] = None) -> Dict[str, Any]:
        """Generate technical compliance report"""
        
        print("🔍 Starting Technical Compliance Assessment...")
        start_time = datetime.now()
        
        # Get applications
        if namespace:
            print(f"📋 Analyzing namespace: {namespace}")
            apps = self._get_applications_in_namespace(namespace)
        else:
            print("📋 Analyzing all namespaces...")
            apps = self._get_all_applications()
        
        print(f"📊 Found {len(apps)} applications to assess")
        
        # Clear previous results
        self.violations.clear()
        self.compliance_scores.clear()
        
        # Filter rules by technical framework if specified
        active_rules = self.compliance_rules
        if frameworks:
            active_rules = [rule for rule in self.compliance_rules 
                          if any(fw in rule.technical_framework for fw in frameworks)]
            print(f"🎯 Filtering by frameworks: {', '.join(frameworks)} ({len(active_rules)} rules)")
        
        # Run compliance checks
        self._run_compliance_checks(apps, active_rules)
        
        # Calculate scores
        self._calculate_compliance_scores(apps, active_rules)
        
        # Generate report
        report = self._generate_compliance_report_data(apps, active_rules, start_time, namespace, frameworks)
        
        duration = (datetime.now() - start_time).total_seconds()
        print(f"\n✅ Technical compliance assessment completed in {duration:.2f} seconds")
        
        return report
    
    def _run_compliance_checks(self, applications: List[Dict], rules: List[TechnicalComplianceRule]):
        """Run technical compliance checks against applications"""
        
        total_checks = len(applications) * len(rules)
        completed_checks = 0
        
        print(f"🔎 Running {total_checks} technical compliance checks...")
        
        for app in applications:
            app_name = app.get('metadata', {}).get('name', 'unknown')
            namespace = app.get('metadata', {}).get('namespace', 'unknown')
            
            for rule in rules:
                try:
                    # Execute compliance check
                    violation = self._execute_compliance_check(app, rule)
                    if violation:
                        self.violations.append(violation)
                    
                    completed_checks += 1
                    if completed_checks % 50 == 0:
                        progress = (completed_checks / total_checks) * 100
                        print(f"   Progress: {progress:.1f}% ({completed_checks}/{total_checks})")
                        
                except Exception as e:
                    print(f"   ⚠️  Error checking rule {rule.rule_id} for {app_name}: {e}")
        
        print(f"🚨 Found {len(self.violations)} technical violations")
    
    def _execute_compliance_check(self, app: Dict, rule: TechnicalComplianceRule) -> Optional[TechnicalViolation]:
        """Execute a specific technical compliance check"""
        
        app_name = app.get('metadata', {}).get('name', 'unknown')
        namespace = app.get('metadata', {}).get('namespace', 'unknown')
        
        # Map check functions to actual implementations
        check_functions = {
            'check_pod_security_standards': self._check_pod_security_standards,
            'check_container_image_security': self._check_container_image_security,
            'check_network_security': self._check_network_security,
            'check_resource_management': self._check_resource_management,
            'check_health_monitoring': self._check_health_monitoring,
            'check_backup_strategy': self._check_backup_strategy,
            'check_application_organization': self._check_application_organization,
            'check_git_repository_standards': self._check_git_repository_standards,
            'check_argocd_rbac': self._check_argocd_rbac,
            'check_secret_management': self._check_secret_management,
            'check_sync_management': self._check_sync_management,
            'check_configuration_drift': self._check_configuration_drift
        }
        
        check_func = check_functions.get(rule.check_function)
        if not check_func:
            return None
        
        # Execute the check
        violation_details = check_func(app)
        
        if violation_details:
            return TechnicalViolation(
                rule_id=rule.rule_id,
                application=app_name,
                namespace=namespace,
                severity=rule.severity,
                category=rule.category,
                violation_details=violation_details,
                detected_at=datetime.now().isoformat(),
                remediation_required=rule.remediation,
                technical_framework=rule.technical_framework
            )
        
        return None
    
    # Technical Compliance Check Methods
    def _check_pod_security_standards(self, app: Dict) -> Optional[str]:
        """Check Kubernetes Pod Security Standards compliance"""
        spec = app.get('spec', {})
        source = spec.get('source', {})
        
        violations = []
        
        # Check for root user
        if 'runAsUser: 0' in str(source) or 'runAsRoot: true' in str(source):
            violations.append("running as root user")
        
        # Check for privileged containers
        if 'privileged: true' in str(source):
            violations.append("privileged container detected")
        
        # Check for privilege escalation
        if 'allowPrivilegeEscalation: true' in str(source):
            violations.append("privilege escalation allowed")
        
        if violations:
            return f"Pod security violations: {', '.join(violations)}"
        
        return None
    
    def _check_container_image_security(self, app: Dict) -> Optional[str]:
        """Check container image security best practices"""
        spec = app.get('spec', {})
        source = spec.get('source', {})
        
        violations = []
        source_str = str(source)
        
        # Check for :latest tag usage
        if ':latest' in source_str:
            violations.append("using :latest tag")
        
        # Check for unqualified images
        if 'image:' in source_str and 'registry' not in source_str.lower():
            violations.append("unqualified image reference")
        
        # Check for old base images
        old_images = ['ubuntu:16.04', 'centos:7', 'alpine:3.8']
        for old_img in old_images:
            if old_img in source_str:
                violations.append(f"old base image: {old_img}")
        
        if violations:
            return f"Image security violations: {', '.join(violations)}"
        
        return None
    
    def _check_network_security(self, app: Dict) -> Optional[str]:
        """Check network security configuration"""
        spec = app.get('spec', {})
        
        # Check for NetworkPolicy configuration
        if 'NetworkPolicy' not in str(spec):
            return "No NetworkPolicy configured for micro-segmentation"
        
        return None
    
    def _check_resource_management(self, app: Dict) -> Optional[str]:
        """Check Kubernetes resource management"""
        spec = app.get('spec', {})
        source = spec.get('source', {})
        
        violations = []
        source_str = str(source)
        
        # Check for resource requests
        if 'requests:' not in source_str:
            violations.append("no resource requests defined")
        
        # Check for resource limits
        if 'limits:' not in source_str:
            violations.append("no resource limits defined")
        
        if violations:
            return f"Resource management violations: {', '.join(violations)}"
        
        return None
    
    def _check_health_monitoring(self, app: Dict) -> Optional[str]:
        """Check health and monitoring configuration"""
        spec = app.get('spec', {})
        source = spec.get('source', {})
        
        violations = []
        source_str = str(source)
        
        # Check for health probes
        if 'livenessProbe' not in source_str:
            violations.append("no liveness probe")
        
        if 'readinessProbe' not in source_str:
            violations.append("no readiness probe")
        
        if violations:
            return f"Health monitoring violations: {', '.join(violations)}"
        
        return None
    
    def _check_backup_strategy(self, app: Dict) -> Optional[str]:
        """Check backup and disaster recovery strategy"""
        labels = app.get('metadata', {}).get('labels', {})
        annotations = app.get('metadata', {}).get('annotations', {})
        
        # Check for backup-related annotations
        backup_indicators = [
            'backup.velero.io', 'backup.strategy', 'disaster-recovery'
        ]
        
        has_backup = any(
            indicator in str(annotations) or indicator in str(labels)
            for indicator in backup_indicators
        )
        
        if not has_backup:
            return "No backup strategy configured"
        
        return None
    
    def _check_application_organization(self, app: Dict) -> Optional[str]:
        """Check ArgoCD application organization and labeling"""
        labels = app.get('metadata', {}).get('labels', {})
        
        required_labels = [
            'app.kubernetes.io/name',
            'app.kubernetes.io/component', 
            'team',
            'environment'
        ]
        
        missing_labels = [label for label in required_labels if label not in labels]
        
        if missing_labels:
            return f"Missing recommended labels: {', '.join(missing_labels)}"
        
        return None
    
    def _check_git_repository_standards(self, app: Dict) -> Optional[str]:
        """Check Git repository standards and GitOps best practices"""
        spec = app.get('spec', {})
        source = spec.get('source', {})
        
        repo_url = source.get('repoURL', '')
        path = source.get('path', '')
        
        violations = []
        
        # Check for proper repository structure
        if not path or path == '.':
            violations.append("no proper directory structure")
        
        # Check for revision pinning
        if not source.get('targetRevision') or source.get('targetRevision') == 'HEAD':
            violations.append("not pinned to specific revision")
        
        if violations:
            return f"Git repository violations: {', '.join(violations)}"
        
        return None
    
    def _check_argocd_rbac(self, app: Dict) -> Optional[str]:
        """Check ArgoCD RBAC configuration"""
        # This would require ArgoCD RBAC API access
        # For now, we'll check basic project configuration
        
        project = app.get('spec', {}).get('project', 'default')
        
        if project == 'default':
            return "Application not assigned to specific ArgoCD project"
        
        return None
    
    def _check_secret_management(self, app: Dict) -> Optional[str]:
        """Check secret management practices"""
        spec = app.get('spec', {})
        source = spec.get('source', {})
        
        # Look for hardcoded secrets
        secret_patterns = [
            'password:', 'apikey:', 'token:', 'secret:',
            'PASSWORD=', 'APIKEY=', 'TOKEN=', 'SECRET='
        ]
        
        source_str = str(source)
        hardcoded_secrets = [pattern for pattern in secret_patterns if pattern in source_str]
        
        if hardcoded_secrets:
            return f"Hardcoded secrets detected: {', '.join(hardcoded_secrets)}"
        
        return None
    
    def _check_sync_management(self, app: Dict) -> Optional[str]:
        """Check ArgoCD sync management configuration"""
        spec = app.get('spec', {})
        
        violations = []
        
        # Check for sync policy
        if 'syncPolicy' not in spec:
            violations.append("no sync policy configured")
        
        # Check for health check timeout
        if 'revisionHistoryLimit' not in spec:
            violations.append("no revision history limit set")
        
        if violations:
            return f"Sync management violations: {', '.join(violations)}"
        
        return None
    
    def _check_configuration_drift(self, app: Dict) -> Optional[str]:
        """Check for configuration drift"""
        status = app.get('status', {})
        sync_status = status.get('sync', {}).get('status', '')
        
        if sync_status == 'OutOfSync':
            return "Application is out of sync (configuration drift detected)"
        
        return None
    
    def _calculate_compliance_scores(self, applications: List[Dict], rules: List[TechnicalComplianceRule]):
        """Calculate technical compliance scores"""
        
        print("📊 Calculating technical compliance scores...")
        
        # Group violations by application and namespace
        app_violations = defaultdict(list)
        namespace_violations = defaultdict(list)
        
        for violation in self.violations:
            app_key = f"{violation.namespace}/{violation.application}"
            app_violations[app_key].append(violation)
            namespace_violations[violation.namespace].append(violation)
        
        # Calculate application scores
        for app in applications:
            app_name = app.get('metadata', {}).get('name', 'unknown')
            namespace = app.get('metadata', {}).get('namespace', 'unknown')
            app_key = f"{namespace}/{app_name}"
            
            violations = app_violations.get(app_key, [])
            score = self._calculate_score_from_violations(violations, len(rules))
            self.compliance_scores[app_key] = score
        
        # Calculate namespace scores
        for namespace in set(app.get('metadata', {}).get('namespace') for app in applications):
            violations = namespace_violations.get(namespace, [])
            apps_in_ns = len([app for app in applications 
                            if app.get('metadata', {}).get('namespace') == namespace])
            total_rules = len(rules) * apps_in_ns
            score = self._calculate_score_from_violations(violations, total_rules)
            self.compliance_scores[f"namespace:{namespace}"] = score
    
    def _calculate_score_from_violations(self, violations: List[TechnicalViolation], 
                                       total_rules: int) -> TechnicalScore:
        """Calculate technical compliance score from violations"""
        
        severity_counts = Counter(v.severity for v in violations)
        
        critical_violations = severity_counts.get('Critical', 0)
        high_violations = severity_counts.get('High', 0) 
        medium_violations = severity_counts.get('Medium', 0)
        low_violations = severity_counts.get('Low', 0)
        
        failed_rules = len(violations)
        passed_rules = total_rules - failed_rules
        
        compliance_percentage = (passed_rules / total_rules * 100) if total_rules > 0 else 100
        
        # Determine technical maturity level
        if compliance_percentage >= 90:
            maturity = "Excellent"
        elif compliance_percentage >= 80:
            maturity = "Good"
        elif compliance_percentage >= 70:
            maturity = "Fair"
        elif compliance_percentage >= 60:
            maturity = "Poor"
        else:
            maturity = "Critical"
        
        return TechnicalScore(
            total_rules=total_rules,
            passed_rules=passed_rules,
            failed_rules=failed_rules,
            critical_violations=critical_violations,
            high_violations=high_violations,
            medium_violations=medium_violations,
            low_violations=low_violations,
            compliance_percentage=compliance_percentage,
            technical_maturity=maturity
        )
    
    def _generate_compliance_report_data(self, apps, rules, start_time, namespace, frameworks):
        """Generate technical compliance report data structure"""
        
        # Get overall statistics
        total_apps = len(apps)
        total_violations = len(self.violations)
        
        # Calculate overall compliance score
        if total_apps > 0:
            total_rules = len(rules) * total_apps
            overall_score = self._calculate_score_from_violations(self.violations, total_rules)
        else:
            overall_score = TechnicalScore(0, 0, 0, 0, 0, 0, 0, 100.0, "Excellent")
        
        # Group violations by severity and category
        severity_counts = Counter(v.severity for v in self.violations)
        category_counts = Counter(v.category for v in self.violations)
        
        # Top violating applications
        app_violation_counts = defaultdict(int)
        for violation in self.violations:
            app_key = f"{violation.namespace}/{violation.application}"
            app_violation_counts[app_key] += 1
        
        top_violating_apps = sorted(app_violation_counts.items(), 
                                  key=lambda x: x[1], reverse=True)[:5]
        
        return {
            'summary': {
                'total_applications': total_apps,
                'total_violations': total_violations,
                'overall_compliance_percentage': overall_score.compliance_percentage,
                'technical_maturity': overall_score.technical_maturity,
                'assessment_time': (datetime.now() - start_time).total_seconds(),
                'namespace_filter': namespace,
                'framework_filter': frameworks
            },
            'violations_by_severity': dict(severity_counts),
            'violations_by_category': dict(category_counts),
            'top_violating_applications': top_violating_apps,
            'violations': [asdict(v) for v in self.violations],
            'compliance_scores': {k: asdict(v) for k, v in self.compliance_scores.items()},
            'rules_checked': [asdict(rule) for rule in rules]
        }
    
    def _print_summary_report(self, report: Dict[str, Any]):
        """Print technical compliance summary"""
        
        print("\n" + "="*80)
        print("🔧 ARGOCD TECHNICAL COMPLIANCE REPORT SUMMARY")
        print("="*80)
        
        summary = report.get('summary', {})
        violations_by_severity = report.get('violations_by_severity', {})
        violations_by_category = report.get('violations_by_category', {})
        top_apps = report.get('top_violating_applications', [])
        
        print(f"\n📊 Executive Summary:")
        print(f"   Applications Assessed: {summary.get('total_applications', 0)}")
        print(f"   Overall Compliance Rate: {summary.get('overall_compliance_percentage', 0):.1f}%")
        print(f"   Technical Maturity: {summary.get('technical_maturity', 'Unknown')}")
        print(f"   Total Violations: {summary.get('total_violations', 0)}")
        
        print(f"\n🚨 Violations by Severity:")
        for severity in ['Critical', 'High', 'Medium', 'Low']:
            count = violations_by_severity.get(severity, 0)
            print(f"   {severity}: {count}")
        
        print(f"\n📋 Violations by Category:")
        for category, count in violations_by_category.items():
            print(f"   {category}: {count}")
        
        if top_apps:
            print(f"\n⚠️  Top Violating Applications:")
            for i, (app, count) in enumerate(top_apps, 1):
                print(f"   {i}. {app} ({count} violations)")
        
        print("\n" + "="*80)
        print("\n✅ Technical compliance assessment completed!")

def main():
    """CLI interface for technical compliance reporting"""
    import argparse
    
    parser = argparse.ArgumentParser(description="ArgoCD Technical Compliance Reporter")
    parser.add_argument("--namespace", "-n", help="Specific namespace to analyze")
    parser.add_argument("--frameworks", "-f", help="Comma-separated technical frameworks to check")
    parser.add_argument("--output-format", "-o", choices=["json", "csv", "html"], 
                       default="summary", help="Output format")
    parser.add_argument("--output-file", help="Output file path")
    parser.add_argument("--summary-only", action="store_true", help="Show only summary")
    
    args = parser.parse_args()
    
    reporter = ArgoCDTechnicalComplianceReporter()
    
    # Parse frameworks
    frameworks = None
    if args.frameworks:
        frameworks = [f.strip() for f in args.frameworks.split(",")]
    
    # Generate report
    report = reporter.generate_compliance_report(
        namespace=args.namespace,
        frameworks=frameworks
    )
    
    # Output results
    if args.output_format == "json" and args.output_file:
        with open(args.output_file, 'w') as f:
            json.dump(report, f, indent=2, default=str)
        print(f"📄 JSON report saved to: {args.output_file}")
    elif args.summary_only or args.output_format == "summary":
        reporter._print_summary_report(report)
    
    return len(report.get('violations', []))

if __name__ == "__main__":
    exit_code = main()
    sys.exit(min(exit_code, 255))  # Cap exit code at 255
