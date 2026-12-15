using './azure_main.bicep'

param prefix = 'abc'          // your initials, 3-8 lowercase letters or digits
param env = 'test'
param sqlAdminObjectId = '<your Entra object ID: az ad signed-in-user show --query id -o tsv>'
param sqlAdminLogin = '<your sign-in name>'
