#!/usr/bin/env python3
"""
Test script to explore ArgoCD Resource Tree API
Shows hierarchical structure and parent references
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
        """Print the complete tree structure with hierarchical visualization"""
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
        
        # Create a lookup for parent-child relationships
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
        
        # Group resources by their parent count for better organization
        resources_by_parent_count = {}
        for node in nodes:
            parent_count = len(node.get('parentRefs', []))
            if parent_count not in resources_by_parent_count:
                resources_by_parent_count[parent_count] = []
            resources_by_parent_count[parent_count].append(node)
        
        # Show root resources first (no parents)
        if 0 in resources_by_parent_count:
            print(f"\n� ROOT RESOURCES ({len(resources_by_parent_count[0])} resources):")
            print("   " + "─" * 50)
            for root in resources_by_parent_count[0]:
                kind = root.get('kind', 'Unknown')
                name = root.get('name', 'Unknown')
                health = root.get('health', {}).get('status', 'Unknown')
                health_emoji = self._get_health_emoji(health)
                
                # Count children
                root_key = f"{kind}/{name}"
                child_count = len(children_lookup.get(root_key, []))
                
                print(f"   {health_emoji} {kind}/{name} (Health: {health})")
                if child_count > 0:
                    print(f"     👥 Has {child_count} children")
        
        # Show resources with parents
        for parent_count in sorted(resources_by_parent_count.keys()):
            if parent_count == 0:
                continue  # Already showed root resources
                
            resources = resources_by_parent_count[parent_count]
            print(f"\n📋 RESOURCES WITH {parent_count} PARENT(S) ({len(resources)} resources):")
            print("   " + "─" * 50)
            
            for resource in resources[:10]:  # Show first 10 to avoid clutter
                self._print_parent_child_relation(resource, children_lookup)
            
            if len(resources) > 10:
                print(f"   ... and {len(resources) - 10} more resources with {parent_count} parent(s)")
        
        # Show detailed parent-child mappings for key resources
        print(f"\n🎯 DETAILED PARENT-CHILD MAPPINGS:")
        print("-" * 60)
        
        # Focus on important resource types
        important_types = ['Microservice', 'Deployment', 'Service', 'ConfigBinding', 'CBKafkaConnector']
        for resource_type in important_types:
            type_resources = [n for n in nodes if n.get('kind') == resource_type]
            if type_resources:
                print(f"\n📊 {resource_type} Resources:")
                for resource in type_resources:
                    self._print_detailed_relations(resource, children_lookup)
        

    

    
    def _get_health_emoji(self, health):
        """Get emoji for health status"""
        return {
            'Healthy': '✅',
            'Progressing': '🔄', 
            'Degraded': '❌',
            'Missing': '❓',
            'Unknown': '❔'
        }.get(health, '❔')
    
    def _print_parent_child_relation(self, resource, children_lookup):
        """Print parent-child relationship for a resource"""
        kind = resource.get('kind', 'Unknown')
        name = resource.get('name', 'Unknown')
        health = resource.get('health', {}).get('status', 'Unknown')
        health_emoji = self._get_health_emoji(health)
        
        # Get parents
        parent_refs = resource.get('parentRefs', [])
        
        # Get children
        resource_key = f"{kind}/{name}"
        children = children_lookup.get(resource_key, [])
        
        print(f"   {health_emoji} {kind}/{name}")
        
        # Show parents
        if parent_refs:
            parent_kinds = [p.get('kind', 'Unknown') for p in parent_refs]
            print(f"     ⬆️  Parents: {', '.join(parent_kinds)}")
        
        # Show children count
        if children:
            child_kinds = {}
            for child in children:
                child_kind = child.get('kind', 'Unknown')
                child_kinds[child_kind] = child_kinds.get(child_kind, 0) + 1
            
            child_summary = [f"{count} {kind}" for kind, count in child_kinds.items()]
            print(f"     ⬇️  Children: {', '.join(child_summary)}")
    
    def _print_detailed_relations(self, resource, children_lookup):
        """Print detailed parent-child relations for important resources"""
        kind = resource.get('kind', 'Unknown')
        name = resource.get('name', 'Unknown')
        health = resource.get('health', {}).get('status', 'Unknown')
        health_emoji = self._get_health_emoji(health)
        
        print(f"   {health_emoji} {kind}/{name}")
        
        # Show parent details
        parent_refs = resource.get('parentRefs', [])
        if parent_refs:
            print("     📤 PARENTS:")
            for parent in parent_refs:
                parent_kind = parent.get('kind', 'Unknown')
                parent_name = parent.get('name', 'Unknown')
                print(f"       • {parent_kind}/{parent_name}")
        
        # Show children details
        resource_key = f"{kind}/{name}"
        children = children_lookup.get(resource_key, [])
        if children:
            print("     📥 CHILDREN:")
            # Group children by kind
            children_by_kind = {}
            for child in children:
                child_kind = child.get('kind', 'Unknown')
                if child_kind not in children_by_kind:
                    children_by_kind[child_kind] = []
                children_by_kind[child_kind].append(child)
            
            for child_kind, child_list in children_by_kind.items():
                print(f"       • {child_kind}: {len(child_list)} resources")
                # Show first few names for important types
                if child_kind in ['Pod', 'Service', 'Deployment', 'ReplicaSet'] and len(child_list) <= 3:
                    for child in child_list:
                        child_name = child.get('name', 'Unknown')
                        child_health = child.get('health', {}).get('status', 'Unknown')
                        child_emoji = self._get_health_emoji(child_health)
                        print(f"         {child_emoji} {child_name}")
        
        print()  # Empty line for readability
    
    def print_detailed_analysis(self, tree_data):
        """Print detailed analysis of the resource tree"""
        if not tree_data:
            return
        
        nodes = tree_data.get('nodes', [])
        
        print(f"\n📊 DETAILED TREE ANALYSIS")
        print("=" * 60)
        
        # Group by resource kind
        by_kind = {}
        for node in nodes:
            kind = node.get('kind', 'Unknown')
            if kind not in by_kind:
                by_kind[kind] = []
            by_kind[kind].append(node)
        
        print(f"📈 Resource Types Distribution:")
        for kind, nodes_of_kind in sorted(by_kind.items()):
            print(f"   {kind}: {len(nodes_of_kind)} resources")
        
        # Health status distribution
        health_stats = {}
        for node in nodes:
            health = node.get('health', {}).get('status', 'No Health Info')
            health_stats[health] = health_stats.get(health, 0) + 1
        
        print(f"\n🏥 Health Status Distribution:")
        for health, count in sorted(health_stats.items()):
            emoji = {
                'Healthy': '✅',
                'Progressing': '🔄',
                'Degraded': '❌',
                'Missing': '❓',
                'Unknown': '❔',
                'No Health Info': '⚪'
            }.get(health, '❔')
            print(f"   {emoji} {health}: {count} resources")
        
        # Nodes with special properties
        nodes_with_images = [n for n in nodes if n.get('images')]
        nodes_with_networking = [n for n in nodes if n.get('networkingInfo')]
        nodes_with_parents = [n for n in nodes if n.get('parentRefs')]
        
        print(f"\n🔍 Special Properties:")
        print(f"   🐳 Nodes with images: {len(nodes_with_images)}")
        print(f"   🌐 Nodes with networking info: {len(nodes_with_networking)}")
        print(f"   🔗 Nodes with parent references: {len(nodes_with_parents)}")

def main():
    if len(sys.argv) < 2:
        print("Usage: python3 dev_resource_tree_explorer.py <app_name> [namespace]")
        print("Example: python3 dev_resource_tree_explorer.py bill rt-ns")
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
    
    # Save raw data to file for further analysis
    # Create reports directory if it doesn't exist
    reports_dir = "reports"
    os.makedirs(reports_dir, exist_ok=True)
    
    timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
    filename = os.path.join(reports_dir, f"resource_tree_{app_name}_{timestamp}.json")
    
    try:
        with open(filename, 'w') as f:
            json.dump(tree_data, f, indent=2)
        print(f"\n💾 Raw tree data saved to: {filename}")
    except Exception as e:
        print(f"⚠️  Could not save raw data: {e}")

if __name__ == "__main__":
    main()
