#!/usr/bin/env python3
"""
ArgoCD Application Resource Status Checker
Get detailed status of a specific ArgoCD application and its resources
"""

import requests
import json
import os
import argparse
import sys
from datetime import datetime
import urllib3
from dotenv import load_dotenv
from tabulate import tabulate

# Color codes for terminal output
class Colors:
    RED = '\033[91m'
    GREEN = '\033[92m'
    YELLOW = '\033[93m'
    BLUE = '\033[94m'
    MAGENTA = '\033[95m'
    CYAN = '\033[96m'
    WHITE = '\033[97m'
    BOLD = '\033[1m'
    UNDERLINE = '\033[4m'
    RESET = '\033[0m'

# Disable SSL warnings for demo purposes
urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)

load_dotenv(dotenv_path="/Users/pratijai/Desktop/kachra/GENAI/ArgoCD/.env", override=True)

# Configuration
ARGOCD_SERVER = os.getenv("ARGOCD_SERVER", "https://argocd-server.argocd.svc.cluster.local")
ARGOCD_USERNAME = os.getenv("ARGOCD_USERNAME", "admin")
ARGOCD_PASSWORD = os.getenv("ARGOCD_PASSWORD", "admin")
ARGOCD_TOKEN = os.getenv("ARGOCD_TOKEN", None)
ARGOCD_API_KEY = os.getenv("ARGOCD_API_KEY", None)

class ApplicationStatusChecker:
    def __init__(self):
        self.token = None
        self.cached_applications = None
        
    def get_auth_method(self):
        """Determine which authentication method will be used"""
        if ARGOCD_TOKEN:
            return "JWT_TOKEN"
        elif ARGOCD_API_KEY:
            return "API_KEY"
        elif ARGOCD_USERNAME and ARGOCD_PASSWORD:
            return "USERNAME_PASSWORD"
        else:
            return "NONE"
    
    def get_token(self):
        """Get JWT token from ArgoCD API - supports JWT token, API key, or username/password"""
        # Priority: 1. JWT Token, 2. API Key, 3. Username/Password
        
        if ARGOCD_TOKEN:
            print(f"{Colors.GREEN}🔐 Using provided JWT token{Colors.RESET}")
            return ARGOCD_TOKEN
        
        if ARGOCD_API_KEY:
            print(f"{Colors.GREEN}🔐 Using provided API key for authentication{Colors.RESET}")
            # API key needs to be exchanged for session token via API
            return self.get_token_from_api_key(ARGOCD_API_KEY)
        
        # Fallback to username/password authentication
        url = f"{ARGOCD_SERVER}/api/v1/session"
        print(f"{Colors.YELLOW}🔐 Authenticating with username/password at: {url}{Colors.RESET}")
        
        try:
            resp = requests.post(
                url, 
                json={"username": ARGOCD_USERNAME, "password": ARGOCD_PASSWORD}, 
                verify=False,
                timeout=30
            )
            resp.raise_for_status()
            token = resp.json()["token"]
            print(f"{Colors.GREEN}✅ Successfully obtained JWT token via username/password{Colors.RESET}")
            return token
        except requests.exceptions.HTTPError as e:
            print(f"{Colors.RED}❌ Authentication failed - HTTP {resp.status_code}: {e}{Colors.RESET}")
            if resp.status_code == 401:
                print(f"{Colors.RED}   Invalid username or password{Colors.RESET}")
            elif resp.status_code == 403:
                print(f"{Colors.RED}   Access forbidden - check user permissions{Colors.RESET}")
            return None
        except Exception as e:
            print(f"{Colors.RED}❌ Failed to get token: {e}{Colors.RESET}")
            return None
    
    def get_token_from_api_key(self, api_key):
        """Exchange API key for session token"""
        url = f"{ARGOCD_SERVER}/api/v1/session"
        print(f"{Colors.YELLOW}🔐 Exchanging API key for session token at: {url}{Colors.RESET}")
        
        try:
            # Method 1: Try using API key as Authorization header
            headers = {"Authorization": f"Bearer {api_key}"}
            resp = requests.post(url, headers=headers, verify=False, timeout=30)
            
            if resp.status_code == 200:
                token = resp.json().get("token", api_key)
                print(f"{Colors.GREEN}✅ Successfully obtained session token via API key{Colors.RESET}")
                return token
            
            # Method 2: Try API key in request body (some ArgoCD setups)
            resp = requests.post(
                url, 
                json={"token": api_key}, 
                verify=False,
                timeout=30
            )
            
            if resp.status_code == 200:
                token = resp.json().get("token", api_key)
                print(f"{Colors.GREEN}✅ Successfully obtained session token via API key{Colors.RESET}")
                return token
            
            # Method 3: Use API key directly as bearer token (fallback)
            print(f"{Colors.YELLOW}⚠️  Session exchange failed, trying API key as direct bearer token{Colors.RESET}")
            return api_key
            
        except requests.exceptions.HTTPError as e:
            print(f"{Colors.YELLOW}⚠️  API key session exchange failed - HTTP {resp.status_code}: {e}{Colors.RESET}")
            print(f"{Colors.YELLOW}   Trying API key as direct bearer token{Colors.RESET}")
            return api_key
        except Exception as e:
            print(f"{Colors.YELLOW}⚠️  API key exchange error: {e}, using API key as bearer token{Colors.RESET}")
            return api_key
    
    def test_permissions(self):
        """Test basic ArgoCD permissions"""
        print(f"{Colors.CYAN}🔍 Testing ArgoCD permissions...{Colors.RESET}")
        
        # Test basic applications list access
        url = f"{ARGOCD_SERVER}/api/v1/applications"
        headers = {"Authorization": f"Bearer {self.token}"}
        
        try:
            resp = requests.get(url, headers=headers, verify=False, timeout=30)
            resp.raise_for_status()
            apps = resp.json()["items"]
            
            # Cache the applications for later use
            self.cached_applications = apps
            
            print(f"{Colors.GREEN}✅ Can access applications list ({len(apps)} applications found){Colors.RESET}")
            
            return True
            
        except requests.exceptions.HTTPError as e:
            print(f"{Colors.RED}❌ Permission test failed - HTTP {resp.status_code}: {e}{Colors.RESET}")
            if resp.status_code == 403:
                print(f"{Colors.RED}   Your user doesn't have permission to list applications{Colors.RESET}")
                print(f"{Colors.YELLOW}   Contact your ArgoCD administrator to grant proper permissions{Colors.RESET}")
            return False
        except Exception as e:
            print(f"{Colors.RED}❌ Permission test error: {e}{Colors.RESET}")
            return False
    
    def fetch_application_direct(self, app_name, namespace):
        """Fetch application using direct API call with query parameter (live data)"""
        url = f"{ARGOCD_SERVER}/api/v1/applications/{app_name}?appNamespace={namespace}"
        headers = {"Authorization": f"Bearer {self.token}"}
        
        print(f"{Colors.CYAN}📡 Direct API call (live data): {url}{Colors.RESET}")
        
        try:
            resp = requests.get(url, headers=headers, verify=False, timeout=30)
            resp.raise_for_status()
            print(f"{Colors.GREEN}✅ Successfully fetched application via direct API (real-time data){Colors.RESET}")
            return resp.json()
        except requests.exceptions.HTTPError as e:
            print(f"{Colors.YELLOW}⚠️  Direct API failed ({resp.status_code}): {e}{Colors.RESET}")
            if resp.status_code == 403:
                print(f"{Colors.YELLOW}   🔐 RBAC restriction: Application may exist in a different namespace{Colors.RESET}")
                print(f"{Colors.YELLOW}   Falling back to cached search due to RBAC restrictions{Colors.RESET}")
            elif resp.status_code == 404:
                print(f"{Colors.YELLOW}   📭 Application not found in this namespace, trying cached search{Colors.RESET}")
            return None
        except Exception as e:
            print(f"{Colors.YELLOW}⚠️  Direct API error: {e}, falling back to cached search{Colors.RESET}")
            return None

    def fetch_application(self, app_name, namespace=None):
        """Fetch specific application - Direct API if namespace provided, cache search otherwise"""
        print(f"{Colors.CYAN}🔍 Looking for application: {app_name}" + (f" in namespace: {namespace}" if namespace else "") + f"{Colors.RESET}")
        
        # Strategy: Direct API when namespace provided, cache search otherwise
        if namespace:
            print(f"{Colors.BLUE}🎯 Namespace provided - trying direct API for real-time data{Colors.RESET}")
            app = self.fetch_application_direct(app_name, namespace)
            if app:
                return app
            # If direct API fails, fallback to cache search
            print(f"{Colors.YELLOW}💡 Direct API failed, falling back to cached search...{Colors.RESET}")
        else:
            print(f"{Colors.YELLOW}💡 No namespace provided - using cached applications list for discovery{Colors.RESET}")
        
        # Cache-based search (fallback or primary when no namespace)
        return self.find_application_by_search(app_name, namespace)
    
    def find_application_by_search(self, app_name, namespace=None):
        """Find application by searching through all applications"""
        print(f"{Colors.CYAN}🔍 Searching for application in cached applications list...{Colors.RESET}")
        
        try:
            # Use cached applications if available, otherwise fetch
            if self.cached_applications is not None:
                all_apps = self.cached_applications
                print(f"{Colors.GREEN}📋 Using cached applications list ({len(all_apps)} applications){Colors.RESET}")
            else:
                print(f"{Colors.YELLOW}📡 Fetching applications list...{Colors.RESET}")
                url = f"{ARGOCD_SERVER}/api/v1/applications"
                headers = {"Authorization": f"Bearer {self.token}"}
                resp = requests.get(url, headers=headers, verify=False, timeout=30)
                resp.raise_for_status()
                all_apps = resp.json()["items"]
            
            # Look for exact match first
            for app in all_apps:
                app_metadata = app["metadata"]
                if app_metadata["name"] == app_name:
                    if namespace is None or app_metadata.get("namespace") == namespace:
                        print(f"{Colors.GREEN}✅ Found application: {app_metadata['name']} in namespace: {app_metadata.get('namespace', 'default')}{Colors.RESET}")
                        print(f"{Colors.CYAN}📊 Application found in cached list - using full details{Colors.RESET}")
                        return app
            
            # If exact match not found, suggest similar ones
            self.suggest_similar_applications(app_name, all_apps)
            return None
            
        except Exception as e:
            print(f"{Colors.RED}❌ Failed to search applications: {e}{Colors.RESET}")
            return None
    
    def suggest_similar_applications(self, app_name, all_apps=None):
        """Suggest similar application names if exact match not found"""
        try:
            if all_apps is None:
                url = f"{ARGOCD_SERVER}/api/v1/applications"
                headers = {"Authorization": f"Bearer {self.token}"}
                resp = requests.get(url, headers=headers, verify=False, timeout=30)
                resp.raise_for_status()
                all_apps = resp.json()["items"]
            
            similar_apps = []
            exact_matches = []
            
            for app in all_apps:
                app_metadata = app["metadata"]
                app_full_name = app_metadata["name"]
                app_namespace = app_metadata.get("namespace", "default")
                
                # Check for exact name match (different namespace)
                if app_full_name == app_name:
                    exact_matches.append({
                        "name": app_full_name,
                        "namespace": app_namespace
                    })
                # Check for partial match
                elif app_name.lower() in app_full_name.lower():
                    similar_apps.append({
                        "name": app_full_name,
                        "namespace": app_namespace
                    })
            
            if exact_matches:
                print(f"\n{Colors.BOLD}{Colors.GREEN}✅ Found exact name matches in different namespaces:{Colors.RESET}")
                for app in exact_matches[:5]:
                    print(f"  {Colors.CYAN}• {app['name']} (namespace: {app['namespace']}){Colors.RESET}")
                    print(f"    {Colors.BOLD}{Colors.YELLOW}Try: python3 enhanced_argocd.py status {app['name']} --namespace {app['namespace']}{Colors.RESET}")
            
            elif similar_apps:
                print(f"\n{Colors.YELLOW}💡 Did you mean one of these?{Colors.RESET}")
                for app in similar_apps[:5]:
                    print(f"  {Colors.CYAN}• {app['name']} (namespace: {app['namespace']}){Colors.RESET}")
                    print(f"    {Colors.YELLOW}Try: python app_status_checker.py {app['name']} --namespace {app['namespace']}{Colors.RESET}")
            else:
                print(f"\n{Colors.RED}❌ No similar applications found{Colors.RESET}")
            
        except Exception as e:
            print(f"{Colors.RED}❌ Failed to get application suggestions: {e}{Colors.RESET}")
    
    def get_application_details(self, app_name, namespace):
        """Get detailed application information for live monitoring"""
        try:
            # Use the existing fetch_application method
            app = self.fetch_application(app_name, namespace)
            if not app:
                return None
            
            # Extract detailed information in the format expected by live monitor
            metadata = app["metadata"]
            spec = app["spec"]
            status = app["status"]
            
            # Handle both single source and multiple sources
            if "sources" in spec:
                source = spec["sources"][0] if spec["sources"] else {}
            else:
                source = spec.get("source", {})
            
            detailed_info = {
                'name': metadata["name"],
                'namespace': metadata.get("namespace", "default"),
                'health': status["health"]["status"],
                'sync': status["sync"]["status"],
                'lastSync': status.get("operationState", {}).get("finishedAt", ''),
                'repo': source.get("repoURL", ''),
                'path': source.get("path", ''),
                'targetRevision': source.get("targetRevision", ''),
                'healthMessage': status["health"].get("message", ''),
                'syncMessage': status["sync"].get("message", ''),
                'syncRevision': status["sync"].get("revision", ''),
                'conditions': status.get("conditions", []),
                'resources': status.get("resources", []),
                'operationState': status.get("operationState", {})
            }
            
            return detailed_info
            
        except Exception as e:
            print(f"{Colors.RED}❌ Failed to get detailed application info: {e}{Colors.RESET}")
            return None
    
    def get_application_overview(self, app):
        """Get high-level application overview"""
        metadata = app["metadata"]
        spec = app["spec"]
        status = app["status"]
        
        # Handle both single source and multiple sources
        if "sources" in spec:
            source = spec["sources"][0] if spec["sources"] else {}
        else:
            source = spec.get("source", {})
        
        overview = {
            "Name": metadata["name"],
            "Namespace": metadata.get("namespace", "default"),
            "Project": spec.get("project", "default"),
            "Health Status": status["health"]["status"],
            "Sync Status": status["sync"]["status"],
            "Repository": source.get("repoURL", "N/A"),
            "Path": source.get("path", ""),
            "Target Revision": source.get("targetRevision", "N/A"),
            "Destination Cluster": spec["destination"].get("server", "N/A"),
            "Destination Namespace": spec["destination"].get("namespace", "N/A"),
            "Created": metadata.get("creationTimestamp", "N/A"),
            "Last Sync": status.get("operationState", {}).get("finishedAt", "N/A")
        }
        
        return overview
    
    def get_resources_status(self, app):
        """Get detailed resource status"""
        resources = app.get("status", {}).get("resources", [])
        
        if not resources:
            return []
        
        resource_list = []
        for resource in resources:
            health_info = resource.get("health", {})
            
            resource_info = {
                "Kind": resource.get("kind", "Unknown"),
                "Name": resource.get("name", "Unknown"),
                "Namespace": resource.get("namespace", "N/A"),
                "Health": health_info.get("status", "Unknown"),
                "Status": resource.get("status", "Unknown"),
                "Message": health_info.get("message", "")[:50] + ("..." if len(health_info.get("message", "")) > 50 else "")
            }
            resource_list.append(resource_info)
        
        return resource_list
    
    def get_sync_operation_info(self, app):
        """Get sync operation details"""
        operation_state = app.get("status", {}).get("operationState", {})
        
        if not operation_state:
            return None
        
        operation_info = {
            "Operation": operation_state.get("operation", {}).get("sync", {}).get("syncStrategy", {}).get("hook", {}).get("force", "Standard Sync"),
            "Phase": operation_state.get("phase", "N/A"),
            "Started At": operation_state.get("startedAt", "N/A"),
            "Finished At": operation_state.get("finishedAt", "N/A"),
            "Message": operation_state.get("message", "N/A")
        }
        
        return operation_info
    
    def get_sync_history(self, app):
        """Get sync history from status.history field (when available from direct API)"""
        status = app.get("status", {})
        
        if "history" in status:
            history = status["history"]
            print(f"{Colors.GREEN}✅ Found status.history with {len(history)} entries (real deployment history){Colors.RESET}")
            
            history_list = []
            for entry in history:
                # Extract revision
                revision = entry.get("revision", "N/A")
                if revision == "N/A" and entry.get("revisions"):
                    revision = entry["revisions"][0] if entry["revisions"] else "N/A"
                
                # Extract initiator
                initiator = "unknown"
                if entry.get("initiatedBy"):
                    initiator = entry["initiatedBy"].get("username", "unknown")
                
                history_info = {
                    "ID": str(entry.get("id", "N/A")),
                    "Initiated By": initiator,
                    "Revision": revision[:8] if revision != "N/A" and len(revision) > 8 else revision,
                    "Deployed At": entry.get("deployedAt", entry.get("finishedAt", "N/A")),
                    "Started At": entry.get("deployStartedAt", "N/A")
                }
                history_list.append(history_info)
            
            return history_list
        else:
            return []

    def get_conditions(self, app):
        """Get application conditions"""
        conditions = app.get("status", {}).get("conditions", [])
        
        if not conditions:
            return []
        
        condition_list = []
        for condition in conditions:
            condition_info = {
                "Type": condition.get("type", "Unknown"),
                "Status": condition.get("status", "Unknown"),
                "Message": condition.get("message", "")[:80] + ("..." if len(condition.get("message", "")) > 80 else ""),
                "Last Transition": condition.get("lastTransitionTime", "N/A")
            }
            condition_list.append(condition_info)
        
        return condition_list
    
    def print_application_status(self, app_name, namespace=None):
        """Print comprehensive application status"""
        print(f"{Colors.BOLD}{Colors.CYAN}🔍 ARGOCD APPLICATION STATUS CHECKER{Colors.RESET}")
        print(f"{Colors.CYAN}=" * 70 + f"{Colors.RESET}")
        
        # Authenticate
        auth_method = self.get_auth_method()
        print(f"{Colors.YELLOW}🔐 Authenticating with ArgoCD...{Colors.RESET}")
        print(f"{Colors.CYAN}📋 Authentication method: {auth_method}{Colors.RESET}")
        
        self.token = self.get_token()
        if not self.token:
            print(f"\n{Colors.RED}❌ Authentication failed{Colors.RESET}")
            print(f"{Colors.YELLOW}💡 Available authentication methods:{Colors.RESET}")
            print(f"   {Colors.WHITE}1. Set ARGOCD_TOKEN environment variable (JWT token){Colors.RESET}")
            print(f"   {Colors.WHITE}2. Set ARGOCD_API_KEY environment variable (API key){Colors.RESET}")
            print(f"   {Colors.WHITE}3. Set ARGOCD_USERNAME + ARGOCD_PASSWORD (username/password){Colors.RESET}")
            return False
        
        print(f"{Colors.GREEN}✅ Authentication successful via {auth_method}{Colors.RESET}")
        
        # Test permissions first
        if not self.test_permissions():
            print(f"\n{Colors.RED}❌ Permission test failed. Cannot proceed.{Colors.RESET}")
            print(f"{Colors.YELLOW}💡 Troubleshooting steps:{Colors.RESET}")
            print(f"   {Colors.WHITE}1. Check your ArgoCD username/password in .env file{Colors.RESET}")
            print(f"   {Colors.WHITE}2. Verify you have proper RBAC permissions in ArgoCD{Colors.RESET}")
            print(f"   {Colors.WHITE}3. Contact your ArgoCD administrator{Colors.RESET}")
            return False
        
        # Fetch application
        print(f"\n{Colors.YELLOW}📡 Fetching application details...{Colors.RESET}")
        app = self.fetch_application(app_name, namespace)
        if not app:
            return False
        
        # Application Overview
        print(f"\n{Colors.BOLD}{Colors.BLUE}📋 APPLICATION OVERVIEW{Colors.RESET}")
        print(f"{Colors.BLUE}─" * 40 + f"{Colors.RESET}")
        
        overview = self.get_application_overview(app)
        for key, value in overview.items():
            # Color code health and sync status
            if key == "Health Status":
                color = Colors.GREEN if value == "Healthy" else Colors.RED if value in ["Degraded", "Missing"] else Colors.YELLOW
                print(f"{Colors.WHITE}{key:20}: {color}{value}{Colors.RESET}")
            elif key == "Sync Status":
                color = Colors.GREEN if value == "Synced" else Colors.RED if value == "OutOfSync" else Colors.YELLOW
                print(f"{Colors.WHITE}{key:20}: {color}{value}{Colors.RESET}")
            else:
                print(f"{Colors.WHITE}{key:20}: {Colors.CYAN}{value}{Colors.RESET}")
        
        # Resources Status
        print(f"\n{Colors.BOLD}{Colors.MAGENTA}🔧 RESOURCES STATUS{Colors.RESET}")
        print(f"{Colors.MAGENTA}─" * 40 + f"{Colors.RESET}")
        
        resources = self.get_resources_status(app)
        if resources:
            # Prepare table data with color coding
            table_data = []
            headers = ["Kind", "Name", "Namespace", "Health", "Status", "Message"]
            
            for resource in resources:
                # Color code health status
                health = resource["Health"]
                if health == "Healthy":
                    health_colored = f"{Colors.GREEN}{health}{Colors.RESET}"
                elif health in ["Degraded", "Missing"]:
                    health_colored = f"{Colors.RED}{health}{Colors.RESET}"
                else:
                    health_colored = f"{Colors.YELLOW}{health}{Colors.RESET}"
                
                table_data.append([
                    resource["Kind"],
                    resource["Name"],
                    resource["Namespace"],
                    health_colored,
                    resource["Status"],
                    resource["Message"]
                ])
            
            print(tabulate(table_data, headers=headers, tablefmt="grid"))
        else:
            print(f"{Colors.YELLOW}📝 No resources found for this application{Colors.RESET}")
        
        # Sync Operation Info
        operation_info = self.get_sync_operation_info(app)
        if operation_info:
            print(f"\n{Colors.BOLD}{Colors.GREEN}🔄 LAST SYNC OPERATION{Colors.RESET}")
            print(f"{Colors.GREEN}─" * 40 + f"{Colors.RESET}")
            
            for key, value in operation_info.items():
                print(f"{Colors.WHITE}{key:15}: {Colors.CYAN}{value}{Colors.RESET}")
        
        # Sync History (if available from direct API)
        history = self.get_sync_history(app)
        if history:
            print(f"\n{Colors.BOLD}{Colors.CYAN}📈 SYNC HISTORY (from status.history){Colors.RESET}")
            print(f"{Colors.CYAN}─" * 50 + f"{Colors.RESET}")
            
            table_data = []
            headers = ["ID", "Initiated By", "Revision", "Deployed At", "Started At"]
            
            for entry in history:
                # Format timestamp
                deployed_at = entry["Deployed At"]
                if deployed_at != "N/A":
                    try:
                        dt = datetime.fromisoformat(deployed_at.replace('Z', '+00:00'))
                        deployed_at = dt.strftime("%Y-%m-%d %H:%M:%S")
                    except:
                        pass
                
                started_at = entry["Started At"]
                if started_at != "N/A":
                    try:
                        dt = datetime.fromisoformat(started_at.replace('Z', '+00:00'))
                        started_at = dt.strftime("%Y-%m-%d %H:%M:%S")
                    except:
                        pass
                
                table_data.append([
                    entry["ID"],
                    entry["Initiated By"][:15],  # Truncate long usernames
                    entry["Revision"],
                    deployed_at[:19] if deployed_at != "N/A" else "N/A",
                    started_at[:19] if started_at != "N/A" else "N/A"
                ])
            
            print(tabulate(table_data, headers=headers, tablefmt="grid"))
        
        # Conditions
        conditions = self.get_conditions(app)
        if conditions:
            print(f"\n{Colors.BOLD}{Colors.YELLOW}⚠️  APPLICATION CONDITIONS{Colors.RESET}")
            print(f"{Colors.YELLOW}─" * 40 + f"{Colors.RESET}")
            
            table_data = []
            headers = ["Type", "Status", "Message", "Last Transition"]
            
            for condition in conditions:
                table_data.append([
                    condition["Type"],
                    condition["Status"],
                    condition["Message"],
                    condition["Last Transition"]
                ])
            
            print(tabulate(table_data, headers=headers, tablefmt="grid"))
        
        # Summary
        health_status = overview["Health Status"]
        sync_status = overview["Sync Status"]
        
        print(f"\n{Colors.BOLD}{Colors.WHITE}📊 SUMMARY{Colors.RESET}")
        print(f"{Colors.WHITE}─" * 20 + f"{Colors.RESET}")
        
        if health_status == "Healthy" and sync_status == "Synced":
            print(f"{Colors.GREEN}{Colors.BOLD}✅ Application is healthy and in sync!{Colors.RESET}")
        else:
            print(f"{Colors.RED}{Colors.BOLD}⚠️  Application requires attention:{Colors.RESET}")
            if health_status != "Healthy":
                print(f"   {Colors.RED}• Health issue: {health_status}{Colors.RESET}")
            if sync_status != "Synced":
                print(f"   {Colors.RED}• Sync issue: {sync_status}{Colors.RESET}")
        
        print(f"\n{Colors.CYAN}🔗 ArgoCD UI: {ARGOCD_SERVER}/applications/{app['metadata']['name']}{Colors.RESET}")
        
        return True

def main():
    """Main function with CLI argument parsing"""
    parser = argparse.ArgumentParser(
        description="Get detailed status of a specific ArgoCD application",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog=f"""
Authentication (in order of priority):
  1. ARGOCD_TOKEN environment variable (JWT token)
  2. ARGOCD_API_KEY environment variable (API key)
  3. ARGOCD_USERNAME + ARGOCD_PASSWORD (username/password)

Examples:
  {Colors.CYAN}python app_status_checker.py my-app{Colors.RESET}
  {Colors.CYAN}python app_status_checker.py my-app --namespace argocd{Colors.RESET}
  {Colors.CYAN}python app_status_checker.py --app my-app --namespace default{Colors.RESET}
  
  {Colors.YELLOW}# Using API key:{Colors.RESET}
  {Colors.CYAN}export ARGOCD_API_KEY="your-api-key-here"{Colors.RESET}
  {Colors.CYAN}python app_status_checker.py my-app{Colors.RESET}
        """
    )
    
    parser.add_argument(
        "app_name", 
        nargs="?",
        help="Name of the ArgoCD application to check"
    )
    
    parser.add_argument(
        "--app", "-a",
        help="Name of the ArgoCD application to check (alternative to positional argument)"
    )
    
    parser.add_argument(
        "--namespace", "-n",
        help="Namespace of the ArgoCD application (optional)"
    )
    
    args = parser.parse_args()
    
    # Determine app name from arguments
    app_name = args.app_name or args.app
    
    if not app_name:
        print(f"{Colors.RED}❌ Application name is required{Colors.RESET}")
        parser.print_help()
        sys.exit(1)
    
    # Create checker and run
    checker = ApplicationStatusChecker()
    success = checker.print_application_status(app_name, args.namespace)
    
    if not success:
        sys.exit(1)

if __name__ == "__main__":
    main()
