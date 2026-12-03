# cotec.ae hosting

Target: resource group `RG_Cotec_Website` in subscription `SUB_Training`, storage account static website.

## 1. Provision (once)
```bash
az login
./infra/provision.sh
```
Note the storage account name printed by the script.

## 2. Azure DevOps
1. Create an Azure Resource Manager service connection named `sc-cotec-training` for `SUB_Training` (Project settings → Service connections).
2. Create the pipeline from the GitHub repo `drdanoliver1975/drdanoliver1975`, using the existing file `cotec-ae/azure-pipelines.yml`.
3. Set the pipeline variable `STORAGE_ACCOUNT` to the name from step 1.
4. Grant the service connection's service principal `Storage Blob Data Contributor` on the storage account (or rerun `provision.sh` with `SP_OBJECT_ID` set).
5. Create an environment named `cotec-ae-production`.

Pushes to `main` that touch `cotec-ae/**` build and deploy.
