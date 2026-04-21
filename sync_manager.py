#!/usr/bin/env python3
"""
ArgoCD Sync History and Rollback Tool
"""

import requests
import urllib3
from datetime import datetime
from tabulate import tabulate

# Disable SSL warnings
urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)

class SyncHistoryManager:
    def __init__(self, argocd_server, token, app_status_checker=None):
        self.argocd_server = argocd_server
        self.token = token
        self.headers = {"Authorization": f"Bearer {token}"}
        self.app_checker = app_status_checker
    
    def get_application_direct(self, app_name, namespace):
        """Get application using the working query parameter format"""
        if not namespace:
            print(f"❌ Namespace is required for direct API access")
            return None
            
        url = f"{self.argocd_server}/api/v1/applications/{app_name}?appNamespace={namespace}"
        print(f"📡 Direct API access: {app_name} in {namespace}")
        
        try:
            resp = requests.get(url, headers=self.headers, verify=False, timeout=30)
            resp.raise_for_status()
            print(f"✅ Successfully fetched application via direct API")
            return resp.json()
        except requests.exceptions.HTTPError as e:
            print(f"❌ Direct API failed ({resp.status_code}): {e}")
            return None
        except Exception as e:
            print(f"❌ Failed to get application directly: {e}")
            return None

    def get_sync_history_from_app(self, app_name, namespace=None):
        """Get sync operation history from application status"""
        print(f"🔍 Getting sync history for {app_name}...")
        
        # Try direct API access first if namespace provided
        app = None
        if namespace:
            app = self.get_application_direct(app_name, namespace)
        
        # Fallback to app_checker if direct access fails or no namespace
        if not app and self.app_checker:
            print(f"💡 Using application search fallback...")
            app = self.app_checker.fetch_application(app_name, namespace)
        
        if not app:
            print(f"❌ Could not fetch application {app_name}")
            return []
        
        # Extract sync history from application status
        history = []
        status = app.get("status", {})
        
        # First check for real status.history field (preferred)
        if "history" in status:
            history_entries = status["history"]
            print(f"✅ Found status.history with {len(history_entries)} entries")
            
            for entry in history_entries:
                # Extract revision
                revision = entry.get("revision", "N/A")
                if revision == "N/A" and entry.get("revisions"):
                    revision = entry["revisions"][0] if entry["revisions"] else "N/A"
                
                # Extract initiator
                initiator = "unknown"
                if entry.get("initiatedBy"):
                    initiator = entry["initiatedBy"].get("username", "unknown")
                
                history.append({
                    "id": str(entry.get("id", initiator)),
                    "revision": revision[:8] if revision != "N/A" and len(revision) > 8 else revision,
                    "deployedAt": entry.get("deployedAt", entry.get("finishedAt", "N/A")),
                    "phase": "Deployed",  # History entries are successful deployments
                    "target": "HEAD",  # From history
                    "status": "✅",
                    "message": f"Deployment {entry.get('id', 'N/A')}"
                })
        
        # Fallback to operationState if no real history
        if not history:
            print(f"💡 No status.history found, using operationState fallback...")
            operation_state = status.get("operationState", {})
            if operation_state:
                # Get the actual git revision if available
                revision = operation_state.get("operation", {}).get("sync", {}).get("revision", "N/A")
                if revision == "N/A":
                    revision = operation_state.get("syncResult", {}).get("revision", "N/A")
                
                sync_phase = operation_state.get("phase", "Unknown")
                success_status = "✅" if sync_phase == "Succeeded" else "❌" if sync_phase == "Failed" else "🟡"
                
                history.append({
                    "id": operation_state.get("operation", {}).get("initiatedBy", {}).get("username", "argocd-syncer"),
                    "revision": revision[:8] if revision != "N/A" and len(revision) > 8 else revision,
                    "deployedAt": operation_state.get("finishedAt", operation_state.get("startedAt", "N/A")),
                    "phase": sync_phase,
                    "target": app.get("spec", {}).get("source", {}).get("targetRevision", "N/A"),
                    "status": success_status,
                    "message": operation_state.get("message", "")
                })
            
            # Get current sync status info (add as additional entry if different)
            sync_status = app.get("status", {}).get("sync", {})
            if sync_status and sync_status.get("revision"):
                current_revision = sync_status.get("revision", "N/A")
                sync_state = sync_status.get("status", "Unknown")
                success_status = "✅" if sync_state == "Synced" else "❌" if sync_state == "OutOfSync" else "🟡"
                
                # Add current sync state as history entry if not already in history
                current_entry = {
                    "id": "current-state",
                    "revision": current_revision[:8] if current_revision != "N/A" and len(current_revision) > 8 else current_revision,
                    "deployedAt": app.get("metadata", {}).get("creationTimestamp", "N/A"),
                    "phase": f"Current ({sync_state})",
                    "target": app.get("spec", {}).get("source", {}).get("targetRevision", "N/A"),
                    "status": success_status,
                    "message": f"Current sync status: {sync_state}"
                }
                
                # Only add if it's different from existing history entries
                if not any(h.get("revision") == current_entry["revision"] for h in history):
                    history.insert(0, current_entry)  # Add at beginning
            
            # If no meaningful history, add a basic entry
            if not history:
                history.append({
                    "id": "created",
                    "revision": "N/A",
                    "deployedAt": app.get("metadata", {}).get("creationTimestamp", "N/A"),
                    "phase": "Application Created",
                    "target": app.get("spec", {}).get("source", {}).get("targetRevision", "N/A"),
                    "status": "ℹ️",
                    "message": "Application creation time"
                })
            
            return history
        
        return []
    
    def get_sync_history(self, app_name, namespace=None, limit=10):
        """Get sync operation history for an application using the working query parameter format"""
        print(f"🔄 Trying direct API access for sync history...")
        
        # Use the working query parameter format
        if namespace:
            url = f"{self.argocd_server}/api/v1/applications/{app_name}?appNamespace={namespace}"
            try:
                resp = requests.get(url, headers=self.headers, verify=False)
                resp.raise_for_status()
                app_data = resp.json()
                
                # Check for status.history field (real ArgoCD history)
                status = app_data.get("status", {})
                if "history" in status:
                    history = status["history"]
                    print(f"✅ Found {len(history)} history entries from status.history")
                    
                    # Convert ArgoCD history format to our format
                    formatted_history = []
                    for entry in history:
                        # Get revision from revisions array or single revision
                        revisions = entry.get("revisions", [])
                        revision = revisions[0] if revisions else entry.get("revision", "N/A")
                        
                        formatted_entry = {
                            "id": str(entry.get("initiatedBy", {}).get("username", f"deployment-{entry.get('id', 'unknown')}")),
                            "revision": revision[:8] if revision != "N/A" and len(revision) > 8 else revision,
                            "deployedAt": entry.get("deployedAt", "N/A"),
                            "deployStartedAt": entry.get("deployStartedAt", "N/A"),
                            "phase": "Succeeded",  # ArgoCD history entries are successful deployments
                            "target": "HEAD",  # Default target
                            "status": "✅",
                            "message": f"Deployment {entry.get('id', 'completed')} - {len(entry.get('sources', []))} sources"
                        }
                        formatted_history.append(formatted_entry)
                    
                    return formatted_history[-limit:]  # Return last N entries
                    
            except requests.exceptions.HTTPError as e:
                print(f"⚠️  API endpoint returned {resp.status_code}, trying alternative format...")
            except Exception as e:
                print(f"⚠️  Direct API call failed: {e}, falling back to application status...")
        
        # Fallback to RBAC-friendly method
        print(f"⚠️  Alternative format also failed, falling back to application status...")
        rbac_history = self.get_sync_history_from_app(app_name, namespace)
        if rbac_history:
            return rbac_history[-limit:]
        
        return []
    
    def get_application_revisions(self, app_name, namespace=None):
        """Get available revisions for rollback"""
        history = self.get_sync_history(app_name, namespace, limit=20)
        
        revisions = []
        for entry in history:
            if entry.get("revision"):
                revisions.append({
                    "id": entry.get("id"),
                    "revision": entry["revision"],
                    "deployedAt": entry.get("deployedAt"),
                    "author": entry.get("source", {}).get("repoURL", "Unknown"),
                    "message": entry.get("source", {}).get("targetRevision", "")
                })
        
        return revisions
    
    def trigger_sync(self, app_name, revision=None, prune=False, dry_run=False):
        """Trigger application sync"""
        url = f"{self.argocd_server}/api/v1/applications/{app_name}/sync"
        
        sync_request = {
            "prune": prune,
            "dryRun": dry_run
        }
        
        if revision:
            sync_request["revision"] = revision
        
        try:
            resp = requests.post(url, headers=self.headers, json=sync_request, verify=False)
            resp.raise_for_status()
            return resp.json()
        except Exception as e:
            print(f"❌ Failed to trigger sync: {e}")
            return None
    
    def rollback_to_revision(self, app_name, revision):
        """Rollback application to specific revision"""
        print(f"🔄 Rolling back {app_name} to revision {revision}")
        
        # First, try a dry run
        result = self.trigger_sync(app_name, revision=revision, dry_run=True)
        if result:
            print("✅ Dry run successful")
            
            # Ask for confirmation
            confirm = input("Proceed with rollback? (y/N): ")
            if confirm.lower() == 'y':
                actual_result = self.trigger_sync(app_name, revision=revision)
                if actual_result:
                    print("✅ Rollback initiated successfully")
                    return actual_result
        
        return None
    
    def print_sync_history(self, app_name, namespace=None):
        """Print formatted sync history"""
        print(f"\n📈 SYNC HISTORY: {app_name}")
        print("─" * 60)
        
        history = self.get_sync_history(app_name, namespace)
        
        if not history:
            print("📝 No sync history available")
            print("💡 This could be due to RBAC restrictions or no deployment history")
            return
        
        table_data = []
        for entry in reversed(history):  # Show newest first
            deployed_at = entry.get("deployedAt", "N/A")
            if deployed_at != "N/A":
                try:
                    dt = datetime.fromisoformat(deployed_at.replace('Z', '+00:00'))
                    deployed_at = dt.strftime("%Y-%m-%d %H:%M:%S")
                except:
                    pass
            
            table_data.append([
                str(entry.get("id", "N/A"))[:15],  # Convert to string and truncate
                entry.get("revision", "N/A"),
                deployed_at[:19] if deployed_at != "N/A" else "N/A",
                entry.get("target", "N/A"),
                entry.get("status", "❓"),
                entry.get("phase", "Unknown")
            ])
        
        headers = ["Initiated By", "Revision", "Deployed At", "Target", "Status", "Phase"]
        print(tabulate(table_data, headers=headers, tablefmt="grid"))
        
        # Show additional information
        if history:
            latest = history[-1]  # Most recent entry
            if latest.get("message"):
                print(f"\n📝 Latest Operation: {latest['message']}")
        
        # Update the note based on data source
        if len(history) > 2:
            print(f"\n💡 Showing {len(history)} deployment history entries from ArgoCD status.history")
        else:
            print(f"\n💡 Note: Limited history available due to RBAC constraints")
            print(f"   For full sync history, contact your ArgoCD administrator for additional permissions")
    
    def interactive_rollback(self, app_name, namespace=None):
        """Interactive rollback menu"""
        print(f"\n🔄 ROLLBACK MENU: {app_name}")
        print("─" * 40)
        
        revisions = self.get_application_revisions(app_name, namespace)
        
        if not revisions:
            print("No previous revisions available for rollback")
            return
        
        print("\nAvailable revisions:")
        for i, rev in enumerate(revisions[-10:]):  # Show last 10
            print(f"{i+1}. {rev['revision'][:8]} - {rev['deployedAt'][:19]}")
        
        try:
            choice = int(input(f"\nSelect revision to rollback to (1-{len(revisions)}): "))
            if 1 <= choice <= len(revisions):
                selected_revision = revisions[choice-1]["revision"]
                return self.rollback_to_revision(app_name, selected_revision)
            else:
                print("Invalid choice")
        except ValueError:
            print("Invalid input")
        
        return None
