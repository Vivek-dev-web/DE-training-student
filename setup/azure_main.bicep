// Cartwise bootcamp: Azure resources for one learner (days 21, 26, 29).
// Deploy:  az deployment group create -g rg-cartwise-<you> -f setup/azure_main.bicep -p setup/dev.bicepparam
targetScope = 'resourceGroup'

@description('Short lowercase prefix, such as your initials. 3 to 8 letters or digits.')
@minLength(3)
@maxLength(8)
param prefix string

@description('Environment name: dev, test or prod.')
@allowed(['dev', 'test', 'prod'])
param env string = 'dev'

param location string = resourceGroup().location

@description('Object ID of the Entra user or group that administers Azure SQL.')
param sqlAdminObjectId string

@description('Display name of that Entra user or group.')
param sqlAdminLogin string

var suffix = '${prefix}${env}'
var containers = ['landing', 'bronze', 'silver', 'gold', 'vendor-drops']

// Built-in role definition IDs
var storageBlobDataContributor = 'ba92f5b4-2d11-453d-a403-e96b0029c9fe'
var keyVaultSecretsUser = '4633458b-17de-408a-b874-0445c86b69e6'

resource lake 'Microsoft.Storage/storageAccounts@2023-05-01' = {
  name: 'st${suffix}cartwise'
  location: location
  sku: { name: 'Standard_LRS' }
  kind: 'StorageV2'
  properties: {
    isHnsEnabled: true
    minimumTlsVersion: 'TLS1_2'
    allowBlobPublicAccess: false
    allowSharedKeyAccess: false
  }
}

resource blobService 'Microsoft.Storage/storageAccounts/blobServices@2023-05-01' = {
  parent: lake
  name: 'default'
}

resource lakeContainers 'Microsoft.Storage/storageAccounts/blobServices/containers@2023-05-01' = [for c in containers: {
  parent: blobService
  name: c
}]

resource queueService 'Microsoft.Storage/storageAccounts/queueServices@2023-05-01' = {
  parent: lake
  name: 'default'
}

// Snowpipe auto-ingest notifications (day 32)
resource snowpipeQueue 'Microsoft.Storage/storageAccounts/queueServices/queues@2023-05-01' = {
  parent: queueService
  name: 'snowpipe'
}

resource vault 'Microsoft.KeyVault/vaults@2023-07-01' = {
  name: 'kv-${suffix}-cartwise'
  location: location
  properties: {
    tenantId: subscription().tenantId
    sku: { family: 'A', name: 'standard' }
    enableRbacAuthorization: true
    enableSoftDelete: true
    softDeleteRetentionInDays: 7
  }
}

resource accessConnector 'Microsoft.Databricks/accessConnectors@2024-05-01' = {
  name: 'ac-${suffix}-cartwise'
  location: location
  identity: { type: 'SystemAssigned' }
  properties: {}
}

resource databricks 'Microsoft.Databricks/workspaces@2024-05-01' = {
  name: 'dbw-${suffix}-cartwise'
  location: location
  sku: { name: 'premium' }
  properties: {
    managedResourceGroupId: subscriptionResourceId('Microsoft.Resources/resourceGroups', 'rg-dbw-${suffix}-managed')
  }
}

resource factory 'Microsoft.DataFactory/factories@2018-06-01' = {
  name: 'adf-${suffix}-cartwise'
  location: location
  identity: { type: 'SystemAssigned' }
  properties: {}
}

resource sqlServer 'Microsoft.Sql/servers@2023-08-01-preview' = {
  name: 'sql-${suffix}-cartwise'
  location: location
  identity: { type: 'SystemAssigned' }  // needed for Fabric mirroring on day 48
  properties: {
    minimalTlsVersion: '1.2'
    administrators: {
      administratorType: 'ActiveDirectory'
      azureADOnlyAuthentication: true
      login: sqlAdminLogin
      sid: sqlAdminObjectId
      tenantId: subscription().tenantId
      principalType: 'User'
    }
  }
}

resource sqlDb 'Microsoft.Sql/servers/databases@2023-08-01-preview' = {
  parent: sqlServer
  name: 'cartwise'
  location: location
  sku: { name: 'Basic', tier: 'Basic' }
}

resource sqlAllowAzure 'Microsoft.Sql/servers/firewallRules@2023-08-01-preview' = {
  parent: sqlServer
  name: 'AllowAzureServices'
  properties: { startIpAddress: '0.0.0.0', endIpAddress: '0.0.0.0' }
}

resource logs 'Microsoft.OperationalInsights/workspaces@2023-09-01' = {
  name: 'log-${suffix}-cartwise'
  location: location
  properties: {
    sku: { name: 'PerGB2018' }
    retentionInDays: 30
  }
}

// Role assignments: Databricks access connector and ADF can use the lake; ADF can read secrets.
resource connectorOnLake 'Microsoft.Authorization/roleAssignments@2022-04-01' = {
  scope: lake
  name: guid(lake.id, accessConnector.id, storageBlobDataContributor)
  properties: {
    principalId: accessConnector.identity.principalId
    principalType: 'ServicePrincipal'
    roleDefinitionId: subscriptionResourceId('Microsoft.Authorization/roleDefinitions', storageBlobDataContributor)
  }
}

resource factoryOnLake 'Microsoft.Authorization/roleAssignments@2022-04-01' = {
  scope: lake
  name: guid(lake.id, factory.id, storageBlobDataContributor)
  properties: {
    principalId: factory.identity.principalId
    principalType: 'ServicePrincipal'
    roleDefinitionId: subscriptionResourceId('Microsoft.Authorization/roleDefinitions', storageBlobDataContributor)
  }
}

resource factoryOnVault 'Microsoft.Authorization/roleAssignments@2022-04-01' = {
  scope: vault
  name: guid(vault.id, factory.id, keyVaultSecretsUser)
  properties: {
    principalId: factory.identity.principalId
    principalType: 'ServicePrincipal'
    roleDefinitionId: subscriptionResourceId('Microsoft.Authorization/roleDefinitions', keyVaultSecretsUser)
  }
}

output storageAccount string = lake.name
output keyVaultUri string = vault.properties.vaultUri
output databricksUrl string = 'https://${databricks.properties.workspaceUrl}'
output accessConnectorId string = accessConnector.id
output dataFactory string = factory.name
output sqlServerFqdn string = sqlServer.properties.fullyQualifiedDomainName
output logAnalyticsId string = logs.id
