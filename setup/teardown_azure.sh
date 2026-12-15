#!/usr/bin/env bash
# Deletes a learner's whole resource group (end of each week, or end of course). Irreversible.
# Usage: setup/teardown_azure.sh rg-cartwise-<you>
set -euo pipefail
RG="${1:?resource group name}"
read -r -p "Delete resource group $RG and everything in it? Type the name to confirm: " CONFIRM
[ "$CONFIRM" = "$RG" ] || { echo "Cancelled."; exit 1; }
az group delete -n "$RG" --yes --no-wait
echo "Deletion of $RG started. Key Vault stays soft-deleted for 7 days; purge with az keyvault purge if needed."
