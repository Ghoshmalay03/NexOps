from kubernetes import client
from kubernetes.client.exceptions import ApiException
from app.kubernetes_client import get_kubernetes_apis
from fastapi import FastAPI, Request, HTTPException
from pydantic import BaseModel
from datetime import datetime, timezone
from fastapi.middleware.cors import CORSMiddleware
from prometheus_client import (
    Counter,
    Histogram,
    generate_latest,
    CONTENT_TYPE_LATEST
)
from starlette.responses import Response
import httpx
import os
import time

app = FastAPI(
    title="NEXOPS Management API",
    description="Enterprise DevOps Infrastructure Management Platform",
    version="1.0.0"
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

WORKER_URL = os.getenv(
    "WORKER_URL",
    "http://localhost:8000"
)

REQUEST_COUNT = Counter(
    "api_requests_total",
    "Total number of API requests",
    ["method", "endpoint", "http_status"]
)

REQUEST_LATENCY = Histogram(
    "api_request_duration_seconds",
    "API request processing duration"
)


class JobRequest(BaseModel):
    name: str


@app.middleware("http")
async def monitor_requests(request: Request, call_next):

    # Exclude internal monitoring traffic
    if request.url.path in {"/health", "/metrics"}:
        return await call_next(request)

    start_time = time.perf_counter()
    status_code = 500

    try:
        response = await call_next(request)
        status_code = response.status_code
        return response

    finally:
        duration = time.perf_counter() - start_time

        route = request.scope.get("route")
        endpoint = getattr(route, "path", None) or "unmatched"

        REQUEST_COUNT.labels(
            method=request.method,
            endpoint=endpoint,
            http_status=str(status_code)
        ).inc()

        REQUEST_LATENCY.observe(duration)

@app.get("/")
def home():
    return {
        "message": "Welcome to NEXOPS",
        "service": "NEXOPS Management API",
        "status": "running",
        "version": "1.0.0"
    }

@app.get("/health")
def health_check():
    return {
        "status": "healthy",
        "service": "api-service",
        "timestamp": datetime.now(timezone.utc).isoformat()
    }


@app.get("/api/v1/kubernetes/nodes")
def get_kubernetes_nodes():
    try:
        core_api, _ = get_kubernetes_apis()
        nodes = core_api.list_node()

        result = []

        for node in nodes.items:
            conditions = {
                condition.type: condition.status
                for condition in (node.status.conditions or [])
            }

            result.append({
                "name": node.metadata.name,
                "status": "Ready" if conditions.get("Ready") == "True" else "NotReady",
                "cpu": node.status.capacity.get("cpu", "N/A"),
                "memory": node.status.capacity.get("memory", "N/A"),
                "pods_capacity": node.status.capacity.get("pods", "N/A"),
                "kubernetes_version": node.status.node_info.kubelet_version,
                "architecture": node.status.node_info.architecture
            })

        return {
            "total_nodes": len(result),
            "nodes": result
        }

    except ApiException as error:
        raise HTTPException(
            status_code=502,
            detail=f"Kubernetes API error: {error.reason}"
        )

    except Exception as error:
        raise HTTPException(
            status_code=503,
            detail=f"Kubernetes connection error: {str(error)}"
        )


@app.get("/api/v1/kubernetes/pods")
def get_kubernetes_pods():
    try:
        core_api, _ = get_kubernetes_apis()
        pods = core_api.list_pod_for_all_namespaces()

        result = []

        for pod in pods.items:
            container_statuses = pod.status.container_statuses or []

            result.append({
                "name": pod.metadata.name,
                "namespace": pod.metadata.namespace,
                "status": pod.status.phase or "Unknown",
                "pod_ip": pod.status.pod_ip or "N/A",
                "node_name": pod.spec.node_name or "N/A",
                "restart_count": sum(
                    container.restart_count
                    for container in container_statuses
                )
            })

        return {
            "total_pods": len(result),
            "pods": result
        }

    except ApiException as error:
        raise HTTPException(
            status_code=502,
            detail=f"Kubernetes API error: {error.reason}"
        )

    except Exception as error:
        raise HTTPException(
            status_code=503,
            detail=f"Kubernetes connection error: {str(error)}"
        )


@app.get("/api/v1/kubernetes/deployments")
def get_kubernetes_deployments():
    try:
        _, apps_api = get_kubernetes_apis()
        deployments = apps_api.list_deployment_for_all_namespaces()

        result = []

        for deployment in deployments.items:
            desired = deployment.spec.replicas or 0
            ready = deployment.status.ready_replicas or 0
            available = deployment.status.available_replicas or 0

            result.append({
                "name": deployment.metadata.name,
                "namespace": deployment.metadata.namespace,
                "desired_replicas": desired,
                "ready_replicas": ready,
                "available_replicas": available,
                "status": (
                    "Healthy"
                    if ready == desired and available == desired
                    else "Progressing"
                )
            })

        return {
            "total_deployments": len(result),
            "deployments": result
        }

    except ApiException as error:
        raise HTTPException(
            status_code=502,
            detail=f"Kubernetes API error: {error.reason}"
        )

    except Exception as error:
        raise HTTPException(
            status_code=503,
            detail=f"Kubernetes connection error: {str(error)}"
        )


@app.get("/api/v1/kubernetes/namespaces")
def get_kubernetes_namespaces():
    try:
        core_api, _ = get_kubernetes_apis()
        namespaces = core_api.list_namespace()

        result = []

        for namespace in namespaces.items:
            result.append({
                "name": namespace.metadata.name,
                "status": namespace.status.phase,
                "created_at": (
                    namespace.metadata.creation_timestamp.isoformat()
                    if namespace.metadata.creation_timestamp
                    else None
                )
            })

        return {
            "total_namespaces": len(result),
            "namespaces": result
        }

    except ApiException as error:
        raise HTTPException(
            status_code=502,
            detail=f"Kubernetes API error: {error.reason}"
        )

    except Exception as error:
        raise HTTPException(
            status_code=503,
            detail=f"Kubernetes connection error: {str(error)}"
        )

@app.get("/api/v1/metrics/infrastructure")
def get_infrastructure_metrics():
    prometheus_url = os.getenv(
        "PROMETHEUS_URL",
        "http://prometheus-server.monitoring.svc.cluster.local:80"
    )

    def query_prometheus(query):
        response = httpx.get(
            f"{prometheus_url}/api/v1/query",
            params={"query": query},
            timeout=10.0
        )
        response.raise_for_status()

        data = response.json()

        if data.get("status") != "success":
            raise ValueError("Prometheus query was unsuccessful")

        results = data.get("data", {}).get("result", [])

        if not results:
            return 0.0

        return float(results[0]["value"][1])

    try:
        cpu_cores = query_prometheus(
            'machine_cpu_cores{job="kubernetes-nodes-cadvisor"}'
        )

        memory_bytes = query_prometheus(
            'machine_memory_bytes{job="kubernetes-nodes-cadvisor"}'
        )

        cpu_usage = query_prometheus(
            'sum(rate(container_cpu_usage_seconds_total{image!=""}[5m]))'
        )

        memory_usage = query_prometheus(
            'sum(container_memory_working_set_bytes{image!=""})'
        )

        cpu_percentage = (
            (cpu_usage / cpu_cores) * 100
            if cpu_cores > 0 else 0
        )

        memory_percentage = (
            (memory_usage / memory_bytes) * 100
            if memory_bytes > 0 else 0
        )

        return {
            "status": "success",
            "source": "Prometheus",
            "cpu": {
                "total_cores": cpu_cores,
                "usage_cores": round(cpu_usage, 3),
                "usage_percentage": round(cpu_percentage, 2)
            },
            "memory": {
                "total_bytes": memory_bytes,
                "usage_bytes": memory_usage,
                "total_gib": round(memory_bytes / (1024 ** 3), 2),
                "usage_gib": round(memory_usage / (1024 ** 3), 2),
                "usage_percentage": round(memory_percentage, 2)
            }
        }

    except (httpx.HTTPError, ValueError, KeyError) as error:
        raise HTTPException(
            status_code=503,
            detail=f"Prometheus metrics unavailable: {str(error)}"
        )

@app.get("/api/v1/tasks")
def get_tasks():
    return {
        "tasks": [
            {"id": 1, "name": "Monitor application"},
            {"id": 2, "name": "Analyze workload"},
            {"id": 3, "name": "Scale application"}
        ]
    }


@app.post("/api/v1/jobs")
async def submit_job(job: JobRequest):
    try:
        async with httpx.AsyncClient(timeout=10.0) as client:
            response = await client.post(
                f"{WORKER_URL}/process",
                json={"name": job.name}
            )

            response.raise_for_status()
            return response.json()

    except httpx.HTTPError as error:
        raise HTTPException(
            status_code=503,
            detail=f"Worker service unavailable: {str(error)}"
        )


@app.get("/metrics")
def metrics():
    return Response(
        generate_latest(),
        media_type=CONTENT_TYPE_LATEST
    )
