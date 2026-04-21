#!/usr/bin/env python3
"""
Enhanced ArgoCD Application Manager
Combines status checking, monitoring, sync management, and resource inspection
"""

import argparse
import sys
import os
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from app_status_checker import ApplicationStatusChecker, Colors
from health_dashboard import HealthDashboard, create_sample_watchlist
from enhanced_dashboard import EnhancedDashboard
from sync_manager import SyncHistoryManager
from resource_inspector import inspect_failing_resources
from namespace_validator import validate_namespace_parameter, validate_namespaces_parameter
import time
from datetime import datetime

def validate_namespace_args(args, checker):
    """
    Centralized namespace validation for all commands
    
    Args:
        args: Parsed command line arguments
        checker: ApplicationStatusChecker instance
        
    Returns:
        bool: True if validation passes, False otherwise
    """
    # Validate single namespace parameter
    if hasattr(args, 'namespace') and args.namespace:
        if not validate_namespace_parameter(args.namespace, checker):
            return False
    
    # Validate multiple namespaces parameter  
    if hasattr(args, 'namespaces') and args.namespaces:
        if not validate_namespaces_parameter(args.namespaces, checker):
            return False
    
    # Validate target namespaces for trending
    if hasattr(args, 'target_namespaces') and args.target_namespaces:
        if not validate_namespaces_parameter(args.target_namespaces, checker):
            return False
    
    return True

def run_dashboard_watch_mode(dashboard, args):
    """Run dashboard in watch mode"""
    print(f"{Colors.YELLOW}👀 Starting dashboard watch mode (refresh every {args.watch_dashboard}s){Colors.RESET}")
    print(f"{Colors.YELLOW}Press Ctrl+C to stop{Colors.RESET}")
    
    try:
        while True:
            # Clear screen
            os.system('clear' if os.name == 'posix' else 'cls')
            
            # Build filters
            filters = {}
            if args.namespaces:
                filters["namespaces"] = [ns.strip() for ns in args.namespaces.split(",")]
            if args.health:
                filters["health_statuses"] = [h.strip() for h in args.health.split(",")]
            if args.projects:
                filters["projects"] = [p.strip() for p in args.projects.split(",")]
            
            # Fetch and display
            apps_data = dashboard.fetch_applications_with_details(**filters)
            if apps_data:
                dashboard.print_dashboard_summary()
                
                if not args.summary_only:
                    dashboard.print_detailed_table(args.max_rows or 20)
            else:
                print(f"{Colors.YELLOW}⚠️  No applications found matching criteria{Colors.RESET}")
            
            print(f"\n{Colors.CYAN}⏰ Last updated: {datetime.now().strftime('%H:%M:%S')} | Next refresh in {args.watch_dashboard}s{Colors.RESET}")
            time.sleep(args.watch_dashboard)
            
    except KeyboardInterrupt:
        print(f"\n{Colors.YELLOW}👋 Dashboard watch mode stopped{Colors.RESET}")

def main():
    parser = argparse.ArgumentParser(
        description="Enhanced ArgoCD Application Manager",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog=f"""
Commands:
  {Colors.CYAN}status{Colors.RESET}     - Check application status (default)
  {Colors.CYAN}dashboard{Colors.RESET}  - Enhanced dashboard with filtering and reporting
  {Colors.CYAN}watch{Colors.RESET}      - Continuous monitoring mode
  {Colors.CYAN}history{Colors.RESET}    - Show sync history
  {Colors.CYAN}rollback{Colors.RESET}   - Interactive rollback menu
  {Colors.CYAN}inspect{Colors.RESET}    - Deep resource inspection
  {Colors.CYAN}tree{Colors.RESET}       - Show resource hierarchy tree
  {Colors.CYAN}sync{Colors.RESET}       - Trigger application sync
  {Colors.CYAN}watchlist{Colors.RESET}  - Manage monitoring watchlists
  {Colors.CYAN}trending{Colors.RESET}   - Historical and trending analysis
  {Colors.CYAN}monitor{Colors.RESET}    - Real-time interactive monitoring dashboard
  {Colors.CYAN}doctor{Colors.RESET}     - Comprehensive health analysis for a namespace

Dashboard Examples:
  {Colors.CYAN}python enhanced_argocd.py dashboard --interactive{Colors.RESET}
  {Colors.CYAN}python enhanced_argocd.py dashboard --namespaces "prod,staging" --save-json report.json{Colors.RESET}
  {Colors.CYAN}python enhanced_argocd.py dashboard --health "Degraded,Unknown" --save-health-reports{Colors.RESET}

Other Examples:
  {Colors.CYAN}python enhanced_argocd.py status my-app --namespace default{Colors.RESET}
  {Colors.CYAN}python enhanced_argocd.py watch --interval 60{Colors.RESET}
  {Colors.CYAN}python enhanced_argocd.py history my-app{Colors.RESET}
  {Colors.CYAN}python enhanced_argocd.py rollback my-app{Colors.RESET}
  {Colors.CYAN}python enhanced_argocd.py inspect my-app --namespace default{Colors.RESET}
  {Colors.CYAN}python enhanced_argocd.py tree my-app --namespace default{Colors.RESET}
  {Colors.CYAN}python enhanced_argocd.py trending --duration 5 --interval 30{Colors.RESET}
  {Colors.CYAN}python enhanced_argocd.py monitor{Colors.RESET}
  {Colors.CYAN}python enhanced_argocd.py monitor --namespace my-namespace{Colors.RESET}
  {Colors.CYAN}python enhanced_argocd.py doctor --namespace my-namespace{Colors.RESET}
        """
    )
    
    parser.add_argument("command", 
                       choices=["status", "dashboard", "watch", "history", "rollback", "inspect", "tree", "sync", "watchlist", "trending", "monitor", "doctor"],
                       help="Command to execute")
    
    parser.add_argument("app_name", nargs="?", help="Application name")
    parser.add_argument("--namespace", "-n", help="Application namespace")
    parser.add_argument("--interval", "-i", type=int, default=30, help="Watch interval in seconds")
    parser.add_argument("--watchlist", "-w", default="watchlist.json", help="Watchlist file path")
    parser.add_argument("--revision", "-r", help="Specific revision for sync/rollback")
    parser.add_argument("--dry-run", action="store_true", help="Dry run mode")
    parser.add_argument("--prune", action="store_true", help="Prune resources during sync")
    parser.add_argument("--interactive", action="store_true", help="Interactive filter/watchlist builder")
    parser.add_argument("--auto", action="store_true", help="Auto-generate watchlist")
    parser.add_argument("--presets", action="store_true", help="Create preset watchlists")
    parser.add_argument("--filter", help="Filter criteria for auto-generation")
    
    # Enhanced Dashboard Arguments
    parser.add_argument("--namespaces", help="Comma-separated list of namespaces for dashboard")
    parser.add_argument("--projects", help="Comma-separated list of projects for dashboard")
    parser.add_argument("--health", help="Comma-separated health statuses (Healthy,Progressing,Degraded,Unknown)")
    parser.add_argument("--sync", help="Comma-separated sync statuses (Synced,OutOfSync,Unknown)")
    parser.add_argument("--name-patterns", help="Comma-separated name patterns to match")
    parser.add_argument("--repositories", help="Comma-separated repository patterns")
    parser.add_argument("--save-json", help="Save dashboard report to JSON file")
    parser.add_argument("--save-csv", help="Save dashboard report to CSV file")
    parser.add_argument("--save-health-reports", action="store_true", help="Save separate reports for each health status")
    parser.add_argument("--max-rows", type=int, help="Maximum rows to display in dashboard table")
    parser.add_argument("--summary-only", action="store_true", help="Show only dashboard summary statistics")
    parser.add_argument("--watch-dashboard", type=int, metavar="SECONDS", help="Dashboard watch mode - refresh every N seconds")
    
    # Trending Analysis Arguments
    parser.add_argument("--duration", type=int, default=3, help="Data collection duration in minutes for trending analysis")
    parser.add_argument("--trend-interval", type=int, default=20, help="Snapshot interval in seconds for trending analysis")
    parser.add_argument("--target-namespaces", help="Comma-separated namespaces for trending (default: all)")
    
    args = parser.parse_args()
    
    # Initialize checker
    checker = ApplicationStatusChecker()
    
    # For commands that need namespace validation, we'll do it after successful authentication
    
    if args.command == "status":
        if not args.app_name:
            print(f"{Colors.RED}❌ Application name required for status command{Colors.RESET}")
            sys.exit(1)
        
        # Validate namespace after authentication (if token is available)
        if args.namespace and hasattr(checker, 'token') and checker.token:
            if not validate_namespace_parameter(args.namespace, checker):
                sys.exit(1)
        
        success = checker.print_application_status(args.app_name, args.namespace)
        sys.exit(0 if success else 1)
    
    elif args.command == "dashboard":
        print(f"{Colors.BOLD}{Colors.CYAN}🏥 ENHANCED ARGOCD DASHBOARD{Colors.RESET}")
        print(f"{Colors.CYAN}={'='*60}{Colors.RESET}")
        
        # Create enhanced dashboard instance
        dashboard = EnhancedDashboard()
        
        # Authenticate
        if not dashboard.authenticate():
            print(f"{Colors.RED}❌ Authentication failed{Colors.RESET}")
            sys.exit(1)
        
        # Handle watch mode
        if args.watch_dashboard:
            run_dashboard_watch_mode(dashboard, args)
            sys.exit(0)
        
        # Build filters from arguments
        filters = {}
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
        
        # Interactive mode
        if args.interactive:
            filters = dashboard.interactive_filter_builder()
        
        dashboard.filters = filters
        
        # Fetch and display data
        apps_data = dashboard.fetch_applications_with_details(**filters)
        
        if not apps_data:
            print(f"{Colors.YELLOW}⚠️  No applications found matching criteria{Colors.RESET}")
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
        
        print(f"\n{Colors.GREEN}✅ Dashboard completed successfully!{Colors.RESET}")
    
    elif args.command == "watch":
        # Authenticate first
        checker.token = checker.get_token()
        if not checker.token:
            sys.exit(1)
        
        dashboard = HealthDashboard(checker)
        
        if os.path.exists(args.watchlist):
            dashboard.load_watchlist_from_file(args.watchlist)
        else:
            print(f"⚠️  Watchlist file not found. Creating sample...")
            create_sample_watchlist()
            dashboard.load_watchlist_from_file(args.watchlist)
        
        dashboard.watch_mode(args.interval)
    
    elif args.command == "history":
        if not args.app_name:
            print(f"{Colors.RED}❌ Application name required for history command{Colors.RESET}")
            sys.exit(1)
        
        # Authenticate first
        checker.token = checker.get_token()
        if not checker.token:
            sys.exit(1)
        
        # Test permissions to cache applications
        if not checker.test_permissions():
            print(f"\n{Colors.RED}❌ Permission test failed. Cannot proceed.{Colors.RESET}")
            sys.exit(1)
        
        from app_status_checker import ARGOCD_SERVER
        sync_manager = SyncHistoryManager(ARGOCD_SERVER, checker.token, checker)
        sync_manager.print_sync_history(args.app_name, args.namespace)
    
    elif args.command == "rollback":
        if not args.app_name:
            print(f"{Colors.RED}❌ Application name required for rollback command{Colors.RESET}")
            sys.exit(1)
        
        # Authenticate first
        checker.token = checker.get_token()
        if not checker.token:
            sys.exit(1)
        
        # Test permissions to cache applications
        if not checker.test_permissions():
            print(f"\n{Colors.RED}❌ Permission test failed. Cannot proceed.{Colors.RESET}")
            sys.exit(1)
        
        from app_status_checker import ARGOCD_SERVER
        sync_manager = SyncHistoryManager(ARGOCD_SERVER, checker.token, checker)
        
        if args.revision:
            sync_manager.rollback_to_revision(args.app_name, args.revision)
        else:
            sync_manager.interactive_rollback(args.app_name, args.namespace)
    
    elif args.command == "inspect":
        if not args.app_name:
            print(f"{Colors.RED}❌ Application name required for inspect command{Colors.RESET}")
            sys.exit(1)
        
        # Authenticate first
        checker.token = checker.get_token()
        if not checker.token:
            sys.exit(1)
        
        # First show basic status
        success = checker.print_application_status(args.app_name, args.namespace)
        if success:
            # Then do deep inspection
            inspect_failing_resources(checker, args.app_name, args.namespace)
    
    elif args.command == "tree":
        if not args.app_name:
            print(f"{Colors.RED}❌ Application name required for tree command{Colors.RESET}")
            sys.exit(1)
        
        # Authenticate first
        checker.token = checker.get_token()
        if not checker.token:
            sys.exit(1)
        
        # Validate namespace if provided
        if args.namespace:
            if not validate_namespace_parameter(args.namespace, checker):
                sys.exit(1)
        
        from app_status_checker import ARGOCD_SERVER
        from resource_inspector import ResourceInspector
        
        # If no namespace provided or namespace fails, try to find the application first
        if not args.namespace:
            print(f"{Colors.YELLOW}💡 No namespace provided - discovering application location...{Colors.RESET}")
            app = checker.fetch_application(args.app_name)
            if not app:
                print(f"{Colors.RED}❌ Application '{args.app_name}' not found{Colors.RESET}")
                sys.exit(1)
            args.namespace = app["metadata"].get("namespace", "default")
            print(f"{Colors.GREEN}✅ Found application in namespace: {args.namespace}{Colors.RESET}")
        
        # Create resource inspector for tree functionality
        inspector = ResourceInspector(ARGOCD_SERVER, checker.token)
        
        print(f"\n{Colors.BOLD}{Colors.CYAN}🌳 ARGOCD RESOURCE TREE{Colors.RESET}")
        print(f"{Colors.CYAN}=" * 60 + f"{Colors.RESET}")
        print(f"📱 Application: {Colors.WHITE}{args.app_name}{Colors.RESET}")
        print(f"📍 Namespace: {Colors.WHITE}{args.namespace}{Colors.RESET}")
        
        # Get resource tree
        print(f"\n{Colors.YELLOW}🌳 Fetching resource tree...{Colors.RESET}")
        resource_tree = inspector.get_resource_tree(args.app_name, args.namespace)
        
        if resource_tree:
            print(f"{Colors.GREEN}✅ Resource tree retrieved successfully{Colors.RESET}")
            
            # Use the resource tree visualizer
            from resource_tree_visualizer import ResourceTreeExplorer
            explorer = ResourceTreeExplorer(ARGOCD_SERVER, checker.token)
            explorer.print_tree_structure(resource_tree)
            explorer.print_detailed_analysis(resource_tree)
        else:
            print(f"{Colors.RED}❌ Failed to retrieve resource tree{Colors.RESET}")
            sys.exit(1)
    
    elif args.command == "sync":
        if not args.app_name:
            print(f"{Colors.RED}❌ Application name required for sync command{Colors.RESET}")
            sys.exit(1)
        
        # Authenticate first
        checker.token = checker.get_token()
        if not checker.token:
            sys.exit(1)
        
        from app_status_checker import ARGOCD_SERVER
        sync_manager = SyncHistoryManager(ARGOCD_SERVER, checker.token, checker)
        
        result = sync_manager.trigger_sync(
            args.app_name, 
            revision=args.revision,
            prune=args.prune,
            dry_run=args.dry_run
        )
        
        if result:
            print(f"{Colors.GREEN}✅ Sync {'dry-run' if args.dry_run else 'operation'} initiated successfully{Colors.RESET}")
        else:
            print(f"{Colors.RED}❌ Sync operation failed{Colors.RESET}")
            sys.exit(1)
    
    elif args.command == "watchlist":
        # Authenticate first
        checker.token = checker.get_token()
        if not checker.token:
            sys.exit(1)
        
        dashboard = HealthDashboard(checker)
        
        if args.interactive:
            dashboard.interactive_watchlist_builder()
        elif args.presets:
            dashboard.create_preset_watchlists()
        elif args.auto:
            filter_criteria = {}
            
            if args.namespace:
                filter_criteria["namespace"] = [args.namespace]
            
            if args.filter:
                # Parse filter string like "name_pattern:billing,payment"
                parts = args.filter.split(":")
                if len(parts) == 2:
                    filter_type, values = parts
                    filter_criteria[filter_type] = values.split(",")
            
            watchlist = dashboard.auto_generate_watchlist(filter_criteria)
            filename = args.watchlist
            dashboard.save_watchlist_to_file(filename)
            print(f"{Colors.GREEN}✅ Auto-generated watchlist saved to {filename}{Colors.RESET}")
        else:
            print(f"{Colors.YELLOW}Watchlist management options:{Colors.RESET}")
            print(f"  {Colors.CYAN}--interactive{Colors.RESET}  : Interactive watchlist builder")
            print(f"  {Colors.CYAN}--auto{Colors.RESET}        : Auto-generate from all apps")
            print(f"  {Colors.CYAN}--presets{Colors.RESET}     : Create common preset watchlists")
            print(f"\nExamples:")
            print(f"  {Colors.CYAN}python enhanced_argocd.py watchlist --interactive{Colors.RESET}")
            print(f"  {Colors.CYAN}python enhanced_argocd.py watchlist --auto --namespace production{Colors.RESET}")
            print(f"  {Colors.CYAN}python enhanced_argocd.py watchlist --presets{Colors.RESET}")
    
    elif args.command == "trending":
        print(f"{Colors.BOLD}{Colors.CYAN}📈 ARGOCD TRENDING ANALYSIS{Colors.RESET}")
        print(f"{Colors.CYAN}=" * 60 + f"{Colors.RESET}")
        
        # Import and create trending analyzer
        from trending_analyzer import RealDataTrendingAnalyzer
        analyzer = RealDataTrendingAnalyzer()
        
        # Authenticate
        print("🔐 Authenticating with ArgoCD...")
        if not analyzer.authenticate():
            print(f"{Colors.RED}❌ Authentication failed!{Colors.RESET}")
            sys.exit(1)
        
        print(f"{Colors.GREEN}✅ Authentication successful!{Colors.RESET}")
        print()
        
        # Get available namespaces
        print("🏠 Available namespaces:")
        namespaces = analyzer.get_available_namespaces()
        if not namespaces:
            print(f"{Colors.RED}❌ No namespaces found!{Colors.RESET}")
            sys.exit(1)
        
        for i, (ns, count) in enumerate(sorted(namespaces.items()), 1):
            print(f"  {i:2d}. {ns:<30} ({count:3d} apps)")
        print()
        
        # Process namespace selection from args or interactive input
        target_namespaces = None
        if args.target_namespaces:
            # Parse from command line
            selected = [ns.strip() for ns in args.target_namespaces.split(',')]
            target_namespaces = [ns for ns in selected if ns in namespaces]
            if target_namespaces:
                total_apps = sum(namespaces[ns] for ns in target_namespaces)
                print(f"📊 Selected namespaces from args: {', '.join(target_namespaces)} ({total_apps} apps)")
            else:
                print(f"{Colors.YELLOW}⚠️  No valid namespaces found in args, using all{Colors.RESET}")
        else:
            # Interactive selection
            try:
                ns_choice = input("🎯 Enter namespace numbers (comma-separated) or 'all' for all namespaces (default: all): ").strip()
                
                if ns_choice and ns_choice.lower() != 'all':
                    try:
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
                
            except KeyboardInterrupt:
                print(f"\n{Colors.YELLOW}👋 Cancelled by user{Colors.RESET}")
                sys.exit(0)
        
        print()
        print(f"⏱️  Collection Duration: {args.duration} minutes")
        print(f"📊 Snapshot Interval: {args.trend_interval} seconds")
        print()
        
        # Collect and analyze data
        try:
            analyzer.collect_historical_data(
                duration_minutes=args.duration, 
                interval_seconds=args.trend_interval, 
                target_namespaces=target_namespaces
            )
            
            # Analyze the collected data
            analyzer.analyze_real_trends()
            
        except KeyboardInterrupt:
            print(f"\n\n{Colors.YELLOW}⏹️  Collection interrupted by user{Colors.RESET}")
            if len(analyzer.historical_snapshots) >= 2:
                print("📊 Analyzing partial data...")
                analyzer.analyze_real_trends()
            else:
                print(f"{Colors.RED}❌ Not enough data collected for analysis{Colors.RESET}")
    
    elif args.command == "doctor":
        if not args.namespace:
            print(f"{Colors.RED}❌ Namespace is required for doctor command{Colors.RESET}")
            print(f"Usage: {Colors.CYAN}python enhanced_argocd.py doctor --namespace <namespace>{Colors.RESET}")
            sys.exit(1)
        
        # Import doctor functionality
        from argocd_doctor import ArgoCDDoctor
        
        doctor = ArgoCDDoctor()
        
        # Authenticate the doctor
        if not doctor.authenticate():
            print(f"{Colors.RED}❌ Failed to authenticate with ArgoCD{Colors.RESET}")
            sys.exit(1)
        
        # Validate namespace first
        if not validate_namespace_parameter(args.namespace, doctor.checker):
            sys.exit(1)
        
        # Run comprehensive diagnosis
        print(f"🏥 Running comprehensive health analysis for namespace: {Colors.BOLD}{args.namespace}{Colors.RESET}")
        diagnosis = doctor.diagnose_namespace(args.namespace)
        
        if diagnosis:
            print(f"\n{Colors.GREEN}✅ Analysis completed successfully!{Colors.RESET}")
            timestamp = diagnosis.get('timestamp', 'unknown').replace(':', '')
            print(f"📄 Detailed report saved to: {Colors.CYAN}reports/doctor_diagnosis_{args.namespace}_{timestamp}.json{Colors.RESET}")
        else:
            print(f"{Colors.RED}❌ Failed to complete diagnosis{Colors.RESET}")
            sys.exit(1)
    
    elif args.command == "monitor":
        print(f"{Colors.BOLD}{Colors.CYAN}📊 ARGOCD LIVE MONITORING DASHBOARD{Colors.RESET}")
        print(f"{Colors.CYAN}=" * 60 + f"{Colors.RESET}")
        print("🚀 Starting interactive real-time monitoring...")
        print("💡 Use filter shortcuts in the header, 'q' to quit, 'h' for help")
        
        # Show namespace filtering info
        if args.namespace:
            print(f"🎯 Targeting namespace: {Colors.BOLD}{Colors.YELLOW}{args.namespace}{Colors.RESET}")
        else:
            print("🌐 Monitoring all namespaces")
        print()
        
        # Import and run live monitor
        try:
            import curses
            from live_monitor import LiveMonitor
            
            # Initialize monitor with namespace filtering if specified
            if args.namespace:
                monitor = LiveMonitor(target_namespace=args.namespace)
                print(f"🎯 Live monitor configured for namespace: {Colors.BOLD}{args.namespace}{Colors.RESET}")
            else:
                monitor = LiveMonitor()
                print("🌐 Live monitor configured for all namespaces")
            
            # Authenticate with the live monitor
            if not monitor.authenticate():
                print(f"{Colors.RED}❌ Authentication failed!{Colors.RESET}")
                sys.exit(1)
            
            # Now validate namespace if specified (after successful authentication)
            if args.namespace:
                print(f"🔍 Validating namespace: {args.namespace}")
                if not validate_namespace_parameter(args.namespace, monitor.checker):
                    print(f"{Colors.RED}❌ Namespace validation failed!{Colors.RESET}")
                    sys.exit(1)
                print(f"✅ Namespace '{args.namespace}' is valid")
            
            print(f"{Colors.GREEN}✅ Authentication successful!{Colors.RESET}")
            print("🚀 Starting live monitor...")
            print("   Press 'q' to quit, 'h' for help")
            
            time.sleep(2)  # Give user time to read
            
            # Run the curses application
            curses.wrapper(monitor.run_monitor)
            print("👋 Live monitor stopped.")
            
        except ImportError as e:
            print(f"{Colors.RED}❌ Failed to import live monitor: {e}{Colors.RESET}")
            sys.exit(1)
        except Exception as e:
            print(f"{Colors.RED}❌ Monitor error: {e}{Colors.RESET}")
            sys.exit(1)

if __name__ == "__main__":
    main()
