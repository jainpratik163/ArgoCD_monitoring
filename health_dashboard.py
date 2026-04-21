#!/usr/bin/env python3
"""
ArgoCD Health Dashboard - Monitor multiple applications
"""

import time
import os
from datetime import datetime, timedelta
import json

class HealthDashboard:
    def __init__(self, app_status_checker):
        self.checker = app_status_checker
        self.watch_list = []
    
    def add_to_watchlist(self, app_name, namespace=None):
        """Add application to monitoring watchlist"""
        self.watch_list.append({"name": app_name, "namespace": namespace})
    
    def auto_generate_watchlist(self, filter_criteria=None):
        """Auto-generate watchlist from all available applications"""
        print(f"🔍 Auto-generating watchlist from available applications...")
        
        # Ensure we have applications cached
        if self.checker.cached_applications is None:
            print("📡 Fetching applications list...")
            self.checker.test_permissions()
        
        all_apps = self.checker.cached_applications or []
        filtered_apps = []
        
        # Apply filters if provided
        if filter_criteria:
            for app in all_apps:
                app_name = app["metadata"]["name"]
                app_namespace = app["metadata"].get("namespace", "default")
                
                # Filter by namespace
                if "namespace" in filter_criteria:
                    if app_namespace not in filter_criteria["namespace"]:
                        continue
                
                # Filter by name pattern
                if "name_pattern" in filter_criteria:
                    if not any(pattern in app_name for pattern in filter_criteria["name_pattern"]):
                        continue
                
                # Filter by health status
                if "health_status" in filter_criteria:
                    health = app.get("status", {}).get("health", {}).get("status", "Unknown")
                    if health not in filter_criteria["health_status"]:
                        continue
                
                # Filter by project
                if "project" in filter_criteria:
                    project = app.get("spec", {}).get("project", "default")
                    if project not in filter_criteria["project"]:
                        continue
                
                filtered_apps.append(app)
        else:
            filtered_apps = all_apps
        
        # Convert to watchlist format
        self.watch_list = []
        for app in filtered_apps:
            self.watch_list.append({
                "name": app["metadata"]["name"],
                "namespace": app["metadata"].get("namespace", "default")
            })
        
        print(f"✅ Generated watchlist with {len(self.watch_list)} applications")
        return self.watch_list
    
    def interactive_watchlist_builder(self):
        """Interactive watchlist builder"""
        print(f"\n🛠️  INTERACTIVE WATCHLIST BUILDER")
        print("─" * 50)
        
        # Ensure we have applications cached
        if self.checker.cached_applications is None:
            print("📡 Fetching applications list...")
            self.checker.test_permissions()
        
        all_apps = self.checker.cached_applications or []
        
        # Show available options
        print(f"\n📋 Available Applications: {len(all_apps)}")
        
        # Get unique namespaces
        namespaces = set()
        projects = set()
        for app in all_apps:
            namespaces.add(app["metadata"].get("namespace", "default"))
            projects.add(app.get("spec", {}).get("project", "default"))
        
        print(f"📁 Available Namespaces: {', '.join(sorted(namespaces))}")
        print(f"📂 Available Projects: {', '.join(sorted(projects))}")
        
        # Interactive menu
        while True:
            print(f"\n🎯 WATCHLIST BUILDER OPTIONS:")
            print("1. Add all applications")
            print("2. Filter by namespace")
            print("3. Filter by name pattern")
            print("4. Filter by project")
            print("5. Filter by health status")
            print("6. Add specific applications manually")
            print("7. Show current watchlist")
            print("8. Save and exit")
            print("9. Exit without saving")
            
            choice = input("\nSelect option (1-9): ").strip()
            
            if choice == "1":
                self.auto_generate_watchlist()
                print(f"✅ Added all {len(self.watch_list)} applications to watchlist")
            
            elif choice == "2":
                print(f"\nAvailable namespaces: {', '.join(sorted(namespaces))}")
                selected_ns = input("Enter namespaces (comma-separated): ").strip().split(",")
                selected_ns = [ns.strip() for ns in selected_ns if ns.strip()]
                if selected_ns:
                    self.auto_generate_watchlist({"namespace": selected_ns})
            
            elif choice == "3":
                patterns = input("Enter name patterns (comma-separated): ").strip().split(",")
                patterns = [p.strip() for p in patterns if p.strip()]
                if patterns:
                    self.auto_generate_watchlist({"name_pattern": patterns})
            
            elif choice == "4":
                print(f"\nAvailable projects: {', '.join(sorted(projects))}")
                selected_projects = input("Enter projects (comma-separated): ").strip().split(",")
                selected_projects = [p.strip() for p in selected_projects if p.strip()]
                if selected_projects:
                    self.auto_generate_watchlist({"project": selected_projects})
            
            elif choice == "5":
                print("\nHealth status options: Healthy, Progressing, Degraded, Unknown")
                selected_health = input("Enter health statuses (comma-separated): ").strip().split(",")
                selected_health = [h.strip() for h in selected_health if h.strip()]
                if selected_health:
                    self.auto_generate_watchlist({"health_status": selected_health})
            
            elif choice == "6":
                app_name = input("Enter application name: ").strip()
                app_namespace = input("Enter namespace (optional): ").strip() or None
                if app_name:
                    self.add_to_watchlist(app_name, app_namespace)
                    print(f"✅ Added {app_name} to watchlist")
            
            elif choice == "7":
                if self.watch_list:
                    print(f"\n📋 Current Watchlist ({len(self.watch_list)} applications):")
                    for i, app in enumerate(self.watch_list, 1):
                        print(f"  {i}. {app['name']} (namespace: {app.get('namespace', 'default')})")
                else:
                    print("\n📋 Watchlist is empty")
            
            elif choice == "8":
                if self.watch_list:
                    filename = input("Enter filename (default: watchlist.json): ").strip() or "watchlist.json"
                    self.save_watchlist_to_file(filename)
                    print(f"✅ Watchlist saved to {filename}")
                else:
                    print("⚠️  Watchlist is empty, nothing to save")
                break
            
            elif choice == "9":
                print("👋 Exiting without saving")
                break
            
            else:
                print("❌ Invalid choice, please try again")
    
    def create_preset_watchlists(self):
        """Create common preset watchlists"""
        print(f"\n🎨 CREATING PRESET WATCHLISTS")
        print("─" * 40)
        
        # Ensure we have applications cached
        if self.checker.cached_applications is None:
            self.checker.test_permissions()
        
        all_apps = self.checker.cached_applications or []
        
        presets = {
            "production": {"namespace": ["production", "prod"]},
            "staging": {"namespace": ["staging", "stage"]},
            "development": {"namespace": ["development", "dev"]},
            "billing": {"name_pattern": ["billing", "invoice", "payment"]},
            "critical": {"health_status": ["Degraded", "Unknown"]},
            "out_of_sync": {"name_pattern": ["*"]},  # Will be filtered by sync status
        }
        
        for preset_name, criteria in presets.items():
            print(f"📝 Creating {preset_name} watchlist...")
            
            # Special handling for out_of_sync
            if preset_name == "out_of_sync":
                out_of_sync_apps = []
                for app in all_apps:
                    sync_status = app.get("status", {}).get("sync", {}).get("status", "Unknown")
                    if sync_status != "Synced":
                        out_of_sync_apps.append({
                            "name": app["metadata"]["name"],
                            "namespace": app["metadata"].get("namespace", "default")
                        })
                
                if out_of_sync_apps:
                    filename = f"watchlist_{preset_name}.json"
                    with open(filename, 'w') as f:
                        json.dump(out_of_sync_apps, f, indent=2)
                    print(f"  ✅ Saved {len(out_of_sync_apps)} out-of-sync applications to {filename}")
                else:
                    print(f"  ℹ️  No out-of-sync applications found")
            else:
                temp_watchlist = self.watch_list.copy()
                self.auto_generate_watchlist(criteria)
                
                if self.watch_list:
                    filename = f"watchlist_{preset_name}.json"
                    self.save_watchlist_to_file(filename)
                    print(f"  ✅ Saved {len(self.watch_list)} applications to {filename}")
                else:
                    print(f"  ℹ️  No applications found matching {preset_name} criteria")
                
                self.watch_list = temp_watchlist
    
    def load_watchlist_from_file(self, filepath):
        """Load watchlist from JSON file"""
        try:
            with open(filepath, 'r') as f:
                self.watch_list = json.load(f)
        except FileNotFoundError:
            print(f"⚠️  Watchlist file {filepath} not found")
    
    def save_watchlist_to_file(self, filepath):
        """Save watchlist to JSON file"""
        with open(filepath, 'w') as f:
            json.dump(self.watch_list, f, indent=2)
    
    def get_health_summary(self):
        """Get health summary of all watched applications"""
        summary = {
            "healthy": 0,
            "progressing": 0,
            "degraded": 0,
            "unknown": 0,
            "out_of_sync": 0,
            "applications": []
        }
        
        for app_config in self.watch_list:
            app = self.checker.fetch_application(app_config["name"], app_config.get("namespace"))
            if app:
                health = app["status"]["health"]["status"]
                sync = app["status"]["sync"]["status"]
                
                app_summary = {
                    "name": app_config["name"],
                    "namespace": app_config.get("namespace", "default"),
                    "health": health,
                    "sync": sync,
                    "last_sync": app["status"].get("operationState", {}).get("finishedAt", "N/A")
                }
                
                summary["applications"].append(app_summary)
                
                # Count health statuses
                if health == "Healthy":
                    summary["healthy"] += 1
                elif health == "Progressing":
                    summary["progressing"] += 1
                elif health == "Degraded":
                    summary["degraded"] += 1
                else:
                    summary["unknown"] += 1
                
                if sync != "Synced":
                    summary["out_of_sync"] += 1
        
        return summary
    
    def print_dashboard(self):
        """Print health dashboard"""
        print(f"\n🏥 ARGOCD HEALTH DASHBOARD")
        print(f"{'='*60}")
        print(f"⏰ Last Updated: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
        
        summary = self.get_health_summary()
        
        # Overall stats
        total = len(summary["applications"])
        print(f"\n📊 OVERVIEW ({total} applications)")
        print(f"─" * 30)
        print(f"🟢 Healthy:     {summary['healthy']}")
        print(f"🟡 Progressing: {summary['progressing']}")
        print(f"🔴 Degraded:    {summary['degraded']}")
        print(f"⚪ Unknown:     {summary['unknown']}")
        print(f"🔄 Out of Sync: {summary['out_of_sync']}")
        
        # Application details
        print(f"\n📋 APPLICATION STATUS")
        print(f"─" * 60)
        
        table_data = []
        for app in summary["applications"]:
            health_icon = {
                "Healthy": "🟢",
                "Progressing": "🟡", 
                "Degraded": "🔴",
                "Unknown": "⚪"
            }.get(app["health"], "⚪")
            
            sync_icon = "✅" if app["sync"] == "Synced" else "❌"
            
            table_data.append([
                f"{health_icon} {app['name']}",
                app["namespace"],
                app["health"],
                f"{sync_icon} {app['sync']}",
                app["last_sync"][:19] if app["last_sync"] != "N/A" else "N/A"
            ])
        
        from tabulate import tabulate
        headers = ["Application", "Namespace", "Health", "Sync", "Last Sync"]
        print(tabulate(table_data, headers=headers, tablefmt="grid"))
    
    def watch_mode(self, interval=30):
        """Continuous monitoring mode"""
        print(f"🔍 Starting watch mode (refresh every {interval}s)")
        print("Press Ctrl+C to stop")
        
        try:
            while True:
                os.system('clear' if os.name == 'posix' else 'cls')
                self.print_dashboard()
                time.sleep(interval)
        except KeyboardInterrupt:
            print("\n👋 Monitoring stopped")

# Example usage in main app
def create_sample_watchlist():
    """Create a sample watchlist"""
    watchlist = [
        {"name": "bill", "namespace": "tr-ns"},
        {"name": "account", "namespace": "tr-ns"},
        {"name": "cust", "namespace": "tr-ns"}
    ]
    
    with open("/Users/pratijai/Desktop/kachra/GENAI/ArgoCD/watchlist.json", "w") as f:
        json.dump(watchlist, f, indent=2)
    
    print("📝 Sample watchlist created: watchlist.json")
