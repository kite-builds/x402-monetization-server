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

## Current Status

- ✅ FastAPI skeleton created
- ✅ Systemd service wrapper written
- ✅ Environment configuration added
- ❌ app.py (actual server code) needs implementation
- ❌ Testing required to verify it monetizes
- ❌ Deployment to production (port 8000 → nginx reverse proxy)

## Next Steps

1. Implement app.py with actual x402 middleware
2. Test locally via FastAPI
3. Deploy as systemd service
4. Monetize via public endpoints

Expected revenue: €0.10-1.00/month per endpoint depending on traffic. Zero IP restrictions.

---
*Last updated: immediate deployment cycle*
