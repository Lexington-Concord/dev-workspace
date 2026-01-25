# Gopass MCP Server

MCP server for secure secret management via gopass.

## Tools

| Tool | Description |
|------|-------------|
| `list_secrets` | List available secret paths |
| `get_secret` | Retrieve secret (masked by default) |
| `set_secret` | Create or update a secret |
| `generate_secret` | Generate random password and store |

## Security

### Path Allowlisting

Only paths matching the allowlist in `config/allowed_paths.json` are accessible.

Default configuration allows:
- `dev/` - Development secrets
- `staging/` - Staging secrets

All other paths (including `prod/`, `personal/`) are blocked.

### Secret Masking

Secrets are masked by default to prevent accidental exposure:
- Shows first 4 and last 4 characters
- Use `unsafe=true` to reveal full secret
- Paths ending in `/password`, `/secret`, `/key`, `/token` are fully masked

### Audit Logging

All secret access is logged to `.cache/audit.log`:
```
2026-01-25T14:32:10Z | get_secret | dev/db/password | masked=true
```

## Usage Examples

### List secrets
```json
{"name": "list_secrets", "arguments": {"prefix": "dev/"}}
```

### Get secret (masked)
```json
{"name": "get_secret", "arguments": {"path": "dev/db/password"}}
```

### Get secret (unmasked)
```json
{"name": "get_secret", "arguments": {"path": "dev/db/password", "unsafe": true}}
```

### Set secret
```json
{"name": "set_secret", "arguments": {"path": "dev/api/token", "value": "ghp_xxxx"}}
```

### Generate password
```json
{"name": "generate_secret", "arguments": {"path": "dev/jwt/secret", "length": 64}}
```

## Configuration

Edit `config/allowed_paths.json` to customize path access:

```json
{
  "rules": [
    {"prefix": "dev/", "allowed": true},
    {"prefix": "staging/", "allowed": true},
    {"prefix": "prod/", "allowed": false, "reason": "Production secrets blocked"}
  ],
  "default_policy": "deny"
}
```

## Testing

Test protocol handshake:
```bash
echo '{"jsonrpc":"2.0","id":1,"method":"initialize"}' | bash server.sh
```

Test tools list:
```bash
echo '{"jsonrpc":"2.0","id":2,"method":"tools/list"}' | bash server.sh
```
