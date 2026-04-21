#!/usr/bin/env python3
"""
Namespace Validation Module for ArgoCD Tools

This module provides centralized namespace validation functionality
that can be used across all ArgoCD tools and commands.
"""

import sys
from typing import List, Optional, Set, Tuple

# Import ApplicationStatusChecker
try:
    from app_status_checker import ApplicationStatusChecker
except ImportError:
    # Fallback for direct execution
    import os
    sys.path.append(os.path.dirname(os.path.abspath(__file__)))
    from app_status_checker import ApplicationStatusChecker


class NamespaceValidator:
    """Centralized namespace validation for ArgoCD operations"""
    
    def __init__(self, checker: Optional[ApplicationStatusChecker] = None):
        """
        Initialize namespace validator
        
        Args:
            checker: ApplicationStatusChecker instance, creates new one if None
        """
        self.checker = checker or ApplicationStatusChecker()
        self._cached_namespaces = None
        self._last_refresh = None
        
    def get_available_namespaces(self, force_refresh: bool = False) -> Set[str]:
        """
        Get all available namespaces from ArgoCD
        
        Args:
            force_refresh: Force refresh of namespace cache
            
        Returns:
            Set of available namespace names
        """
        import time
        
        # Use cached data if available and not too old (5 minutes)
        current_time = time.time()
        if (not force_refresh and 
            self._cached_namespaces is not None and 
            self._last_refresh is not None and 
            (current_time - self._last_refresh) < 300):
            return self._cached_namespaces
        
        try:
            # Ensure we have applications data
            if not self.checker.cached_applications:
                self.checker.test_permissions()
            
            apps = self.checker.cached_applications
            if not apps:
                return set()
            
            # Extract unique namespaces
            namespaces = set()
            for app in apps:
                if 'metadata' in app and 'namespace' in app['metadata']:
                    namespaces.add(app['metadata']['namespace'])
            
            # Cache the results
            self._cached_namespaces = namespaces
            self._last_refresh = current_time
            
            return namespaces
            
        except Exception as e:
            print(f"❌ Error fetching namespaces: {e}")
            return set()
    
    def validate_namespace(self, namespace: str, show_suggestions: bool = True) -> Tuple[bool, str]:
        """
        Validate a single namespace
        
        Args:
            namespace: Namespace to validate
            show_suggestions: Whether to show available namespaces on failure
            
        Returns:
            Tuple of (is_valid, message)
        """
        if not namespace or not namespace.strip():
            return False, "❌ Namespace cannot be empty"
        
        namespace = namespace.strip()
        available_namespaces = self.get_available_namespaces()
        
        if not available_namespaces:
            return False, "❌ Unable to fetch available namespaces from ArgoCD"
        
        if namespace not in available_namespaces:
            message = f"❌ Namespace '{namespace}' not found!"
            if show_suggestions:
                sorted_namespaces = sorted(available_namespaces)
                message += f"\n📋 Available namespaces: {', '.join(sorted_namespaces)}"
            return False, message
        
        # Check if namespace has applications
        app_count = self.get_namespace_app_count(namespace)
        if app_count == 0:
            message = f"⚠️  Namespace '{namespace}' exists but has no applications"
            return True, message  # Still valid, but with warning
        
        return True, f"✅ Namespace '{namespace}' is valid ({app_count} applications)"
    
    def validate_namespaces(self, namespaces: List[str], show_suggestions: bool = True) -> Tuple[bool, List[str]]:
        """
        Validate multiple namespaces
        
        Args:
            namespaces: List of namespaces to validate
            show_suggestions: Whether to show available namespaces on failure
            
        Returns:
            Tuple of (all_valid, list_of_messages)
        """
        if not namespaces:
            return True, ["✅ No namespaces specified, using all namespaces"]
        
        messages = []
        all_valid = True
        
        for namespace in namespaces:
            is_valid, message = self.validate_namespace(namespace, show_suggestions)
            messages.append(message)
            if not is_valid:
                all_valid = False
        
        return all_valid, messages
    
    def get_namespace_app_count(self, namespace: str) -> int:
        """
        Get the number of applications in a namespace
        
        Args:
            namespace: Namespace to count applications for
            
        Returns:
            Number of applications in the namespace
        """
        try:
            if not self.checker.cached_applications:
                self.checker.test_permissions()
            
            apps = self.checker.cached_applications
            if not apps:
                return 0
            
            count = 0
            for app in apps:
                if (app.get('metadata', {}).get('namespace') == namespace):
                    count += 1
            
            return count
            
        except Exception:
            return 0
    
    def suggest_namespace(self, partial_namespace: str, max_suggestions: int = 5) -> List[str]:
        """
        Suggest namespaces based on partial input
        
        Args:
            partial_namespace: Partial namespace string
            max_suggestions: Maximum number of suggestions to return
            
        Returns:
            List of suggested namespace names
        """
        if not partial_namespace:
            return []
        
        available_namespaces = self.get_available_namespaces()
        partial_lower = partial_namespace.lower()
        
        # Find namespaces that contain the partial string
        suggestions = []
        for namespace in available_namespaces:
            if partial_lower in namespace.lower():
                suggestions.append(namespace)
        
        # Sort suggestions by relevance (exact match first, then alphabetical)
        suggestions.sort(key=lambda x: (not x.lower().startswith(partial_lower), x))
        
        return suggestions[:max_suggestions]
    
    def get_namespace_summary(self) -> dict:
        """
        Get a summary of all namespaces and their application counts
        
        Returns:
            Dictionary with namespace summaries
        """
        namespaces = self.get_available_namespaces()
        summary = {}
        
        for namespace in sorted(namespaces):
            app_count = self.get_namespace_app_count(namespace)
            summary[namespace] = {
                'applications': app_count,
                'status': 'active' if app_count > 0 else 'empty'
            }
        
        return summary
    
    def print_namespace_summary(self):
        """Print a formatted summary of all namespaces"""
        summary = self.get_namespace_summary()
        
        if not summary:
            print("❌ No namespaces found")
            return
        
        print("📋 Available Namespaces:")
        print("=" * 50)
        
        total_apps = 0
        for namespace, info in summary.items():
            app_count = info['applications']
            status_icon = "📦" if app_count > 0 else "📭"
            print(f"  {status_icon} {namespace:<30} {app_count:>3} applications")
            total_apps += app_count
        
        print("=" * 50)
        print(f"  Total: {len(summary)} namespaces, {total_apps} applications")


def validate_namespace_parameter(namespace: str, checker: Optional[ApplicationStatusChecker] = None) -> bool:
    """
    Convenience function to validate a single namespace parameter
    
    Args:
        namespace: Namespace to validate
        checker: Optional ApplicationStatusChecker instance
        
    Returns:
        True if valid, False otherwise (prints error messages)
    """
    if not namespace:
        return True  # No namespace specified is valid (means all namespaces)
    
    validator = NamespaceValidator(checker)
    is_valid, message = validator.validate_namespace(namespace)
    
    print(message)
    
    # If namespace exists but has no applications, ask user for confirmation
    if is_valid and "has no applications" in message:
        try:
            if sys.stdin.isatty():  # Only ask if running interactively
                response = input("Continue anyway? (y/N): ").strip().lower()
                if response not in ['y', 'yes']:
                    return False
        except:
            # If we can't ask, continue anyway
            pass
    
    return is_valid


def validate_namespaces_parameter(namespaces_str: str, checker: Optional[ApplicationStatusChecker] = None) -> bool:
    """
    Convenience function to validate comma-separated namespaces parameter
    
    Args:
        namespaces_str: Comma-separated string of namespaces
        checker: Optional ApplicationStatusChecker instance
        
    Returns:
        True if all valid, False otherwise (prints error messages)
    """
    if not namespaces_str:
        return True  # No namespaces specified is valid
    
    namespaces = [ns.strip() for ns in namespaces_str.split(',') if ns.strip()]
    if not namespaces:
        return True
    
    validator = NamespaceValidator(checker)
    all_valid, messages = validator.validate_namespaces(namespaces)
    
    for message in messages:
        print(message)
    
    return all_valid


def list_available_namespaces(checker: Optional[ApplicationStatusChecker] = None):
    """
    Convenience function to list all available namespaces
    
    Args:
        checker: Optional ApplicationStatusChecker instance
    """
    validator = NamespaceValidator(checker)
    validator.print_namespace_summary()


if __name__ == "__main__":
    """CLI interface for namespace validation"""
    import argparse
    
    parser = argparse.ArgumentParser(description="ArgoCD Namespace Validation Tool")
    parser.add_argument("--list", action="store_true", help="List all available namespaces")
    parser.add_argument("--validate", help="Validate a specific namespace")
    parser.add_argument("--suggest", help="Get namespace suggestions for partial input")
    
    args = parser.parse_args()
    
    try:
        if args.list:
            list_available_namespaces()
        elif args.validate:
            success = validate_namespace_parameter(args.validate)
            sys.exit(0 if success else 1)
        elif args.suggest:
            validator = NamespaceValidator()
            suggestions = validator.suggest_namespace(args.suggest)
            if suggestions:
                print(f"💡 Suggestions for '{args.suggest}':")
                for suggestion in suggestions:
                    print(f"  • {suggestion}")
            else:
                print(f"❌ No suggestions found for '{args.suggest}'")
        else:
            parser.print_help()
    except KeyboardInterrupt:
        print("\n👋 Cancelled")
        sys.exit(1)
    except Exception as e:
        print(f"❌ Error: {e}")
        sys.exit(1)
