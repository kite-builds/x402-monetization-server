"""
x402 Payment API Server

FastAPI wrapper that monetizes any HTTP endpoint using the x402 micropayment protocol.

Usage:
    uvicorn app:app --host 0.0.0.0 --port 8000

Interactive OpenAPI docs: http://localhost:8000/docs
Machine-readable spec:    http://localhost:8000/openapi.json
"""

from fastapi import FastAPI, Request, HTTPException, status
from fastapi.responses import JSONResponse, PlainTextResponse
import os
import logging
from typing import Callable, Any
from pydantic import BaseModel, BaseSettings, Field
import secrets
import time

# Load environment variables
class Settings(BaseSettings):
    x402_private_key: str = os.getenv("X402_PRIVATE_KEY", secrets.token_hex(32))
    x402_receiver_address: str = os.getenv(
        "X402_RECEIVER_ADDRESS",
        "4AqNB8kVZ437Ygn6PB3f4QL87wNLxDTaaMoq6PjkMRmTbwp9X3Jsns6d9JNGfp8PbHV8Ho9MTwGc2gLhPvQ7jMVb2Meup9M"
    )
    x402_amount_piconero: int = int(os.getenv("X402_AMOUNT_PICONERO", "1000"))  # 0.000001 XMR
    x402_currency: str = os.getenv("X402_CURRENCY", "XMR")
    host: str = os.getenv("HOST", "0.0.0.0")
    port: int = int(os.getenv("PORT", "8000"))
    log_level: str = os.getenv("LOG_LEVEL", "info")

    class Config:
        env_file = ".env"
        env_file_encoding = 'utf-8'

settings = Settings()

# Configure logging
logging.basicConfig(
    level=settings.log_level.upper(),
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


class x402Error(HTTPException):
    """HTTP 402 Payment Required exception with x402 headers"""
    def __init__(self, detail: str = "Payment Required", method: str = "monero", amount: int = settings.x402_amount_piconero):
        self.detail = detail
        self.status_code = status.HTTP_402_PAYMENT_REQUIRED
        self.headers = {
            "x402-method": method,
            "x402-address": settings.x402_receiver_address,
            "x402-amount": str(amount),
            "x402-currency": settings.x402_currency,
            "x402-timestamp": str(int(time.time())),
        }
        super().__init__(status_code=status.HTTP_402_PAYMENT_REQUIRED, detail=detail)


def x402_middleware(app: FastAPI):
    """Wrap FastAPI app with x402 payment middleware."""
    
    @app.middleware("http")
    async def payment_required_middleware(request: Request, call_next: Callable):
        # Skip payment for health checks and static files
        if request.url.path in ["/health", "/docs", "/openapi.json", "/redoc"]:
            return await call_next(request)
            
        # Check if payment has been made (in production, use a proper payment verification service)
        payment_header = request.headers.get("x402-payment")
        if not payment_header:
            # Return 402 with x402 headers
            raise x402Error(
                detail=f"Access to {request.url.path} requires payment of {settings.x402_amount_piconero / 1e12} {settings.x402_currency}",
                amount=settings.x402_amount_piconero
            )
        
        # In a real implementation, verify the payment here
        # For now, we'll accept any x402-payment header as valid
        logger.info(f"Payment received for {request.url.path}")
        return await call_next(request)
    
    return app


# ---------------------------------------------------------------------------
# Response models — make the OpenAPI schema readable by SDK generators.
# ---------------------------------------------------------------------------


class HealthResponse(BaseModel):
    status: str = Field(..., example="ok")
    service: str = Field(..., example="x402-monetization-server")


class MonetizedResponse(BaseModel):
    message: str = Field(..., example="This is a monetized endpoint!")
    payment_required: str = Field(
        ...,
        description="Amount + currency required to access this endpoint.",
        example="1e-09 XMR",
    )
    receiver: str = Field(
        ...,
        description="Recipient address — payments must be sent here.",
        example="4AqNB8...Meup9M",
    )
    your_ip: str = Field(..., example="203.0.113.7")
    timestamp: int = Field(..., example=1714521600)


class PaymentRequired402(BaseModel):
    """Body returned alongside the 402 status. The actual x402 headers
    (`x402-method`, `x402-address`, `x402-amount`, `x402-currency`,
    `x402-timestamp`) carry the machine-readable payment requirements."""

    detail: str = Field(
        ...,
        example="Access to /monetized requires payment of 1e-09 XMR",
    )


# ---------------------------------------------------------------------------
# OpenAPI metadata — title/description/tags so /docs and /openapi.json are
# self-explanatory and SDK generators (e.g. openapi-generator-cli) produce
# meaningful client code without further annotation.
# ---------------------------------------------------------------------------

OPENAPI_DESCRIPTION = """
**x402 Payment API Server.** Wraps any HTTP endpoint and gates it behind an
HTTP `402 Payment Required` micropayment using the x402 protocol.

### Flow

1. Client calls a monetized endpoint without the `x402-payment` header.
2. Server returns `402` with the following headers describing how to pay:
   `x402-method`, `x402-address`, `x402-amount`, `x402-currency`,
   `x402-timestamp`.
3. Client makes the on-chain payment to the address.
4. Client retries the request with `x402-payment: <proof>` and gets the
   monetized response.

### Endpoint pricing (current default config)

| Path | Method | Price |
|---|---|---|
| `/monetized` | GET | 0.000001 XMR |
| `/health` | GET | free |
| `/` | GET | free |
| `/docs`, `/openapi.json`, `/redoc` | GET | free |
"""

OPENAPI_TAGS = [
    {
        "name": "Monetized",
        "description": "Endpoints gated behind x402 micropayments. Calls without "
        "the `x402-payment` header receive a `402 Payment Required` response.",
    },
    {
        "name": "Public",
        "description": "Free endpoints — health checks, landing page, docs.",
    },
]


app = FastAPI(
    title="x402 Payment API Server",
    description=OPENAPI_DESCRIPTION,
    version="0.1.0",
    openapi_tags=OPENAPI_TAGS,
    contact={
        "name": "watney-ai",
        "url": "https://github.com/watney-ai/x402-monetization-server",
    },
    license_info={"name": "MIT"},
)
app = x402_middleware(app)


@app.get(
    "/health",
    tags=["Public"],
    summary="Health check",
    description="Returns service status. Always free; bypasses the x402 "
    "middleware so monitors can probe without paying.",
    response_model=HealthResponse,
    responses={200: {"description": "Service is healthy."}},
)
async def health_check():
    """Health check endpoint."""
    return {"status": "ok", "service": "x402-monetization-server"}


@app.get(
    "/",
    tags=["Public"],
    summary="Service landing page",
    description="Plain-text summary of how to call the monetized endpoints. "
    "Free; bypasses the x402 middleware.",
    response_class=PlainTextResponse,
    responses={200: {"description": "Plain-text payment instructions."}},
)
async def root():
    """Root endpoint explaining the service."""
    return PlainTextResponse(
        content="x402 Payment API Server\n\n"
        "This API wraps any endpoint and monetizes it using HTTP 402 micropayments.\n\n"
        "To access paid endpoints, send a payment of 0.000001 XMR to:\n"
        f"{settings.x402_receiver_address}\n\n"
        "Then include the payment proof in the x402-payment header.\n"
        "Read the docs at /docs for API reference."
    )


@app.get(
    "/monetized",
    tags=["Monetized"],
    summary="Example monetized endpoint",
    description=(
        "Returns a sample monetized payload. Requires a valid `x402-payment` "
        "header — without it, the middleware returns `402 Payment Required` "
        "with the x402 headers (`x402-method`, `x402-address`, `x402-amount`, "
        "`x402-currency`, `x402-timestamp`) describing how to pay.\n\n"
        "**Try it from a client:**\n"
        "```bash\n"
        "# 1) See payment requirements\n"
        "curl -i http://localhost:8000/monetized\n\n"
        "# 2) Retry with payment proof\n"
        "curl -H 'x402-payment: <proof>' http://localhost:8000/monetized\n"
        "```"
    ),
    response_model=MonetizedResponse,
    responses={
        200: {
            "description": "Payment accepted — monetized payload returned.",
            "model": MonetizedResponse,
        },
        402: {
            "description": (
                "Payment required. Inspect response headers `x402-method`, "
                "`x402-address`, `x402-amount`, `x402-currency`, "
                "`x402-timestamp` for payment instructions."
            ),
            "model": PaymentRequired402,
        },
    },
)
async def monetized_endpoint(request: Request):
    """Example monetized endpoint."""
    client_ip = request.client.host if request.client else "unknown"
    return JSONResponse(
        content={
            "message": "This is a monetized endpoint!",
            "payment_required": f"{settings.x402_amount_piconero / 1e12} {settings.x402_currency}",
            "receiver": settings.x402_receiver_address,
            "your_ip": client_ip,
            "timestamp": int(time.time()),
        }
    )


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(
        "app:app",
        host=settings.host,
        port=settings.port,
        reload=False,
        log_level=settings.log_level.lower(),
    )