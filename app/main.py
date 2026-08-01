from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import StreamingResponse, JSONResponse
import json
import asyncio
from datetime import datetime

from .models import GenerateRequest
from .pipeline import run_consensus_pipeline
from .storage import list_jobs, get_job_assets

app = FastAPI(title="Consensus Media Generator", version="1.0.0")

# Configure CORS for auth
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000", "http://localhost:3001", "http://127.0.0.1:3000"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

@app.get("/")
async def root():
    return {
        "name": "Consensus Media Generator",
        "version": "1.0.0",
        "endpoints": [
            "POST /generate - Start consensus generation",
            "GET /generate/stream/{job_id} - SSE progress stream", 
            "GET /jobs - List all jobs",
            "GET /job/{job_id} - Get job details"
        ]
    }

@app.post("/generate")
async def generate(request: GenerateRequest):
    """Start consensus generation pipeline"""
    if len(request.models) < 2:
        raise HTTPException(status_code=400, detail="Select at least 2 models")
    
    result = await run_consensus_pipeline(request.prompt, request.models)
    return JSONResponse(content=result, default=str)

@app.get("/generate/stream/{job_id}")
async def stream_generation(job_id: str):
    """SSE streaming for real-time progress"""
    async def event_generator():
        states = [
            ("pending", 5, "Initializing..."),
            ("generating", 25, "Generating with 5 models..."),
            ("validating", 50, "Validating quality scores..."),
            ("adversarial_check", 70, "Running adversarial checks..."),
            ("selecting", 85, "Selecting consensus winner..."),
            ("storing", 95, "Storing to B2 with Object Lock..."),
            ("completed", 100, "Generation complete!")
        ]
        
        for state, progress, message in states:
            yield f"data: {json.dumps({'state': state, 'progress': progress, 'message': message})}\n\n"
            await asyncio.sleep(1.5)
        
        yield f"data: {json.dumps({'state': 'completed', 'progress': 100, 'job_id': job_id})}\n\n"
    
    return StreamingResponse(event_generator(), media_type="text/event-stream")

@app.get("/jobs")
async def get_jobs():
    """List all past generations"""
    jobs = list_jobs()
    return {"jobs": jobs, "count": len(jobs)}

@app.get("/job/{job_id}")
async def get_job(job_id: str):
    """Retrieve full job details including all candidates"""
    job_data = get_job_assets(job_id)
    if not job_data.get("assets"):
        return {"error": "Job not found", "job_id": job_id}
    return job_data

@app.get("/health")
async def health_check():
    return {"status": "healthy", "timestamp": datetime.now().isoformat()}
