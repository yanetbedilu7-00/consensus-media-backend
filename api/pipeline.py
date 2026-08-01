import asyncio
import uuid
from datetime import datetime
from typing import List, Dict, Any, Optional
import random
import json

from .models import Candidate, ConsensusState, JobResponse
from .storage import upload_json_metadata

class MockProvider:
    """Mock provider for hackathon demo"""
    def __init__(self, model_name: str):
        self.model_name = model_name
        self.provider_types = {
            "flux-schnell": "GMICloud",
            "flux-pro": "GMICloud", 
            "sdxl-turbo": "Replicate",
            "playground": "Replicate",
            "ideogram": "Dalle"
        }

    async def generate(self, prompt: str) -> Dict:
        """Simulate API call with random delay and occasional failure"""
        await asyncio.sleep(random.uniform(0.5, 2.0))
        
        if random.random() < 0.1:
            return {
                "success": False,
                "error": f"{self.model_name} API rate limit exceeded",
                "url": None
            }
        
        image_id = f"{self.model_name}-{uuid.uuid4().hex[:8]}"
        mock_url = f"https://picsum.photos/seed/{image_id}/512/512"
        
        return {
            "success": True,
            "url": mock_url,
            "model": self.model_name,
            "provider": self.provider_types.get(self.model_name, "Unknown")
        }

async def generate_candidates(prompt: str, models: List[str]) -> List[Candidate]:
    """Fan-out to multiple providers concurrently"""
    candidates = []
    
    tasks = []
    for model_name in models:
        provider = MockProvider(model_name)
        tasks.append(provider.generate(prompt))
    
    results = await asyncio.gather(*tasks, return_exceptions=True)
    
    for idx, result in enumerate(results):
        candidate = Candidate(model=models[idx] if idx < len(models) else f"model-{idx}")
        
        if isinstance(result, Exception):
            candidate.error = str(result)
            candidate.consensus_score = 0.0
        elif isinstance(result, dict) and result.get("success"):
            candidate.url = result.get("url")
            candidate.quality_score = random.uniform(0.5, 0.95)
            candidate.diversity_score = random.uniform(0.4, 0.9)
            candidate.adversarial_score = random.uniform(0.6, 0.95)
            candidate.consensus_score = (
                0.5 * candidate.quality_score +
                0.3 * candidate.diversity_score +
                0.2 * candidate.adversarial_score
            )
        else:
            candidate.error = result.get("error", "Unknown error") if isinstance(result, dict) else "Generation failed"
            candidate.consensus_score = 0.0
        
        candidates.append(candidate)
    
    return candidates

async def run_consensus_pipeline(prompt: str, models: List[str]) -> Dict[str, Any]:
    """Full consensus pipeline execution"""
    job_id = str(uuid.uuid4())
    state = ConsensusState.PENDING
    
    try:
        state = ConsensusState.GENERATING
        candidates = await generate_candidates(prompt, models)
        
        state = ConsensusState.VALIDATING
        
        state = ConsensusState.ADVERSARIAL_CHECK
        valid_candidates = [c for c in candidates if c.consensus_score >= 0.3]
        
        state = ConsensusState.SELECTING
        winner = max(valid_candidates, key=lambda x: x.consensus_score) if valid_candidates else None
        
        state = ConsensusState.STORING
        job_data = {
            "job_id": job_id,
            "prompt": prompt,
            "models": models,
            "candidates": [c.model_dump() for c in candidates],
            "winner": winner.model_dump() if winner else None,
            "state": ConsensusState.COMPLETED.value,
            "timestamp": datetime.now().isoformat()
        }
        metadata_url = upload_json_metadata(job_id, job_data)
        
        state = ConsensusState.COMPLETED
        
        return {
            "job_id": job_id,
            "prompt": prompt,
            "models": models,
            "candidates": candidates,
            "winner": winner,
            "state": ConsensusState.COMPLETED.value,
            "timestamp": datetime.now().isoformat(),
            "metadata_url": metadata_url
        }
        
    except Exception as e:
        return {
            "job_id": job_id,
            "prompt": prompt,
            "models": models,
            "candidates": [],
            "winner": None,
            "state": ConsensusState.FAILED.value,
            "timestamp": datetime.now().isoformat(),
            "error": str(e)
        }
