#!/bin/bash

echo "🔧 RAG Analysis Utility - Environment Setup"
echo "=========================================="

echo "📝 Please provide your configuration:"
echo

# API Endpoint
default_endpoint="https://platform.kore.ai/api/1.1/builder/streams"
read -p "RAG API Base Endpoint [$default_endpoint]: " api_endpoint
api_endpoint=${api_endpoint:-$default_endpoint}

# Account ID
default_account="65eb1114c6a81530c0e3232c"
read -p "Kore.ai Account ID [$default_account]: " account_id
account_id=${account_id:-$default_account}

# App ID
default_app_id="st-cf495d40-5aca-5bde-9d8b-3fa910dcf9af"
read -p "Kore.ai App/Stream ID [$default_app_id]: " app_id
app_id=${app_id:-$default_app_id}

# Bearer Token
echo "🔑 Bearer Token (input will be hidden):"
read -s -p "Bearer Token: " bearer_token
echo

# Create .env file
cat > ../config/.env << ENVEOF
RAG_API_ENDPOINT=$api_endpoint
KORE_ACCOUNT_ID=$account_id
KORE_APP_ID=$app_id
KORE_BEARER_TOKEN=$bearer_token
API_TIMEOUT=30
DEFAULT_DELAY=1
MAX_RETRIES=3
EXCEL_ENGINE=openpyxl
ENVEOF

# Create symlink for compatibility
if [ -f ".env" ]; then
    rm .env
fi
ln -s ../config/.env .env

chmod 600 ../config/.env

echo "✅ Configuration saved!"
echo "🎉 Ready to run analysis!"
