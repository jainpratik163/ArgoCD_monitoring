#!/usr/bin/env python3
"""
Enhanced ArgoCD Dashboard with Namespace Support and Report Generation
"""

import requests
import json
import os
import argparse
import sys
from datetime import datetime, timedelta
import urllib3
from dotenv import load_dotenv
from tabulate import tabulate
import csv
from app_status_checker import ApplicationStatusChecker, Colors

# Disable SSL warnings
urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)

class EnhancedDashboard:
    def __init__(self):
        self.checker = ApplicationStatusChecker()
        self.apps_data = []
        self.filters = {}
        
    def authenticate(self):
        """Authenticate with ArgoCD"""
        print(f"{Colors.CYAN}🔐 Authenticating with ArgoCD...{Colors.RESET}")
        self.checker.token = self.checker.get_token()
        if not self.checker.token:
            return False
        
        # Test permissions and cache applications
        return self.checker.test_permissions()
    
    def apply_filters(self, apps, **filters):
        """Apply various filters to application list"""
        filtered_apps = []
        
        for app in apps:
            metadata = app["metadata"]
            spec = app["spec"]
            status = app["status"]
            
            # Namespace filter
            if "namespaces" in filters and filters["namespaces"]:
                app_namespace = metadata.get("namespace", "default")
                if app_namespace not in filters["namespaces"]:
                    continue
            
            # Name pattern filter
            if "name_patterns" in filters and filters["name_patterns"]:
                app_name = metadata["name"]
                if not any(pattern.lower() in app_name.lower() for pattern in filters["name_patterns"]):
                    continue
            
            # Health status filter
            if "health_statuses" in filters and filters["health_statuses"]:
                health = status.get("health", {}).get("status", "Unknown")
                if health not in filters["health_statuses"]:
                    continue
            
            # Sync status filter
            if "sync_statuses" in filters and filters["sync_statuses"]:
                sync = status.get("sync", {}).get("status", "Unknown")
                if sync not in filters["sync_statuses"]:
                    continue
            
            # Project filter
            if "projects" in filters and filters["projects"]:
                project = spec.get("project", "default")
                if project not in filters["projects"]:
                    continue
            
            # Repository filter
            if "repositories" in filters and filters["repositories"]:
                # Handle both single source and multiple sources
                if "sources" in spec:
                    repo_urls = [src.get("repoURL", "") for src in spec["sources"]]
                else:
                    repo_urls = [spec.get("source", {}).get("repoURL", "")]
                
                if not any(any(repo_filter in repo_url for repo_filter in filters["repositories"]) 
                          for repo_url in repo_urls):
                    continue
            
            filtered_apps.append(app)
        
        return filtered_apps
    
    def get_application_summary(self, app):
        """Get summary info for an application"""
        metadata = app["metadata"]
        spec = app["spec"]
        status = app["status"]
        
        # Handle both single source and multiple sources
        if "sources" in spec:
            source = spec["sources"][0] if spec["sources"] else {}
        else:
            source = spec.get("source", {})
        
        # Get last sync time
        last_sync = "N/A"
        if status.get("operationState"):
            last_sync = status["operationState"].get("finishedAt", "N/A")
        elif status.get("history"):
            history = status["history"]
            if history:
                last_sync = history[-1].get("deployedAt", "N/A")
        
        # Format timestamp
        if last_sync != "N/A":
            try:
                dt = datetime.fromisoformat(last_sync.replace('Z', '+00:00'))
                last_sync = dt.strftime("%Y-%m-%d %H:%M:%S")
            except:
                pass
        
        return {
            "name": metadata["name"],
            "namespace": metadata.get("namespace", "default"),
            "project": spec.get("project", "default"),
            "health": status.get("health", {}).get("status", "Unknown"),
            "sync": status.get("sync", {}).get("status", "Unknown"),
            "repository": source.get("repoURL", "N/A"),
            "path": source.get("path", ""),
            "target_revision": source.get("targetRevision", "N/A"),
            "destination_cluster": spec["destination"].get("server", "N/A"),
            "destination_namespace": spec["destination"].get("namespace", "N/A"),
            "created": metadata.get("creationTimestamp", "N/A"),
            "last_sync": last_sync,
            "sync_revision": status.get("sync", {}).get("revision", "N/A")
        }
    
    def fetch_applications_with_details(self, **filters):
        """Fetch all applications and apply filters"""
        print(f"{Colors.CYAN}📡 Fetching applications data...{Colors.RESET}")
        
        if not self.checker.cached_applications:
            print(f"{Colors.RED}❌ No cached applications available{Colors.RESET}")
            return []
        
        # Apply filters
        filtered_apps = self.apply_filters(self.checker.cached_applications, **filters)
        
        print(f"{Colors.GREEN}✅ Found {len(filtered_apps)} applications matching criteria{Colors.RESET}")
        
        # Get detailed summary for each app
        apps_summary = []
        for app in filtered_apps:
            summary = self.get_application_summary(app)
            apps_summary.append(summary)
        
        self.apps_data = apps_summary
        return apps_summary
    
    def print_dashboard_summary(self):
        """Print dashboard overview"""
        if not self.apps_data:
            print(f"{Colors.RED}❌ No application data available{Colors.RESET}")
            return
        
        print(f"\n{Colors.BOLD}{Colors.CYAN}🏥 ENHANCED ARGOCD DASHBOARD{Colors.RESET}")
        print(f"{Colors.CYAN}={'='*70}{Colors.RESET}")
        print(f"{Colors.WHITE}⏰ Generated: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}{Colors.RESET}")
        
        # Calculate statistics
        total_apps = len(self.apps_data)
        health_stats = {}
        sync_stats = {}
        namespace_stats = {}
        project_stats = {}
        
        for app in self.apps_data:
            # Health statistics
            health = app["health"]
            health_stats[health] = health_stats.get(health, 0) + 1
            
            # Sync statistics
            sync = app["sync"]
            sync_stats[sync] = sync_stats.get(sync, 0) + 1
            
            # Namespace statistics
            namespace = app["namespace"]
            namespace_stats[namespace] = namespace_stats.get(namespace, 0) + 1
            
            # Project statistics
            project = app["project"]
            project_stats[project] = project_stats.get(project, 0) + 1
        
        # Print overall statistics
        print(f"\n{Colors.BOLD}{Colors.BLUE}📊 OVERVIEW ({total_apps} applications){Colors.RESET}")
        print(f"{Colors.BLUE}─{Colors.RESET}" * 50)
        
        # Health breakdown
        print(f"{Colors.WHITE}Health Status:{Colors.RESET}")
        for health, count in sorted(health_stats.items()):
            icon = {"Healthy": "🟢", "Progressing": "🟡", "Degraded": "🔴", "Unknown": "⚪"}.get(health, "⚪")
            percentage = (count / total_apps) * 100
            print(f"  {icon} {health:12}: {count:3} ({percentage:5.1f}%)")
        
        # Sync breakdown
        print(f"\n{Colors.WHITE}Sync Status:{Colors.RESET}")
        for sync, count in sorted(sync_stats.items()):
            icon = "✅" if sync == "Synced" else "❌"
            percentage = (count / total_apps) * 100
            print(f"  {icon} {sync:12}: {count:3} ({percentage:5.1f}%)")
        
        # Top namespaces
        print(f"\n{Colors.WHITE}Top Namespaces:{Colors.RESET}")
        for namespace, count in sorted(namespace_stats.items(), key=lambda x: x[1], reverse=True)[:5]:
            percentage = (count / total_apps) * 100
            print(f"  📁 {namespace:20}: {count:3} ({percentage:5.1f}%)")
        
        # Top projects
        print(f"\n{Colors.WHITE}Top Projects:{Colors.RESET}")
        for project, count in sorted(project_stats.items(), key=lambda x: x[1], reverse=True)[:5]:
            percentage = (count / total_apps) * 100
            print(f"  📂 {project:20}: {count:3} ({percentage:5.1f}%)")
    
    def print_detailed_table(self, max_rows=None):
        """Print detailed application table"""
        if not self.apps_data:
            print(f"{Colors.RED}❌ No application data available{Colors.RESET}")
            return
        
        print(f"\n{Colors.BOLD}{Colors.MAGENTA}📋 DETAILED APPLICATION STATUS{Colors.RESET}")
        print(f"{Colors.MAGENTA}─{Colors.RESET}" * 70)
        
        # Prepare table data
        table_data = []
        headers = ["Application", "Namespace", "Health", "Sync", "Project", "Last Sync"]
        
        apps_to_show = self.apps_data[:max_rows] if max_rows else self.apps_data
        
        for app in apps_to_show:
            # Color code health
            health = app["health"]
            health_icon = {"Healthy": "🟢", "Progressing": "🟡", "Degraded": "🔴", "Unknown": "⚪"}.get(health, "⚪")
            health_colored = f"{health_icon} {health}"
            
            # Color code sync
            sync = app["sync"]
            sync_icon = "✅" if sync == "Synced" else "❌"
            sync_colored = f"{sync_icon} {sync}"
            
            # Truncate long names
            app_name = app["name"][:25] + "..." if len(app["name"]) > 25 else app["name"]
            namespace = app["namespace"][:15] + "..." if len(app["namespace"]) > 15 else app["namespace"]
            project = app["project"][:15] + "..." if len(app["project"]) > 15 else app["project"]
            last_sync = app["last_sync"][:19] if app["last_sync"] != "N/A" else "N/A"
            
            table_data.append([
                app_name,
                namespace,
                health_colored,
                sync_colored,
                project,
                last_sync
            ])
        
        print(tabulate(table_data, headers=headers, tablefmt="grid", maxcolwidths=[25, 15, 15, 15, 15, 19]))
        
        if max_rows and len(self.apps_data) > max_rows:
            print(f"\n{Colors.YELLOW}... and {len(self.apps_data) - max_rows} more applications{Colors.RESET}")
    
    def save_report_to_json(self, filename, include_metadata=True):
        """Save dashboard report to JSON file"""
        try:
            report_data = {
                "generated_at": datetime.now().isoformat(),
                "total_applications": len(self.apps_data),
                "filters_applied": self.filters,
                "applications": self.apps_data
            }
            
            if include_metadata:
                # Add summary statistics
                health_stats = {}
                sync_stats = {}
                for app in self.apps_data:
                    health_stats[app["health"]] = health_stats.get(app["health"], 0) + 1
                    sync_stats[app["sync"]] = sync_stats.get(app["sync"], 0) + 1
                
                report_data["summary"] = {
                    "health_breakdown": health_stats,
                    "sync_breakdown": sync_stats
                }
            
            with open(filename, 'w') as f:
                json.dump(report_data, f, indent=2, default=str)
            
            print(f"{Colors.GREEN}✅ Report saved to {filename}{Colors.RESET}")
            return True
            
        except Exception as e:
            print(f"{Colors.RED}❌ Failed to save JSON report: {e}{Colors.RESET}")
            return False
    
    def save_report_to_csv(self, filename):
        """Save dashboard report to CSV file"""
        try:
            with open(filename, 'w', newline='') as csvfile:
                if not self.apps_data:
                    print(f"{Colors.RED}❌ No data to save{Colors.RESET}")
                    return False
                
                fieldnames = list(self.apps_data[0].keys())
                writer = csv.DictWriter(csvfile, fieldnames=fieldnames)
                
                writer.writeheader()
                for app in self.apps_data:
                    writer.writerow(app)
            
            print(f"{Colors.GREEN}✅ CSV report saved to {filename}{Colors.RESET}")
            return True
            
        except Exception as e:
            print(f"{Colors.RED}❌ Failed to save CSV report: {e}{Colors.RESET}")
            return False
    
    def save_health_filtered_reports(self, base_filename="health_report"):
        """Save separate reports for each health status"""
        health_categories = {}
        
        # Group by health status
        for app in self.apps_data:
            health = app["health"]
            if health not in health_categories:
                health_categories[health] = []
            health_categories[health].append(app)
        
        saved_files = []
        
        for health, apps in health_categories.items():
            filename = f"{base_filename}_{health.lower()}.json"
            
            report_data = {
                "generated_at": datetime.now().isoformat(),
                "health_status": health,
                "total_applications": len(apps),
                "applications": apps
            }
            
            try:
                with open(filename, 'w') as f:
                    json.dump(report_data, f, indent=2, default=str)
                
                print(f"{Colors.GREEN}✅ {health} applications saved to {filename} ({len(apps)} apps){Colors.RESET}")
                saved_files.append(filename)
                
            except Exception as e:
                print(f"{Colors.RED}❌ Failed to save {health} report: {e}{Colors.RESET}")
        
        return saved_files
    
    def interactive_filter_builder(self):
        """Interactive filter builder"""
        print(f"\n{Colors.BOLD}{Colors.CYAN}🔧 INTERACTIVE FILTER BUILDER{Colors.RESET}")
        print(f"{Colors.CYAN}─{Colors.RESET}" * 50)
        
        filters = {}
        
        # Get available options from cached applications
        if not self.checker.cached_applications:
            print(f"{Colors.RED}❌ No applications data available{Colors.RESET}")
            return filters
        
        # Extract available options
        namespaces = set()
        projects = set()
        health_statuses = set()
        sync_statuses = set()
        
        for app in self.checker.cached_applications:
            namespaces.add(app["metadata"].get("namespace", "default"))
            projects.add(app["spec"].get("project", "default"))
            health_statuses.add(app["status"].get("health", {}).get("status", "Unknown"))
            sync_statuses.add(app["status"].get("sync", {}).get("status", "Unknown"))
        
        print(f"\n{Colors.WHITE}Available options in your ArgoCD:{Colors.RESET}")
        print(f"📁 Namespaces: {', '.join(sorted(namespaces))}")
        print(f"📂 Projects: {', '.join(sorted(projects))}")
        print(f"🏥 Health statuses: {', '.join(sorted(health_statuses))}")
        print(f"🔄 Sync statuses: {', '.join(sorted(sync_statuses))}")
        
        # Interactive filter selection
        while True:
            print(f"\n{Colors.YELLOW}🎯 FILTER OPTIONS:{Colors.RESET}")
            print("1. Filter by namespaces")
            print("2. Filter by projects")
            print("3. Filter by health status")
            print("4. Filter by sync status")
            print("5. Filter by name patterns")
            print("6. Show current filters")
            print("7. Clear all filters")
            print("8. Apply filters and continue")
            print("9. Exit without applying")
            
            choice = input(f"\n{Colors.CYAN}Select option (1-9): {Colors.RESET}").strip()
            
            if choice == "1":
                print(f"\nAvailable namespaces: {', '.join(sorted(namespaces))}")
                selected = input("Enter namespaces (comma-separated): ").strip()
                if selected:
                    filters["namespaces"] = [ns.strip() for ns in selected.split(",")]
                    print(f"{Colors.GREEN}✅ Namespace filter applied{Colors.RESET}")
            
            elif choice == "2":
                print(f"\nAvailable projects: {', '.join(sorted(projects))}")
                selected = input("Enter projects (comma-separated): ").strip()
                if selected:
                    filters["projects"] = [p.strip() for p in selected.split(",")]
                    print(f"{Colors.GREEN}✅ Project filter applied{Colors.RESET}")
            
            elif choice == "3":
                print(f"\nAvailable health statuses: {', '.join(sorted(health_statuses))}")
                selected = input("Enter health statuses (comma-separated): ").strip()
                if selected:
                    filters["health_statuses"] = [h.strip() for h in selected.split(",")]
                    print(f"{Colors.GREEN}✅ Health filter applied{Colors.RESET}")
            
            elif choice == "4":
                print(f"\nAvailable sync statuses: {', '.join(sorted(sync_statuses))}")
                selected = input("Enter sync statuses (comma-separated): ").strip()
                if selected:
                    filters["sync_statuses"] = [s.strip() for s in selected.split(",")]
                    print(f"{Colors.GREEN}✅ Sync filter applied{Colors.RESET}")
            
            elif choice == "5":
                selected = input("Enter name patterns (comma-separated): ").strip()
                if selected:
                    filters["name_patterns"] = [p.strip() for p in selected.split(",")]
                    print(f"{Colors.GREEN}✅ Name pattern filter applied{Colors.RESET}")
            
            elif choice == "6":
                if filters:
                    print(f"\n{Colors.CYAN}Current filters:{Colors.RESET}")
                    for key, value in filters.items():
                        print(f"  {key}: {value}")
                else:
                    print(f"\n{Colors.YELLOW}No filters applied{Colors.RESET}")
            
            elif choice == "7":
                filters.clear()
                print(f"{Colors.YELLOW}🧹 All filters cleared{Colors.RESET}")
            
            elif choice == "8":
                self.filters = filters
                print(f"{Colors.GREEN}✅ Filters applied and saved{Colors.RESET}")
                return filters
            
            elif choice == "9":
                print(f"{Colors.YELLOW}👋 Exiting without applying filters{Colors.RESET}")
                return {}
            
            else:
                print(f"{Colors.RED}❌ Invalid choice{Colors.RESET}")

def main():
    """Main function with comprehensive CLI"""
    parser = argparse.ArgumentParser(
        description="Enhanced ArgoCD Dashboard with filtering and reporting",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog=f"""
Examples:
  {Colors.CYAN}# Interactive mode with filter builder{Colors.RESET}
  python enhanced_dashboard.py --interactive
  
  {Colors.CYAN}# Filter by specific namespaces{Colors.RESET}
  python enhanced_dashboard.py --namespaces "prod,staging" --save-json report.json
  
  {Colors.CYAN}# Filter by health status and save separate reports{Colors.RESET}
  python enhanced_dashboard.py --health "Degraded,Unknown" --save-health-reports
  
  {Colors.CYAN}# Show only unhealthy applications{Colors.RESET}
  python enhanced_dashboard.py --health "Degraded,Unknown,Progressing" --max-rows 20
  
  {Colors.CYAN}# Filter by project and save CSV{Colors.RESET}
  python enhanced_dashboard.py --projects "default,production" --save-csv apps.csv
        """
    )
    
    # Filter options
    parser.add_argument("--namespaces", "-ns", help="Comma-separated list of namespaces to include")
    parser.add_argument("--projects", "-p", help="Comma-separated list of projects to include")
    parser.add_argument("--health", help="Comma-separated list of health statuses (Healthy,Progressing,Degraded,Unknown)")
    parser.add_argument("--sync", help="Comma-separated list of sync statuses (Synced,OutOfSync,Unknown)")
    parser.add_argument("--name-patterns", help="Comma-separated list of name patterns to match")
    parser.add_argument("--repositories", help="Comma-separated list of repository patterns to match")
    
    # Output options
    parser.add_argument("--save-json", help="Save report to JSON file")
    parser.add_argument("--save-csv", help="Save report to CSV file")
    parser.add_argument("--save-health-reports", action="store_true", help="Save separate reports for each health status")
    parser.add_argument("--max-rows", type=int, help="Maximum number of rows to display in table")
    
    # Interface options
    parser.add_argument("--interactive", "-i", action="store_true", help="Use interactive filter builder")
    parser.add_argument("--summary-only", action="store_true", help="Show only summary statistics")
    
    args = parser.parse_args()
    
    # Create dashboard
    dashboard = EnhancedDashboard()
    
    # Authenticate
    if not dashboard.authenticate():
        print(f"{Colors.RED}❌ Authentication failed{Colors.RESET}")
        sys.exit(1)
    
    # Build filters
    filters = {}
    
    if args.interactive:
        filters = dashboard.interactive_filter_builder()
    else:
        if args.namespaces:
            filters["namespaces"] = [ns.strip() for ns in args.namespaces.split(",")]
        if args.projects:
            filters["projects"] = [p.strip() for p in args.projects.split(",")]
        if args.health:
            filters["health_statuses"] = [h.strip() for h in args.health.split(",")]
        if args.sync:
            filters["sync_statuses"] = [s.strip() for s in args.sync.split(",")]
        if args.name_patterns:
            filters["name_patterns"] = [p.strip() for p in args.name_patterns.split(",")]
        if args.repositories:
            filters["repositories"] = [r.strip() for r in args.repositories.split(",")]
    
    dashboard.filters = filters
    
    # Fetch and filter applications
    apps_data = dashboard.fetch_applications_with_details(**filters)
    
    if not apps_data:
        print(f"{Colors.YELLOW}⚠️  No applications found matching the specified criteria{Colors.RESET}")
        sys.exit(0)
    
    # Display results
    dashboard.print_dashboard_summary()
    
    if not args.summary_only:
        dashboard.print_detailed_table(args.max_rows)
    
    # Save reports
    if args.save_json:
        dashboard.save_report_to_json(args.save_json)
    
    if args.save_csv:
        dashboard.save_report_to_csv(args.save_csv)
    
    if args.save_health_reports:
        dashboard.save_health_filtered_reports()
    
    print(f"\n{Colors.GREEN}✅ Dashboard generation completed!{Colors.RESET}")

if __name__ == "__main__":
    main()
