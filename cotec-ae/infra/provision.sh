#!/usr/bin/env bash
# Provision the static website for cotec.ae in Azure.
# Creates (if missing): resource group, StorageV2 account with static website enabled.
# Run once, signed in with `az login`, as a user with Owner or Contributor on the subscription.
set -euo pipefail

SUBSCRIPTION="${SUBSCRIPTION:-SUB_Training}"
RG="${RG:-RG_Cotec_Website}"
LOCATION="${LOCATION:-uaenorth}"
# Storage account names are globally unique, 3-24 lowercase letters and digits.
SA_NAME="${SA_NAME:-stcotecae$(echo -n "$SUBSCRIPTION" | md5sum | cut -c1-6)}"
# Optional: object ID of the Azure DevOps service principal that uploads the build.
SP_OBJECT_ID="${SP_OBJECT_ID:-}"

az account set --subscription "$SUBSCRIPTION"

az group create --name "$RG" --location "$LOCATION" --output none

if ! az storage account show --name "$SA_NAME" --resource-group "$RG" >/dev/null 2>&1; then
  az storage account create \
    --name "$SA_NAME" \
    --resource-group "$RG" \
    --location "$LOCATION" \
    --sku Standard_LRS \
    --kind StorageV2 \
    --min-tls-version TLS1_2 \
    --allow-blob-public-access false \
    --output none
fi

az storage blob service-properties update \
  --account-name "$SA_NAME" \
  --auth-mode login \
  --static-website \
  --index-document index.html \
  --404-document index.html \
  --output none

if [[ -n "$SP_OBJECT_ID" ]]; then
  SA_ID=$(az storage account show --name "$SA_NAME" --resource-group "$RG" --query id -o tsv)
  az role assignment create \
    --assignee-object-id "$SP_OBJECT_ID" \
    --assignee-principal-type ServicePrincipal \
    --role "Storage Blob Data Contributor" \
    --scope "$SA_ID" \
    --output none
fi

WEB_URL=$(az storage account show --name "$SA_NAME" --resource-group "$RG" --query "primaryEndpoints.web" -o tsv)
echo "Storage account: $SA_NAME"
echo "Static website URL: $WEB_URL"
echo "Set the Azure DevOps variable STORAGE_ACCOUNT to: $SA_NAME"
