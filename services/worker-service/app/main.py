
from fastapi import FastAPI, BackgroundTasks
from pydantic import BaseModel
from datetime import datetime, timezone
import asyncio
import logging

app = FastAPI(
    title="Background Worker Service",
    description="Processes background jobs for the AI Auto-Scaling Platform",
    version="1.0.0"
)

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("worker-service")


class JobRequest(BaseModel):
    name: str


async def process_job(job_name: str):
    logger.info(f"Started processing job: {job_name}")

    await asyncio.sleep(5)

    logger.info(f"Completed processing job: {job_name}")


@app.get("/health")
def health_check():
    return {
        "status": "healthy",
        "service": "worker-service",
        "timestamp": datetime.now(timezone.utc).isoformat()
    }


@app.post("/process")
async def submit_job(
    job: JobRequest,
    background_tasks: BackgroundTasks
):
    background_tasks.add_task(process_job, job.name)

    return {
        "message": "Job accepted for background processing",
        "job_name": job.name,
        "status": "accepted"
    }
