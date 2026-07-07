# Deployment

> Guide for deploying Vectorless RAG POC. Current implementation supports local single-process execution. Future versions will target Azure Container Apps or Azure Functions.

## Target Azure Services (Future)

This POC is currently designed for local execution. The planned Azure deployment targets are:

- **Azure Container Apps** — For containerized orchestrator service
- **Azure Blob Storage** — For document storage
- **Azure Key Vault** — For secrets and configuration
- **Azure Application Insights** — For observability and monitoring
- **Azure Cognitive Services / OpenAI** — For LLM inference (not mocked in production)

See [architecture.md](architecture.md) for future deployment topology.

## Infrastructure Dependencies

### Current (Local)
- Python 3.10+
- Configuration file: `config/thresholds.yaml`
- Input PDFs in accessible filesystem paths

### Future (Azure)
- Container registry for Docker images
- Networking resources (VNet, subnet, NSG)
- Identity resources (Managed Identity for RBAC)
- Storage account with RBAC roles
- Application Insights workspace

## Deployment Sequence

### Local Single-Process (Current POC)

1. **Clone and setup** (see [local-setup.md](local-setup.md))
   ```bash
   git clone <repo-url>
   cd VectorlessRAG
   pip install -r requirements.txt
   ```

2. **Configure**
   ```bash
   # Edit config/thresholds.yaml or set environment variables
   export VECTORLESS_RAG_LM_TEMPERATURE=0.0
   ```

3. **Run evaluation** (see [evaluation.md](evaluation.md))
   ```bash
   python scripts/run_evaluation.py
   ```

4. **Validate**
   ```bash
   python -m pytest tests/ -v
   ```

### Future (Azure Container Apps)

When ready to deploy to Azure:

1. Containerize with Docker (Dockerfile in repo root, planned)
2. Push image to Azure Container Registry (ACR)
3. Deploy Container App with:
   - Environment variables for Azure services
   - Managed Identity for authentication
   - Health probes for startup and readiness
4. Wire Application Insights for observability
5. Configure Azure Cognitive Services endpoint
6. Run smoke tests against deployed endpoint

## Environment Configuration

### Local Execution

| Variable | Purpose | Default Value | Where It Lives |
| --- | --- | --- | --- |
| `VECTORLESS_RAG_LM_TEMPERATURE` | LLM sampling temperature | `0.0` | `config/thresholds.yaml` or env var |
| `VECTORLESS_RAG_LM_TIMEOUT_SECONDS` | LLM call timeout | `5.0` | `config/thresholds.yaml` or env var |
| `VECTORLESS_RAG_TREE_MAX_DEPTH` | Max tree traversal depth | `3` | `config/thresholds.yaml` or env var |
| `VECTORLESS_RAG_EVIDENCE_MAX_CHARS` | Max context chars | `2000` | `config/thresholds.yaml` or env var |

### Future (Azure)

| Variable | Purpose | Where it lives |
| --- | --- | --- |
| `AZURE_OPENAI_ENDPOINT` | Azure OpenAI service endpoint | Azure Key Vault reference (`@Microsoft.KeyVault(SecretUri=...)`) |
| `AZURE_OPENAI_API_KEY` | Azure OpenAI API key | Azure Key Vault (managed by identity, never in code) |
| `AZURE_COGNITIVE_SERVICES_ENDPOINT` | Azure AI Services | Azure Key Vault reference |
| `APPLICATIONINSIGHTS_CONNECTION_STRING` | Application Insights telemetry | Environment variable in Container App |
| `STORAGE_ACCOUNT_NAME` | Blob Storage for PDFs | Environment variable |

**Never commit secrets. Always use Azure Key Vault or Managed Identity.**

## Service Identities / Auth Model

### Current (Local POC)
- No authentication required
- Configuration via environment variables or YAML file
- Mock LLM client (no external service calls)

### Future (Azure)
- **Managed Identity** — Automatically assigned to Container App
- **RBAC Roles** — Assign least-privilege roles to the managed identity:
  - `Storage Blob Data Reader` — Read PDFs from Blob Storage
  - `Key Vault Secrets User` — Read secrets from Key Vault
  - `Cognitive Services User` — Call Azure OpenAI or other AI Services
- **OAuth 2.0** — Token exchange handled by Azure SDKs (no manual credential handling)

### Example: Assigning RBAC in Terraform (Future)
```hcl
# Assign Storage Blob Data Reader to managed identity
resource "azurerm_role_assignment" "storage_reader" {
  scope              = azurerm_storage_account.storage.id
  role_definition_name = "Storage Blob Data Reader"
  principal_id       = azurerm_container_app.app.identity[0].principal_id
}
```

## Post-Deployment Validation

### Local Execution Smoke Tests

1. **Configuration loads correctly**
   ```bash
   python -c "from src.config import Config; c = Config(); print(f'Config loaded: tree_max_depth={c.get(\"tree\", \"max_depth\")}')"
   ```
   Expected: `Config loaded: tree_max_depth=3`

2. **Modules initialize**
   ```bash
   python -c "from src.orchestrator import Orchestrator; print('✓ Orchestrator initialized')"
   ```
   Expected: `✓ Orchestrator initialized`

3. **Unit tests pass**
   ```bash
   python -m pytest tests/unit/ -v --tb=short
   ```
   Expected: **72 passed, 3 skipped**

4. **Integration tests pass**
   ```bash
   python -m pytest tests/integration/ -v
   ```
   Expected: **10 passed**

5. **Run evaluation baseline**
   ```bash
   python scripts/run_evaluation.py
   ```
   Expected: Summary with grounding score >= 0.70, coverage = 1.00

### Future (Azure) Smoke Tests

1. **Container startup health check**
   ```bash
   curl https://<container-app-url>/health
   ```
   Expected: HTTP 200 with `{"status": "healthy"}`

2. **Authentication works**
   ```bash
   # Managed Identity token exchange happens automatically
   # Verify by checking Azure Monitor logs
   ```

3. **Storage access works**
   ```bash
   # Query Application Insights for successful Blob Storage reads
   ```

4. **LLM service reachable**
   ```bash
   # Make a test API call; verify latency < 5s
   ```

## Rollback / Recovery

### Local Execution
If an issue occurs during setup:
1. Delete `config/thresholds.yaml` to reset to defaults
2. Run `pip install --upgrade -r requirements.txt` to refresh dependencies
3. Run test suite: `pytest tests/ -v`

If a code change breaks functionality:
1. Use `git log` to find the last working commit
2. Run `git checkout <commit-hash>`
3. Verify tests pass: `pytest tests/ -v`

### Future (Azure) Rollback Strategy

1. **Container App deployment rollback**
   ```bash
   az containerapp revision list --name <app> --resource-group <rg>
   az containerapp revision activate --name <app> --resource-group <rg> --revision <previous-revision>
   ```

2. **Configuration rollback**
   - Azure Key Vault maintains version history
   - Azure Container App environment variables can be reverted by re-deploying with previous config

3. **Data recovery**
   - Blob Storage has soft-delete enabled (planned)
   - Restore deleted PDFs from Blob Storage soft-delete
   - Application Insights logs are immutable and retained for troubleshooting

## Observability During Deployment

See [observability.md](observability.md) for:
- How to read deployment logs
- How to distinguish deployment failures from runtime issues
- How to query Application Insights for post-deployment validation

