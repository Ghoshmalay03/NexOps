import axios from "axios";

const api = axios.create({
  baseURL: "http://localhost:8081",
  timeout: 10000,
  headers: {
    "Content-Type": "application/json",
  },
});

// Backend health
export const getDashboardHealth = async () => {
  const response = await api.get("/health");
  return response.data;
};

// Existing tasks
export const getDashboardTasks = async () => {
  const response = await api.get("/api/v1/tasks");
  return response.data;
};

// Existing Prometheus metrics
export const getDashboardMetrics = async () => {
  const response = await api.get("/metrics");
  return response.data;
};

// Kubernetes types
export interface KubernetesNode {
  name: string;
  status: string;
  cpu: string;
  memory: string;
  pods_capacity: string;
  kubernetes_version: string;
  architecture: string;
}

export interface KubernetesPod {
  name: string;
  namespace: string;
  status: string;
  pod_ip: string;
  node_name: string;
  restart_count: number;
}

export interface KubernetesDeployment {
  name: string;
  namespace: string;
  desired_replicas: number;
  ready_replicas: number;
  available_replicas: number;
  status: string;
}

export interface KubernetesNamespace {
  name: string;
  status: string;
  created_at: string | null;
}

// Fetch Kubernetes nodes
export const getKubernetesNodes = async () => {
  const response = await api.get("/api/v1/kubernetes/nodes");
  return response.data as {
    total_nodes: number;
    nodes: KubernetesNode[];
  };
};

// Fetch Kubernetes pods
export const getKubernetesPods = async () => {
  const response = await api.get("/api/v1/kubernetes/pods");
  return response.data as {
    total_pods: number;
    pods: KubernetesPod[];
  };
};

// Fetch Kubernetes deployments
export const getKubernetesDeployments = async () => {
  const response = await api.get("/api/v1/kubernetes/deployments");
  return response.data as {
    total_deployments: number;
    deployments: KubernetesDeployment[];
  };
};

// Fetch Kubernetes namespaces
export const getKubernetesNamespaces = async () => {
  const response = await api.get("/api/v1/kubernetes/namespaces");
  return response.data as {
    total_namespaces: number;
    namespaces: KubernetesNamespace[];
  };
};

// Prometheus infrastructure metrics
export interface InfrastructureMetrics {
  status: string;
  source: string;
  cpu: {
    total_cores: number;
    usage_cores: number;
    usage_percentage: number;
  };
  memory: {
    total_bytes: number;
    usage_bytes: number;
    total_gib: number;
    usage_gib: number;
    usage_percentage: number;
  };
}

export const getInfrastructureMetrics = async () => {
  const response = await api.get<InfrastructureMetrics>(
    "/api/v1/metrics/infrastructure"
  );
  return response.data;
};

export default api;

