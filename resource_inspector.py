#!/usr/bin/env python3
"""
ArgoCD Resource Inspector - Deep dive into individual Kubernetes resources
"""

import requests
import json
import yaml
from datetime import datetime
from tabulate import tabulate

class ResourceInspector:
    def __init__(self, argocd_server, token):
        self.argocd_server = argocd_server
        self.token = token
        self.headers = {"Authorization": f"Bearer {token}"}
    
    def get_resource_version_and_group(self, resource):
        """Get the version and group from the resource itself"""
        # Use the actual version and group from the resource data
        version = resource.get('version', 'v1')
        group = resource.get('group', '')
        
        return version, group
    
    def get_resource_manifest(self, app_name, resource_kind, resource_name, namespace, app_namespace, resource_version, resource_group=""):
        """Get the actual Kubernetes manifest for a resource"""
        url = f"{self.argocd_server}/api/v1/applications/{app_name}/resource"
        params = {
            "appNamespace": app_namespace,
            "resourceName": resource_name,
            "namespace": namespace,
            "kind": resource_kind,
            "version": resource_version
        }
        # Add group if provided (for custom resources)
        if resource_group:
            params["group"] = resource_group
        
        try:
            resp = requests.get(url, headers=self.headers, params=params, verify=False)
            resp.raise_for_status()
            return resp.json()
        except Exception as e:
            print(f"❌ Failed to get resource manifest: {e}")
            return None
    
    def get_resource_tree(self, app_name, app_namespace):
        """Get the complete resource tree for an application"""
        url = f"{self.argocd_server}/api/v1/applications/{app_name}/resource-tree"
        params = {
            "appNamespace": app_namespace
        }
        
        try:
            resp = requests.get(url, headers=self.headers, params=params, verify=False)
            resp.raise_for_status()
            return resp.json()
        except Exception as e:
            print(f"❌ Failed to get resource tree: {e}")
            return None

    def get_resource_events(self, app_name, resource_name, namespace, app_namespace, resource_uid):
        """Get Kubernetes events for a specific resource"""
        url = f"{self.argocd_server}/api/v1/applications/{app_name}/events"
        params = {
            "appNamespace": app_namespace,
            "resourceUID": resource_uid,
            "resourceNamespace": namespace,
            "resourceName": resource_name
        }
        
        try:
            resp = requests.get(url, headers=self.headers, params=params, verify=False)
            resp.raise_for_status()
            return resp.json().get("items", [])
        except Exception as e:
            print(f"❌ Failed to get resource events: {e}")
            return []
    
    def analyze_pod_issues(self, pod_manifest):
        """Analyze common pod issues"""
        issues = []
        
        if not pod_manifest:
            return issues
        
        status = pod_manifest.get("status", {})
        spec = pod_manifest.get("spec", {})
        
        # Check container statuses
        container_statuses = status.get("containerStatuses", [])
        for container in container_statuses:
            if not container.get("ready", False):
                state = container.get("state", {})
                if "waiting" in state:
                    reason = state["waiting"].get("reason", "Unknown")
                    message = state["waiting"].get("message", "")
                    issues.append(f"Container {container['name']}: {reason} - {message}")
                elif "terminated" in state:
                    reason = state["terminated"].get("reason", "Unknown")
                    message = state["terminated"].get("message", "")
                    issues.append(f"Container {container['name']} terminated: {reason} - {message}")
        
        # Check resource requests/limits
        for container in spec.get("containers", []):
            resources = container.get("resources", {})
            if not resources.get("requests") and not resources.get("limits"):
                issues.append(f"Container {container['name']}: No resource requests/limits defined")
        
        return issues

# Integration example
def inspect_failing_resources(app_status_checker, app_name, namespace):
    """Inspect resources that are not healthy"""
    print("\n🔍 DETAILED RESOURCE INSPECTION")
    print("─" * 50)
    
    # Get the application
    app = app_status_checker.fetch_application(app_name, namespace)
    if not app:
        return
    
    resources = app.get("status", {}).get("resources", [])
    # Import the ARGOCD_SERVER constant from the module
    from app_status_checker import ARGOCD_SERVER
    inspector = ResourceInspector(ARGOCD_SERVER, app_status_checker.token)
    
    # Try to get resource tree for enhanced resource metadata (UIDs, creation dates, etc.)
    print("🔍 Gathering enhanced resource metadata...")
    resource_tree = inspector.get_resource_tree(app_name, namespace)
    if resource_tree:
        print("✅ Enhanced metadata retrieved successfully!")
        # Extract nodes from resource tree for enhanced analysis
        tree_nodes = resource_tree.get('nodes', [])
        print(f"   📊 Found {len(tree_nodes)} total resources in application")
        
        # Create a lookup for tree nodes by kind/name for enhanced resource info
        tree_lookup = {}
        for node in tree_nodes:
            key = f"{node.get('kind', '')}/{node.get('name', '')}"
            tree_lookup[key] = node
    else:
        print("⚠️  Enhanced metadata not accessible (RBAC limitations)")
        tree_lookup = {}
    
    # Separate resources by priority - focus on ones that actually need attention
    critical_resources = [r for r in resources if r.get("health", {}).get("status") in ["Degraded", "Failed"]]
    progressing_resources = [r for r in resources if r.get("health", {}).get("status") == "Progressing"]
    # Handle both "Unknown" and "No Health Status" (resources without health field)
    unknown_resources = [r for r in resources if r.get("health", {}).get("status") in ["Unknown", None] or "health" not in r]
    
    # Combine in priority order: Critical -> Progressing -> Unknown (limited to 3)
    resources_to_analyze = critical_resources + progressing_resources + unknown_resources
    
    print(f"🔍 Resource Analysis Priority:")
    print(f"   🚨 Critical (Degraded/Failed): {len(critical_resources)}")
    print(f"   🔄 Progressing: {len(progressing_resources)}")
    print(f"   ❓ Unknown/No Health : {len(unknown_resources) if unknown_resources else 0}")
    
    if not resources_to_analyze:
        print("✅ No resources need detailed analysis - all are healthy or already covered in overview!")
        return
    
    for resource in resources_to_analyze:  # Analyze all selected resources
        print(f"\n📋 Analyzing {resource['kind']}/{resource['name']}")
        
        # Show basic resource information from ArgoCD
        health = resource.get('health', {})
        status = resource.get('status', 'Unknown')
        
        print(f"   🏥 Health: {health.get('status', 'Unknown')}")
        if health.get('message'):
            print(f"   💬 Message: {health.get('message')}")
        print(f"   📊 Sync Status: {status}")
        
        # Show additional info from resource tree if available
        tree_key = f"{resource['kind']}/{resource['name']}"
        if tree_key in tree_lookup:
            tree_node = tree_lookup[tree_key]
            if 'uid' in tree_node:
                resource['uid'] = tree_node['uid']  # Get UID from tree for events
                print(f"   🆔 Resource UID: {tree_node['uid'][:8]}...")
            if 'createdAt' in tree_node:
                print(f"   📅 Created: {tree_node['createdAt']}")
            if 'images' in tree_node and tree_node['images']:
                print(f"   🐳 Images: {', '.join(tree_node['images'])}")
            if 'networkingInfo' in tree_node:
                net_info = tree_node['networkingInfo']
                if 'targetLabels' in net_info:
                    print(f"   🏷️  Labels: {net_info['targetLabels']}")
                if 'targetRefs' in net_info and net_info['targetRefs']:
                    targets = [f"{ref.get('kind', '')}/{ref.get('name', '')}" for ref in net_info['targetRefs']]
                    print(f"   🎯 Targets: {', '.join(targets)}")
        
        # Try to get detailed manifest (with graceful fallback)
        try:
            version, group = inspector.get_resource_version_and_group(resource)
            manifest = inspector.get_resource_manifest(
                app_name, 
                resource['kind'], 
                resource['name'], 
                resource.get('namespace', namespace),
                namespace,  # app_namespace
                version,    # resource_version
                group       # resource_group
            )
            if manifest:
                print("   ✅ Resource manifest retrieved successfully")
                
                # Try to get UID from manifest for events API
                manifest_uid = manifest.get('metadata', {}).get('uid', '')
                if manifest_uid:
                    resource['uid'] = manifest_uid  # Add UID to resource for events call
                
                # Specific analysis for different resource types
                if resource['kind'] == 'Pod':
                    issues = inspector.analyze_pod_issues(manifest)
                    if issues:
                        print("   🚨 Detected Issues:")
                        for issue in issues:
                            print(f"     • {issue}")
                elif resource['kind'] == 'Microservice':
                    # Show microservice-specific status
                    ms_status = manifest.get('status', {})
                    if ms_status:
                        print(f"   📊 Microservice Status: {ms_status.get('phase', 'Unknown')}")
                        if 'conditions' in ms_status:
                            print("   🔍 Conditions:")
                            for condition in ms_status['conditions'][-2:]:  # Show last 2 conditions
                                status = condition.get('status', 'Unknown')
                                reason = condition.get('reason', 'Unknown') 
                                message = condition.get('message', '')
                                print(f"     • {condition.get('type', 'Unknown')}: {status} ({reason}) - {message}")
        except Exception as e:
            print(f"   ⚠️  Limited ArgoCD API access for detailed manifest")
        
        # Try to get events (with graceful fallback)
        try:
            resource_uid = resource.get('uid', '')  # UID might be available from manifest
            if resource_uid:
                events = inspector.get_resource_events(
                    app_name,
                    resource['name'], 
                    resource.get('namespace', namespace),
                    namespace,  # app_namespace
                    resource_uid
                )
                if events:
                    print("   📝 Recent Events:")
                    for event in events[-3:]:  # Show last 3 events
                        print(f"     • {event.get('reason', 'Unknown')}: {event.get('message', '')}")
                else:
                    print("   📝 No recent events found")
            else:
                print("   ⚠️  Resource UID not available for events API")
                events = []
        except Exception as e:
            print(f"   ⚠️  Limited ArgoCD API access for events")
            
        # Show any additional resource-specific data from ArgoCD status
        if 'requiresPruning' in resource:
            print(f"   🗑️  Requires Pruning: {resource['requiresPruning']}")
        if 'hook' in resource:
            print(f"   🎣 Hook: {resource['hook']}")
            
    # Summary of findings
    print(f"\n📊 INSPECTION SUMMARY")
    print("─" * 30)
    total_resources = len(resources)
    healthy_count = len([r for r in resources if r.get("health", {}).get("status") == "Healthy"])
    progressing_count = len([r for r in resources if r.get("health", {}).get("status") == "Progressing"])
    degraded_count = len([r for r in resources if r.get("health", {}).get("status") == "Degraded"])
    unknown_count = len([r for r in resources if r.get("health", {}).get("status") == "Unknown"])
    
    print(f"Total Resources: {total_resources}")
    print(f"✅ Healthy: {healthy_count}")
    print(f"🔄 Progressing: {progressing_count}")
    print(f"❌ Degraded: {degraded_count}")
    print(f"❓ Unknown: {unknown_count}")
    
    if progressing_count > 0:
        print(f"\n💡 TIP: {progressing_count} resource(s) are progressing - they may resolve automatically")
    if degraded_count > 0:
        print(f"\n🚨 ACTION NEEDED: {degraded_count} resource(s) require immediate attention")
