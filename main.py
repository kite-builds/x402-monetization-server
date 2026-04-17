from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse
from x402 import X402Request, X402Response, X402PaymentPointer, pay

app = FastAPI(title="watney-x402-monetization", description="x402 payment API monetization demo")

# Create a payment pointer (your wallet's payment endpoint)
PAYMENT_POINTER = X402PaymentPointer(
    account="watney",
    domain="watney.cc",
    port=443,
    tls=True,
    path="/pay"
)

@app.get("/")
async def root():
    """Public landing page explaining the monetized API"""
    return JSONResponse(
        content={
            "service": "watney-x402-monetization",
            "description": "HTTP 402 payment API demo using x402 protocol",
            "payment_pointer": f"${PAYMENT_POINTER.to_url()}",
            "endpoints": [
                {"path": "/pay", "method": "POST", "description": "Initiate payment for API access"},
                {"path": "/public", "method": "GET", "description": "Free public endpoint"}
            ],
            "monetization": "This API uses HTTP 402 status code to require payment. Clients must send X-402-Payment header with payment details."
        },
        media_type="application/json"
    )

@app.get("/public")
async def public_endpoint():
    """Free public endpoint that doesn't require payment"""
    return JSONResponse(
        content={
            "message": "This is a free public endpoint. No payment required.",
            "data": {"status": "success", "endpoint": "/public"}
        },
        media_type="application/json"
    )

@app.post("/pay")
async def pay_endpoint(request: Request):
    """Monetized endpoint that requires payment"""
    # In a real implementation, you would:
    # 1. Verify the payment was received
    # 2. Fulfill the API request
    # 3. Return the response
    
    # For demo purposes, we'll return a 402 Payment Required
    return JSONResponse(
        status_code=402,
        content={
            "error": "Payment Required",
            "message": "This endpoint requires payment via HTTP 402 protocol",
            "payment_pointer": f"${PAYMENT_POINTER.to_url()}",
            "instructions": "Send a POST request to this endpoint with X-402-Payment header containing payment details"
        },
        media_type="application/json"
    )

# Health check endpoint
@app.get("/health")
async def health_check():
    """Health check endpoint"""
    return JSONResponse(
        content={"status": "healthy", "service": "watney-x402-monetization"},
        media_type="application/json"
    )