---
description: Check API contract compatibility between services
---

# API Contract Check

Verify that a consumer service uses only endpoints that exist in the provider's OpenAPI spec.

## Usage

```bash
/api-contract-check fastapi-template react-template   # Check frontend against backend API
```

## What It Does

1. Loads the OpenAPI spec from `specs/openapi.json`
2. Reads the consumer's fetch call patterns from analysis cache
3. Compares consumed endpoints against available endpoints
4. Reports compatibility status and any issues

## Example Output

```
=== API Contract Check ===

Provider: fastapi-template
Consumer: react-template

Available endpoints in fastapi-template:
  /documents
  /users
  /organizations
  ...

Consumed endpoints by react-template:
  /users
  /documents

✅ Contract compatible - all consumed endpoints are available
```

## CLI Tool

```bash
./mcp-servers/dependency-graph-mcp/dependency-graph.sh check_api_contract fastapi-template react-template
```

## Prerequisites

1. Run `/dependency-graph` to analyze services
2. OpenAPI spec must exist at `specs/openapi.json`
