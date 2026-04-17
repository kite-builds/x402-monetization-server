"""
x402 Payment API Server

FastAPI wrapper that monetizes any HTTP endpoint using the x402 micropayment protocol.

Usage:
    uvicorn app:app --host 0.0.0.0 --port 8000
"""

from fastapi import FastAPI, Request, HTTPException, status
from fastapi.responses import JSONResponse, PlainTextResponse
import os
import logging
from typing import Callable, Any
from pydantic import BaseSettings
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


app = FastAPI(title="x402 Payment API Server")
app = x402_middleware(app)


@app.get("/health")
async def health_check():
    """Health check endpoint."""
    return {"status": "ok", "service": "x402-monetization-server"}


@app.get("/")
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


@app.get("/monetized")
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