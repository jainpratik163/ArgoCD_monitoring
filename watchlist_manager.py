#!/usr/bin/env python3
"""
Standalone Watchlist Manager - Easy watchlist creation without manual JSON editing
"""

import os
import sys
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from app_status_checker import ApplicationStatusChecker
from health_dashboard import HealthDashboard

def main():
    print("🎯 ARGOCD WATCHLIST MANAGER")
    print("=" * 50)
    
    # Initialize
    checker = ApplicationStatusChecker()
    dashboard = HealthDashboard(checker)
    
    # Authenticate
    print("🔐 Authenticating with ArgoCD...")
    checker.token = checker.get_token()
    if not checker.token:
        print("❌ Authentication failed")
        return
    
    print("✅ Authentication successful")
    
    # Main menu
    while True:
        print(f"\n📋 WATCHLIST MANAGEMENT OPTIONS:")
        print("1. 🛠️  Interactive Watchlist Builder")
        print("2. ⚡ Auto-Generate by Namespace")
        print("3. 🎨 Create Preset Watchlists")
        print("4. 🔍 Auto-Generate by Name Pattern")
        print("5. 📊 Show Current Watchlists")
        print("6. 🧹 Clean Old Watchlists")
        print("7. 👋 Exit")
        
        choice = input("\nSelect option (1-7): ").strip()
        
        if choice == "1":
            dashboard.interactive_watchlist_builder()
        
        elif choice == "2":
            # Get available namespaces
            if checker.cached_applications is None:
                checker.test_permissions()
            
            namespaces = set()
            for app in checker.cached_applications or []:
                namespaces.add(app["metadata"].get("namespace", "default"))
            
            print(f"\n📁 Available Namespaces:")
            for i, ns in enumerate(sorted(namespaces), 1):
                app_count = sum(1 for app in checker.cached_applications 
                              if app["metadata"].get("namespace", "default") == ns)
                print(f"  {i}. {ns} ({app_count} apps)")
            
            selected_ns = input(f"\nEnter namespace name: ").strip()
            if selected_ns:
                dashboard.auto_generate_watchlist({"namespace": [selected_ns]})
                filename = f"watchlist_{selected_ns.replace('-', '_')}.json"
                dashboard.save_watchlist_to_file(filename)
                print(f"✅ Created {filename} with {len(dashboard.watch_list)} applications")
        
        elif choice == "3":
            dashboard.create_preset_watchlists()
        
        elif choice == "4":
            pattern = input("Enter name pattern (e.g., 'billing', 'api', 'service'): ").strip()
            if pattern:
                dashboard.auto_generate_watchlist({"name_pattern": [pattern]})
                filename = f"watchlist_{pattern}.json"
                dashboard.save_watchlist_to_file(filename)
                print(f"✅ Created {filename} with {len(dashboard.watch_list)} applications")
        
        elif choice == "5":
            # Show existing watchlists
            import glob
            watchlist_files = glob.glob("watchlist*.json")
            
            if watchlist_files:
                print(f"\n📄 Found {len(watchlist_files)} watchlist files:")
                for file in sorted(watchlist_files):
                    try:
                        import json
                        with open(file, 'r') as f:
                            data = json.load(f)
                        print(f"  📄 {file}: {len(data)} applications")
                    except:
                        print(f"  📄 {file}: (invalid file)")
            else:
                print(f"\n📄 No watchlist files found")
        
        elif choice == "6":
            # Clean old watchlists
            import glob
            watchlist_files = glob.glob("watchlist*.json")
            
            if watchlist_files:
                print(f"\n🧹 Found {len(watchlist_files)} watchlist files:")
                for file in sorted(watchlist_files):
                    print(f"  📄 {file}")
                
                confirm = input("\nDelete all watchlist files? (y/N): ").strip().lower()
                if confirm == 'y':
                    for file in watchlist_files:
                        os.remove(file)
                        print(f"  🗑️  Deleted {file}")
                    print(f"✅ Cleaned {len(watchlist_files)} files")
                else:
                    print("❌ Cancelled")
            else:
                print(f"\n📄 No watchlist files to clean")
        
        elif choice == "7":
            print("👋 Goodbye!")
            break
        
        else:
            print("❌ Invalid choice, please try again")

if __name__ == "__main__":
    main()
