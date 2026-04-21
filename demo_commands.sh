#!/bin/bash
# ArgoCD Enhanced Management Suite - Demo Commands Script
# Run this script to demonstrate the key features during video recording

echo "🎬 ArgoCD Enhanced Management Suite - Demo Commands"
echo "=================================================="

# Set some demo variables
DEMO_APP="sample-microservice"
DEMO_NAMESPACE="production"

echo ""
echo "🔧 1. Setup Check"
echo "-------------------"
echo "Checking environment setup..."
if [ -f ".env" ]; then
    echo "✅ Environment file found"
else
    echo "📝 Creating .env from example..."
    cp .env.example .env
    echo "⚠️  Please configure your ArgoCD credentials in .env file"
fi

echo ""
echo "📦 2. Dependencies Check"
echo "-------------------------"
echo "Installing/checking Python dependencies..."
pip3 install -r requirements.txt > /dev/null 2>&1 && echo "✅ Dependencies ready" || echo "❌ Please install dependencies manually"

echo ""
echo "🎯 3. Demo Commands Ready"
echo "============================"
echo ""

echo "📊 Dashboard Summary (Quick Overview):"
echo "python3 enhanced_argocd.py dashboard --summary-only"
echo ""

echo "🔍 Interactive Dashboard (Full Features):"
echo "python3 enhanced_argocd.py dashboard --interactive"
echo ""

echo "🚨 Health-based Filtering (Find Problems):"
echo "python3 enhanced_argocd.py dashboard --health \"Degraded,Unknown\" --save-health-reports"
echo ""

echo "📋 Individual App Status (Deep Dive):"
echo "python3 enhanced_argocd.py status $DEMO_APP --namespace $DEMO_NAMESPACE"
echo ""

echo "⏱️ Real-time Monitoring (Watch Mode):"
echo "python3 enhanced_argocd.py dashboard --watch-dashboard 30 --summary-only"
echo ""

echo "🎯 Namespace Filtering:"
echo "python3 enhanced_argocd.py dashboard --namespaces \"production,staging\" --limit 20"
echo ""

echo "📈 Sync History:"
echo "python3 sync_manager.py $DEMO_APP --namespace $DEMO_NAMESPACE --history"
echo ""

echo "🔧 Resource Inspection (Troubleshooting):"
echo "python3 resource_inspector.py # (programmatic usage in demo)"
echo ""

echo "📋 Watchlist Management:"
echo "python3 watchlist_manager.py --show-critical"
echo ""

echo "📊 Performance Testing:"
echo "python3 test_performance_benchmark.py"
echo ""

echo ""
echo "🎬 Demo Tips:"
echo "=============="
echo "1. Start each demo section with the summary command to show scale"
echo "2. Use interactive mode to show filtering capabilities"
echo "3. Demonstrate watch mode last to show real-time capabilities"
echo "4. Keep terminal font size large (16-18pt) for video visibility"
echo "5. Use color-enabled terminal for better visual impact"
echo ""

echo "🚀 Ready to start your demo!"
echo "Run the above commands in sequence during your video recording."