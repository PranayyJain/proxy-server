from fastapi import FastAPI, Request, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pypdf import PdfReader
import requests
from io import BytesIO
import logging

# Set up logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

app = FastAPI(title="PDF Proxy Server", version="1.0.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

@app.get("/")
async def root():
    return {"message": "PDF Proxy Server is running", "endpoints": ["/extract", "/health"]}

@app.get("/health")
async def health():
    return {"status": "healthy", "service": "PDF Proxy Server"}

@app.post("/extract")
async def extract_text(request: Request):
    try:
        data = await request.json()
        url = data.get("url")
        
        if not url:
            logger.error("No URL provided")
            raise HTTPException(status_code=400, detail="No URL provided")

        logger.info(f"Fetching PDF from: {url}")
        
        # Fetch PDF with proper headers
        headers = {
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36',
            'Accept': 'application/pdf,*/*'
        }
        
        response = requests.get(url, headers=headers, timeout=30)
        
        if response.status_code != 200:
            logger.error(f"Failed to fetch PDF: {response.status_code}")
            raise HTTPException(
                status_code=400, 
                detail=f"Failed to fetch PDF: {response.status_code}"
            )

        logger.info(f"PDF fetched successfully, size: {len(response.content)} bytes")

        # Parse PDF
        try:
            pdf = PdfReader(BytesIO(response.content))
            full_text = ""
            
            for page_num, page in enumerate(pdf.pages, 1):
                page_text = page.extract_text() or ""
                if page_text:
                    full_text += f"\n[Page {page_num}]\n{page_text}"
            
            logger.info(f"PDF parsed successfully, {len(pdf.pages)} pages, {len(full_text)} characters")
            
            return {
                "success": True,
                "url": url,
                "full_text": full_text,
                "pages": len(pdf.pages),
                "text_length": len(full_text)
            }

        except Exception as e:
            logger.error(f"PDF parsing error: {str(e)}")
            raise HTTPException(
                status_code=400, 
                detail=f"Failed to parse PDF: {str(e)}"
            )

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Unexpected error: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Internal server error: {str(e)}")

@app.get("/test")
async def test():
    """Test endpoint with a sample PDF"""
    test_url = "https://www.w3.org/WAI/ER/tests/xhtml/testfiles/resources/pdf/dummy.pdf"
    
    try:
        response = requests.get(test_url, timeout=10)
        if response.status_code == 200:
            return {"message": "Test successful", "test_url": test_url}
        else:
            return {"message": "Test failed", "status_code": response.status_code}
    except Exception as e:
        return {"message": "Test failed", "error": str(e)}

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
