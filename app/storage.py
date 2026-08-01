import boto3
from botocore.config import Config
import os
from typing import List, Dict, Any
from datetime import datetime
import json

# Backblaze B2 S3-compatible config
B2_ENDPOINT = os.getenv("B2_ENDPOINT", "s3.us-west-002.backblazeb2.com")
B2_BUCKET = os.getenv("B2_BUCKET", "consensus-media")

# Initialize S3 client
s3 = boto3.client(
    "s3",
    endpoint_url=f"https://{B2_ENDPOINT}",
    aws_access_key_id=os.getenv("B2_APPLICATION_KEY_ID", ""),
    aws_secret_access_key=os.getenv("B2_APPLICATION_KEY", ""),
    config=Config(signature_version="s3v4")
)

def list_jobs() -> List[Dict]:
    """List all jobs stored in B2 with hierarchical keys"""
    try:
        prefix = "jobs/"
        response = s3.list_objects_v2(
            Bucket=B2_BUCKET, 
            Prefix=prefix, 
            Delimiter="/"
        )
        jobs = []
        for prefix_obj in response.get("CommonPrefixes", []):
            job_prefix = prefix_obj["Prefix"]
            job_id = job_prefix.replace("jobs/", "").rstrip("/")
            jobs.append({"job_id": job_id, "path": job_prefix})
        return jobs
    except Exception as e:
        print(f"Error listing jobs: {e}")
        return []

def get_job_assets(job_id: str) -> Dict:
    """Get all assets for a job from B2"""
    try:
        prefix = f"jobs/{job_id}/"
        response = s3.list_objects_v2(Bucket=B2_BUCKET, Prefix=prefix)
        assets = []
        for obj in response.get("Contents", []):
            url = f"https://{B2_BUCKET}.{B2_ENDPOINT}/{obj['Key']}"
            assets.append({
                "key": obj["Key"],
                "url": url,
                "size": obj["Size"],
                "last_modified": obj["LastModified"].isoformat()
            })
        return {"job_id": job_id, "assets": assets}
    except Exception as e:
        print(f"Error getting job assets: {e}")
        return {"job_id": job_id, "assets": [], "error": str(e)}

def upload_json_metadata(job_id: str, metadata: Dict) -> str:
    """Upload job metadata as JSON to B2"""
    try:
        key = f"jobs/{job_id}/metadata.json"
        json_str = json.dumps(metadata, default=str)
        s3.put_object(
            Bucket=B2_BUCKET,
            Key=key,
            Body=json_str,
            ContentType="application/json"
        )
        return f"https://{B2_BUCKET}.{B2_ENDPOINT}/{key}"
    except Exception as e:
        print(f"Error uploading metadata: {e}")
        return ""
