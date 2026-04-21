#!/usr/bin/env python3
"""
Test script to explore ArgoCD Resource Tree API
Shows clean ASCII tree structure with parent-child relationships
"""

import requests
import json
import sys
import os
from datetime import datetime

# Add current directory to path to import our modules
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from app_status_checker import ApplicationStatusChecker, ARGOCD_SERVER

class ResourceTreeExplorer:
    def __init__(self, argocd_server, token):
        self.argocd_server = argocd_server
        self.token = token
        self.headers = {"Authorization": f"Bearer {token}"}
    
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
    
    def print_tree_structure(self, tree_data):
        """Print clean ASCII tree structure"""
        if not tree_data:
            print("❌ No tree data available")
            return
        
        nodes = tree_data.get('nodes', [])
        if not nodes:
            print("❌ No nodes found in tree data")
            return
        
        print(f"\n🌳 RESOURCE TREE STRUCTURE")
        print(f"=" * 60)
        print(f"📊 Total Nodes: {len(nodes)}")
        
        # Create lookups for easy access
        node_lookup = {f"{node.get('kind', 'Unknown')}/{node.get('name', 'Unknown')}": node for node in nodes}
        children_lookup = {}
        root_nodes = []
        
        # Build parent-child relationships
        for node in nodes:
            node_key = f"{node.get('kind', 'Unknown')}/{node.get('name', 'Unknown')}"
            parent_refs = node.get('parentRefs', [])
            
            if not parent_refs:
                # This is a root node
                root_nodes.append(node)
            else:
                # This node has parents
                for parent_ref in parent_refs:
                    parent_key = f"{parent_ref.get('kind', 'Unknown')}/{parent_ref.get('name', 'Unknown')}"
                    if parent_key not in children_lookup:
                        children_lookup[parent_key] = []
                    children_lookup[parent_key].append(node)
        
        print(f"\n🔍 HIERARCHY ANALYSIS:")
        print(f"   🌱 Root nodes (no parents): {len(root_nodes)}")
        print(f"   🌿 Nodes with children: {len(children_lookup)}")
        
        # Show ASCII tree view for each root resource
        print(f"\n🌳 RESOURCE TREE HIERARCHY:")
        print("-" * 60)
        
        for i, root in enumerate(root_nodes):
            self._print_ascii_tree(root, children_lookup, level=0)
            if i < len(root_nodes) - 1:  # Don't print empty line after last tree
                print()
    
    def _print_ascii_tree(self, node, children_lookup, level=0, is_last=True, prefix=""):
        """Print ASCII tree structure recursively"""
        kind = node.get('kind', 'Unknown')
        name = node.get('name', 'Unknown')
        health = node.get('health', {}).get('status', 'Unknown')
        health_emoji = self._get_health_emoji(health)
        
        # Create the tree structure
        if level == 0:
            # Root level
            connector = ""
            new_prefix = ""
        else:
            # Child levels
            connector = "└── " if is_last else "├── "
            new_prefix = prefix + ("    " if is_last else "│   ")
        
        # Print current node
        node_display = f"{kind}/{name}"
        if health != 'Unknown':
            node_display += f" {health_emoji}"
        
        print(f"{prefix}{connector}{node_display}")
        
        # Get children and sort them by importance
        node_key = f"{kind}/{name}"
        children = children_lookup.get(node_key, [])
        
        if children:
            # Sort children by importance and health status
            children_sorted = self._sort_children_by_importance(children)
            
            # Group children if there are too many
            children_to_show = self._group_children_for_display(children_sorted)
            
            # Print each child
            for i, child_info in enumerate(children_to_show):
                is_last_child = (i == len(children_to_show) - 1)
                
                if isinstance(child_info, dict):
                    # Individual child
                    self._print_ascii_tree(child_info, children_lookup, level + 1, is_last_child, new_prefix)
                else:
                    # Grouped children summary
                    summary_connector = "└── " if is_last_child else "├── "
                    print(f"{new_prefix}{summary_connector}{child_info}")
    
    def _get_health_emoji(self, health):
        """Get emoji for health status"""
        return {
            'Healthy': '✅',
            'Progressing': '🔄', 
            'Degraded': '❌',
            'Missing': '❓',
            'Unknown': '❔'
        }.get(health, '❔')
    
    def _sort_children_by_importance(self, children):
        """Sort children by importance and health status"""
        importance_order = {
            'Pod': 1, 'Service': 2, 'Deployment': 3, 'ReplicaSet': 4,
            'Microservice': 5, 'CBKafkaConnector': 6, 'ConfigMap': 7, 'ConfigBinding': 8,
            'Secret': 9, 'ServiceAccount': 10, 'HorizontalPodAutoscaler': 11,
            'Endpoints': 12, 'EndpointSlice': 13
        }
        
        health_priority = {
            'Degraded': 1, 'Missing': 2, 'Progressing': 3, 'Healthy': 4, 'Unknown': 5
        }
        
        def sort_key(child):
            kind = child.get('kind', 'Unknown')
            health = child.get('health', {}).get('status', 'Unknown')
            return (
                health_priority.get(health, 10),
                importance_order.get(kind, 100),
                kind,
                child.get('name', '')
            )
        
        return sorted(children, key=sort_key)
    
    def _group_children_for_display(self, children):
        """Group children for clean display - show important ones individually, group others"""
        if len(children) <= 5:
            return children
        
        # Always show these individually
        always_show = {'Pod', 'Service', 'Deployment', 'ReplicaSet', 'Microservice', 'CBKafkaConnector'}
        
        individual = []
        grouped = {}
        
        for child in children:
            kind = child.get('kind', 'Unknown')
            health = child.get('health', {}).get('status', 'Unknown')
            
            # Show individually if important or has health issues
            if kind in always_show or health in ['Degraded', 'Missing', 'Progressing']:
                individual.append(child)
            else:
                # Group by kind
                if kind not in grouped:
                    grouped[kind] = []
                grouped[kind].append(child)
        
        # Convert grouped items to summary strings
        result = individual.copy()
        for kind, items in grouped.items():
            if len(items) == 1:
                # If only one item, show it individually
                result.append(items[0])
            else:
                # Create summary
                summary = f"{len(items)} {kind} objects"
                # Add health info if any are unhealthy
                unhealthy = [i for i in items if i.get('health', {}).get('status') not in ['Healthy', 'Unknown']]
                if unhealthy:
                    summary += f" ({len(unhealthy)} with issues)"
                result.append(summary)
        
        return result
    
    def print_detailed_analysis(self, tree_data):
        """Print summary analysis of the resource tree"""
        if not tree_data:
            return
        
        nodes = tree_data.get('nodes', [])
        
        print(f"\n📊 TREE ANALYSIS SUMMARY")
        print("=" * 60)
        
        # Group by resource kind
        by_kind = {}
        for node in nodes:
            kind = node.get('kind', 'Unknown')
            if kind not in by_kind:
                by_kind[kind] = []
            by_kind[kind].append(node)
        
        print(f"📈 Resource Types ({len(by_kind)} types):")
        for kind, nodes_of_kind in sorted(by_kind.items()):
            print(f"   {kind}: {len(nodes_of_kind)} resources")
        
        # Health status distribution
        health_stats = {}
        for node in nodes:
            health = node.get('health', {}).get('status', 'No Health Info')
            health_stats[health] = health_stats.get(health, 0) + 1
        
        print(f"\n🏥 Health Status Distribution:")
        for health, count in sorted(health_stats.items()):
            emoji = self._get_health_emoji(health) if health != 'No Health Info' else '⚪'
            print(f"   {emoji} {health}: {count} resources")

def main():
    if len(sys.argv) < 2:
        print("Usage: python3 resource_tree_visualizer.py <app_name> [namespace]")
        print("Example: python3 resource_tree_visualizer.py customerbill rt")
        sys.exit(1)
    
    app_name = sys.argv[1]
    namespace = sys.argv[2] if len(sys.argv) > 2 else None
    
    print(f"🔍 ARGOCD RESOURCE TREE EXPLORER")
    print("=" * 50)
    print(f"📱 Application: {app_name}")
    if namespace:
        print(f"📍 Namespace: {namespace}")
    print(f"🕐 Timestamp: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    
    # Initialize checker and get token
    checker = ApplicationStatusChecker()
    token = checker.get_token()
    if not token:
        print("❌ Failed to authenticate")
        sys.exit(1)
    
    print("✅ Authentication successful")
    
    # Create tree explorer
    explorer = ResourceTreeExplorer(ARGOCD_SERVER, token)
    
    # Get resource tree
    print(f"\n🌳 Fetching resource tree...")
    tree_data = explorer.get_resource_tree(app_name, namespace)
    
    if not tree_data:
        print("❌ Failed to get resource tree data")
        sys.exit(1)
    
    print("✅ Resource tree retrieved successfully")
    
    # Print tree structure
    explorer.print_tree_structure(tree_data)
    
    # Print detailed analysis
    explorer.print_detailed_analysis(tree_data)

if __name__ == "__main__":
    main()
