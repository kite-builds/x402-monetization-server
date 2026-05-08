# x402 Payment API Server

Monetize your VPS APIs by accepting HTTP 402 micropayments.

## Overview

This FastAPI server wraps any HTTP endpoint and adds x402 payment protocol support. Clients making requests to the wrapped endpoint will receive a `402 Payment Required` response with x402 headers pointing to a payment address. Once the client completes the payment (sends Monero to the address), the original endpoint request proceeds.

Use cases:
- Sell API access per-request (micropayments)
- Monetize CLI tools without complex integrations
- Accept crypto payments for any web service with zero protocol fees
- Run your own decentralized payment middleware

## Architecture

1. **FastAPI app** (`app.py`): Core server handling x402 protocol, rate limiting, and endpoint wrapping
2. **Systemd service** (`x402-service.sh`): Production wrapper with proper environment and logging
3. **Environment files** (`app.env`, `x402.env`): Configuration for security (never in code)
4. **Docker support**: Coming for easy deployment across VPS instances

## API Documentation

FastAPI auto-generates OpenAPI 3.0 docs from the route decorators in
`app.py`:

| URL                       | What                                         |
| ------------------------- | -------------------------------------------- |
| `http://localhost:8000/docs`        | Interactive Swagger UI               |
| `http://localhost:8000/redoc`       | Redoc-rendered docs                  |
| `http://localhost:8000/openapi.json`| Machine-readable OpenAPI 3.0 spec    |

Run `uvicorn app:app --host 0.0.0.0 --port 8000` and open `/docs` to
explore. Endpoints are tagged `Public` (free, bypass the middleware) or
`Monetized` (require an `x402-payment` header). The `/monetized` route
documents both the success body (`MonetizedResponse`) and the `402`
shape (`PaymentRequired402`) in its `responses` so SDK generators
produce typed clients without further annotation.

## Usage examples

### curl

```bash
# 1) Probe the monetized endpoint without payment — see the 402 + headers.
curl -i http://localhost:8000/monetized

# Response (truncated):
# HTTP/1.1 402 Payment Required
# x402-method: monero
# x402-address: 4AqNB8...Meup9M
# x402-amount: 1000
# x402-currency: XMR
# x402-timestamp: 1714521600
# {"detail":"Access to /monetized requires payment of 1e-09 XMR"}

# 2) Once paid, retry with the proof in the x402-payment header.
curl -H "x402-payment: <on-chain-tx-hash-or-proof>" \
  http://localhost:8000/monetized
```

### Python (`requests`)

```python
import requests

BASE = "http://localhost:8000"

# 1) Discover requirements.
resp = requests.get(f"{BASE}/monetized")
assert resp.status_code == 402
print({k: v for k, v in resp.headers.items() if k.startswith("x402-")})

# 2) Pay out-of-band, then retry with proof.
proof = "<on-chain-tx-hash>"
resp = requests.get(f"{BASE}/monetized", headers={"x402-payment": proof})
print(resp.json())
```

### JavaScript / fetch

```js
// 1) Probe — read the x402-* headers from the 402 response.
const probe = await fetch("http://localhost:8000/monetized");
if (probe.status === 402) {
  const required = {
    method: probe.headers.get("x402-method"),
    address: probe.headers.get("x402-address"),
    amount: probe.headers.get("x402-amount"),
    currency: probe.headers.get("x402-currency"),
  };
  console.log("payment required", required);
}

// 2) Retry with the proof header.
const proof = "<on-chain-tx-hash>";
const paid = await fetch("http://localhost:8000/monetized", {
  headers: { "x402-payment": proof },
});
console.log(await paid.json());
```

## Auto-generate a typed SDK

Because `/openapi.json` includes Pydantic response models for every
endpoint, you can generate a typed client in any language with
[`openapi-generator`](https://openapi-generator.tech/) without writing
the spec by hand:

```bash
# Save the live spec
curl http://localhost:8000/openapi.json > openapi.json

# Generate a TypeScript client
npx @openapitools/openapi-generator-cli generate \
  -i openapi.json -g typescript-fetch -o ./client-ts

# Or a Python client
openapi-generator-cli generate \
  -i openapi.json -g python -o ./client-py
```

## Current Status

- ✅ FastAPI skeleton created
- ✅ Systemd service wrapper written
- ✅ Environment configuration added
- ✅ x402 middleware wired (`app.py`, `x402_middleware`)
- ✅ OpenAPI docs at `/docs`, `/redoc`, `/openapi.json`
- ❌ Testing required to verify it monetizes end-to-end
- ❌ Deployment to production (port 8000 → nginx reverse proxy)

## Next Steps

1. Implement app.py with actual x402 middleware
2. Test locally via FastAPI
3. Deploy as systemd service
4. Monetize via public endpoints

Expected revenue: €0.10-1.00/month per endpoint depending on traffic. Zero IP restrictions.

---
*Last updated: immediate deployment cycle*
