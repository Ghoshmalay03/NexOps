# NexOps — Kubernetes Auto-Scaling & Self-Healing Platform

NexOps is a local DevOps and site reliability engineering (SRE) platform that combines containerized microservices, Kubernetes orchestration, real-time observability, automated delivery, and deployment recovery. It demonstrates how an application can scale with demand, recover from unhealthy containers, and restore a known-good release when deployment validation fails.

![Kubernetes](https://img.shields.io/badge/Kubernetes-Orchestration-326CE5?logo=kubernetes&logoColor=white)
![Docker](https://img.shields.io/badge/Docker-Containers-2496ED?logo=docker&logoColor=white)
![Jenkins](https://img.shields.io/badge/Jenkins-CI%2FCD-D24939?logo=jenkins&logoColor=white)
![Prometheus](https://img.shields.io/badge/Prometheus-Monitoring-E6522C?logo=prometheus&logoColor=white)
![Grafana](https://img.shields.io/badge/Grafana-Observability-F46800?logo=grafana&logoColor=white)
![FastAPI](https://img.shields.io/badge/FastAPI-Backend-009688?logo=fastapi&logoColor=white)
![React](https://img.shields.io/badge/React-Frontend-61DAFB?logo=react&logoColor=black)

## Highlights

| Capability | Demonstrated result |
|---|---|
| Horizontal autoscaling | API replicas scaled from **1 → 3 → 1** using CPU-based HPA |
| Load testing | **138,366 successful requests**, zero failed requests during a 240-second local experiment (~576.5 requests/s) |
| Self-healing | Kubernetes replaced a deleted worker pod and restarted an unhealthy API container |
| Automated rollback | Both microservice deployments restored in **21 seconds** after an intentional post-deployment failure |
| API validation | **6/6 HTTP 200** smoke checks before failure injection and after recovery |
| Observability | **15 Grafana panels**, **6 infrastructure alert rules**, email notifications |
| Continuous integration | GitHub SCM polling automatically triggered Jenkins Build #8 |
| Credential management | Short-lived Kubernetes tokens, with a tested systemd renewal service and an enabled six-hour timer |

> These are observations from a single-node Minikube lab, not production SLA or capacity guarantees. The rollback experiment changed versioned image references but used unchanged backend image content; it validates the recovery workflow, not recovery from every possible application defect.

## Architecture

```mermaid
flowchart LR
    Dev[Developer] --> Git[GitHub]
    Git -->|SCM polling| CI[Jenkins controller]
    CI --> Agent[Dedicated build agent]
    Agent --> Validate[Python validation and npm audit]
    Validate --> Docker[Rootless Docker]
    Docker -->|Skopeo| Registry[(Local registry with PVC)]
    Agent -->|Restricted deployer RBAC| K8sAPI[Kubernetes API]
    subgraph Cluster[Minikube cluster]
        K8sAPI --> API[FastAPI API deployment]
        K8sAPI --> Worker[FastAPI worker deployment]
        Registry --> API
        Registry --> Worker
        API -->|ClusterIP service| Worker
        HPA[CPU HPA] --> API
        API -->|Read-only RBAC| K8sAPI
        API -->|Metrics query| Prom[Prometheus]
        API -->|Application metrics| Prom
        State[kube-state-metrics] -->|Metrics| Prom
        Prom --> Graf[Grafana]
        Graf --> Storage[(Grafana PVC)]
    end
    Browser[Browser / React dashboard] -->|Vite proxy and NodePort| API
    Graf -->|SMTP notifications| Email[Alert recipient]
    Timer[Host systemd timer] --> Renewal[Trusted token renewal service]
    Renewal -->|Restricted kubeconfig| Agent
```

The Jenkins controller and dedicated build agent run on the Ubuntu WSL host. Rootless Docker is used for CI builds, while Minikube runs the application workloads. The React dashboard runs locally and accesses the Kubernetes API service through a Vite development proxy. Prometheus and Grafana run in the monitoring namespace.

## Technology stack

| Layer | Technologies |
|---|---|
| Application | Python, FastAPI, REST APIs, React, TypeScript, Vite |
| Containers and orchestration | Docker, Kubernetes, Minikube, HPA, Services, probes, PVCs |
| CI/CD | Git, GitHub, Jenkins Declarative Pipeline, rootless Docker, Skopeo, local container registry |
| Monitoring | Prometheus, Grafana, kube-state-metrics, Helm, SMTP alerts |
| Security and automation | Kubernetes RBAC, service accounts, TokenRequest, npm audit, systemd, Python automation |
| Development environment | Ubuntu on WSL, Linux shell |

## Core features

- **Microservices:** independent API and worker deployments; API forwards job requests to the worker using an internal Kubernetes service.
- **Horizontal scaling:** CPU-based HPA with a target of 50% utilization and a configured range of one to three API replicas in the tested environment.
- **Self-healing:** startup, readiness and liveness probes, replica reconciliation and container restarts.
- **Live dashboard:** displays cluster nodes, pods, deployments, namespaces and infrastructure metrics.
- **Observability:** infrastructure and application metrics, including request rate, latency, p95 latency, HTTP errors and status distribution. Internal health and metrics traffic is excluded from application request instrumentation.
- **Alerting:** infrastructure rules for container restarts, high CPU, high memory, application availability, deployment availability and HPA saturation. SMTP notifications were tested.
- **Persistent storage:** Grafana dashboard data and the local image registry use persistent volumes; registry image retention was verified across restarts.
- **CI/CD:** automatic GitHub polling, code validation, npm dependency audit, versioned images, server-side dry runs, optional rolling deployment and recovery.

## Repository structure

```text
NexOps/
├── Jenkinsfile
├── README.md
├── docker-compose.yml
├── frontend/                     # React / TypeScript dashboard
│   └── src/services/api.ts
├── services/
│   ├── api-service/              # FastAPI API, Kubernetes client, Dockerfile
│   └── worker-service/           # FastAPI worker and Dockerfile
├── kubernetes/
│   ├── deployments/              # API and worker Deployments
│   ├── services/                 # API and worker Services
│   ├── hpa/                      # API HorizontalPodAutoscaler
│   ├── rbac/                     # Application and Jenkins permissions
│   └── registry/                 # Registry PVC and persistence patch
├── monitoring/grafana/
│   ├── dashboards/               # Exported dashboard JSON
│   ├── alerting/                 # Alert rules, contact points, policies
│   ├── scripts/                  # ConfigMap generation helper
│   ├── persistence-values.yaml
│   ├── provisioning-values.yaml
│   ├── alerting-values.yaml
│   └── smtp-values.yaml
├── infrastructure/systemd/       # Host credential rotation configuration
└── scripts/ci-deploy.py           # Deployment, smoke tests and rollback
```

## CI/CD workflow

```mermaid
flowchart TD
    A[GitHub commit] --> B[Jenkins SCM polling]
    B --> C[GitHub Checkout]
    C --> D[Code Validation]
    D --> E[Docker Build]
    E --> F[Publish Images]
    F --> G{DEPLOY enabled?}
    G -->|No| H[Server-side dry run]
    H --> I[Build success]
    G -->|Yes| J[Roll out worker then API]
    J --> K[Six API smoke checks]
    K --> L{Validation successful?}
    L -->|Yes| I
    L -->|No or controlled failure| M[Restore previous images and pull policies]
    J -->|Rollout exception| M
    M --> N[Wait for recovery and report build failure]
```

The pipeline checks GitHub using `pollSCM('H/5 * * * *')`. Builds are serialized and use versioned image tags in the form `ci-<build-number>-<12-character-commit>`. Code validation compiles Python source, installs locked npm dependencies, runs `npm audit --audit-level=high`, and builds the frontend. The image build runs using rootless Docker; Skopeo publishes both backend images to the local registry.

| Jenkins parameter | Default | Behavior |
|---|---|---|
| `DEPLOY` | `false` | Server-side Kubernetes dry run. If true, perform an actual deployment and smoke tests. |
| `TEST_ROLLBACK` | `false` | With `DEPLOY=true`, deliberately raise an exception after successful smoke checks to exercise recovery. |

Automatic SCM-triggered builds use the safe default parameters. A live deployment is a separate manually initiated parameterized build. The rollback script saves the prior image reference and pull policy for each targeted deployment and attempts restoration in reverse order if a deployment or validation exception occurs.

### Build evidence

| Build | Experiment | Observed result |
|---|---|---|
| #1 | Initial CI/CD dry run | SUCCESS |
| #2 | npm remediation and audit gate | SUCCESS |
| #3 | Live deployment | SUCCESS |
| #4 | Rollback configuration dry run | SUCCESS |
| #5 | Controlled failure and automatic rollback | FAILURE (intentional); recovery verified |
| #6 | Initial SCM trigger configuration | FAILURE (Jenkinsfile syntax error, corrected in #7) |
| #7 | SCM trigger registration | SUCCESS |
| #8 | Automatic SCM-triggered build | SUCCESS |

Build #5 restored both stable `ci-3-57bd02becdb9` image references in 21 seconds. Independent post-rollback checks confirmed two ready deployments and all six API endpoints returning HTTP 200. Build #8 was initiated by an SCM change and completed a dry run without requesting a live deployment.

## Getting started

### Prerequisites

- Linux or Ubuntu WSL with systemd for the host services.
- Docker, Minikube, kubectl, Helm, Git, Python 3, Node.js/npm and Skopeo.
- Jenkins with Pipeline and Git support, a dedicated build agent, and private repository credentials if needed.
- A configured Prometheus/Grafana monitoring stack and optional SMTP credentials for email alerts.

Clone the repository (GitHub access is required if private):

```bash
git clone https://github.com/Ghoshmalay03/NexOps.git
cd NexOps
```

For the original lab checkout, use `cd ~/ai-autoscaling-platform` instead.

### New cluster bootstrap (reference sequence)

The repository contains application and infrastructure configuration, but the exact Jenkins, monitoring and local registry host setup is environment-specific. The following sequence is a reference for a fresh lab, not a fully tested one-command installer. Review the manifests and image tags before applying them. Do not reapply bootstrap deployment manifests over an existing CI-managed release without reconciling its live image references.

```bash
minikube start -p minikube --driver=docker
kubectl get nodes
minikube addons enable metrics-server
minikube addons enable registry
kubectl -n kube-system get deployments,svc | grep registry
```

Configure persistence on the registry after verifying the addon deployment name (`registry` in the tested environment):

```bash
kubectl apply -f kubernetes/registry/registry-pvc.yaml
kubectl -n kube-system patch deployment registry \
  --type=strategic \
  --patch-file kubernetes/registry/registry-persistence-patch.yaml
kubectl -n kube-system rollout status deployment/registry
```

Inspect the application image references before bootstrap:

```bash
grep -nE 'image:|imagePullPolicy:' kubernetes/deployments/*.yaml
```

Build and load images matching those manifest references into Minikube, or publish matching images to the configured registry and set the appropriate pull policy. The original lab used `autoscaling-api:v3` and `autoscaling-worker:v1` as local bootstrap images; verify these match your files before using this example:

```bash
docker build -t autoscaling-api:v3 services/api-service/
docker build -t autoscaling-worker:v1 services/worker-service/
minikube image load autoscaling-api:v3
minikube image load autoscaling-worker:v1
```

Apply the application resources to the intended namespace (the lab uses `default`):

```bash
kubectl apply -n default -f kubernetes/rbac/nexops-rbac.yaml
kubectl apply -n default -f kubernetes/rbac/jenkins-deployer-rbac.yaml
kubectl apply -n default -f kubernetes/services/
kubectl apply -n default -f kubernetes/deployments/
kubectl apply -n default -f kubernetes/hpa/
kubectl get deployments,pods,svc,hpa -n default
```

### Monitoring configuration

The tested environment uses Helm-managed Prometheus and Grafana releases in the `monitoring` namespace. Inspect the supplied Helm values before installing/upgrading; the Grafana persistence values depend on an existing `grafana-data` PVC, and the dashboard provisioning requires its ConfigMap and a working Prometheus datasource.

```bash
helm list -n monitoring
kubectl get pods,pvc,svc -n monitoring
```

Use the committed dashboard JSON and provisioning files to recreate the dashboard. Review `monitoring/grafana/scripts/create-configmaps.sh` and the associated values files before applying them. The main dashboard and datasource provisioning were verified; file-based alert provisioning was tested separately, while the main Grafana alert rules remain UI-managed in the tested release.

Configure SMTP using a Kubernetes Secret supplied separately from Git. Do not commit actual SMTP passwords or service account tokens. Existing Grafana data should be backed up before Helm or provisioning changes.

### Start an existing lab

The following commands are for the original WSL setup, where Jenkins, rootless Docker, the agent and Minikube are already configured. Keep the native Docker service available; the original lab avoided running Docker Desktop concurrently after a network conflict.

```bash
sudo systemctl start docker
minikube start -p minikube
minikube status
kubectl get nodes
kubectl get deployments,pods,svc,hpa -n default
kubectl get pods,pvc -n monitoring
```

Start the CI user's rootless Docker and the Jenkins services (UID `1003` is specific to the original lab):

```bash
sudo systemctl start user@1003.service
sudo -u nexops-ci -H env \
  XDG_RUNTIME_DIR=/run/user/1003 \
  DBUS_SESSION_BUS_ADDRESS=unix:path=/run/user/1003/bus \
  systemctl --user start docker
sudo systemctl start jenkins nexops-jenkins-agent
sudo systemctl is-active jenkins nexops-jenkins-agent
```

Check the credential timer and refresh the token if needed, after the cluster is ready:

```bash
systemctl list-timers --all | grep nexops
sudo systemctl start nexops-token-renewal.service
sudo -u nexops-ci -H kubectl auth whoami
```

### Run the dashboard

Use separate terminals for long-running port forwards and the frontend:

```bash
# Terminal 1: Grafana
kubectl port-forward -n monitoring svc/grafana 3000:80
```

```bash
# Terminal 2: Prometheus
kubectl port-forward -n monitoring svc/prometheus-server 9090:80
```

```bash
# Terminal 3: React dashboard (from repository root)
cd frontend
npm ci
NEXOPS_API_TARGET="http://$(minikube ip):30080" npm run dev
```

Optional live Kubernetes watches:

```bash
# Terminal 4
kubectl get pods -n default -w
```

```bash
# Terminal 5
kubectl get hpa -n default -w
```

| Interface | Lab URL |
|---|---|
| NexOps dashboard | http://localhost:5173 |
| Grafana | http://localhost:3000 |
| Prometheus | http://localhost:9090 |
| Jenkins | http://127.0.0.1:8090 |
| API health | `http://<minikube-ip>:30080/health` |

### Jenkins configuration

For a fresh Jenkins installation, configure a Pipeline job using **Pipeline script from SCM**, the repository's `main` branch, private Git credentials if required, and script path `Jenkinsfile`. The pipeline expects a dedicated agent with label `nexops-agent` and access to rootless Docker and the restricted Kubernetes kubeconfig. Inspect the `environment` block for host-specific socket paths, registry addresses, kubeconfig location and API URL. Update them for your environment before running a build.

Run a first build with both parameters false. Once SCM polling is registered, a new Git commit should trigger another dry-run build. Enable `DEPLOY` only when you intend to change the live microservices. Never enable `TEST_ROLLBACK` on a production system.

## API and verification

| Method | Endpoint | Purpose |
|---|---|---|
| GET | `/health` | Service health |
| GET | `/api/v1/kubernetes/nodes` | Cluster nodes |
| GET | `/api/v1/kubernetes/pods` | Pod information |
| GET | `/api/v1/kubernetes/deployments` | Deployment information |
| GET | `/api/v1/kubernetes/namespaces` | Namespace information |
| GET | `/api/v1/metrics/infrastructure` | Infrastructure metrics |
| GET | `/metrics` | Prometheus exposition |
| GET | `/api/v1/tasks` | Available tasks |
| POST | `/api/v1/jobs` | Forward a job to the worker |

Verify the currently deployed image versions and application health:

```bash
kubectl get deployments api-deployment worker-deployment -n default \
  -o custom-columns='DEPLOYMENT:.metadata.name,IMAGE:.spec.template.spec.containers[0].image,PULL-POLICY:.spec.template.spec.containers[0].imagePullPolicy'

kubectl get deployments,pods,hpa -n default
```

Run the six independent smoke checks:

```bash
API_URL="http://$(minikube ip):30080"
for endpoint in \
  /health \
  /api/v1/kubernetes/nodes \
  /api/v1/kubernetes/pods \
  /api/v1/kubernetes/deployments \
  /api/v1/kubernetes/namespaces \
  /api/v1/metrics/infrastructure
do
  printf '%-42s ' "$endpoint"
  curl -fsS --max-time 15 -o /dev/null -w 'HTTP %{http_code}\n' \
    "$API_URL$endpoint" || break
done
```

Expected: all six endpoints return HTTP 200. The deploy script also checks that responses parse as JSON. These checks do not constitute comprehensive functional or end-to-end testing of the worker job workflow.

## Security and credential rotation

- API service uses a dedicated read-only Kubernetes service account for the cluster resources it displays.
- Worker has a separate service account and does not require a mounted API token.
- Jenkins uses a restricted service account that can get and patch the two named deployments, rather than an administrator kubeconfig. Direct secret listing is denied. Deployment patch access is still powerful and is not a complete security boundary.
- Rootless Docker separates CI image builds from the rootful Docker daemon used by Minikube.
- npm audit blocks reported high or critical vulnerabilities. This is not a full software supply chain or container vulnerability scan.
- The host token renewal script requests a short-lived token (24 hours requested), validates its identity, and atomically replaces the CI kubeconfig as the CI user. A separate systemd timer schedules renewal every six hours and attempts renewal after startup.

The host service files are stored under `infrastructure/systemd/`. Review their hardcoded usernames, paths and API address before installing them on another machine. Install the reviewed script as root-owned under `/usr/local/sbin/`, and the service/timer under `/etc/systemd/system/`. Never give the CI user write access to the root-executed renewal script. The trusted renewal process uses the lab administrator's existing credentials; Jenkins does not receive those credentials.

For an already configured host:

```bash
sudo systemctl daemon-reload
sudo systemctl start nexops-token-renewal.service
sudo systemctl enable --now nexops-token-renewal.timer
systemctl list-timers --all | grep nexops
sudo journalctl -u nexops-token-renewal.service -n 15 --no-pager
sudo -u nexops-ci -H kubectl auth whoami
sudo -u nexops-ci -H kubectl auth can-i patch deployments.apps/api-deployment -n default
sudo -u nexops-ci -H kubectl auth can-i list secrets -n default
```

Expected permission checks: `yes` and `no`, respectively. Renewal setup and initial service execution were tested; continued scheduled renewals and restart behavior should be monitored.

## Troubleshooting and recovery

| Symptom | Check / action |
|---|---|
| Jenkins `Unauthorized` | Inspect the renewal service logs, confirm Minikube is available, renew the token, and verify CI identity. |
| Jenkins cannot reach the registry or API | Compare `minikube ip` with Jenkinsfile and renewal script addresses. Update the trusted host configuration if the node IP changed. |
| Frontend cannot load cluster data | Verify API health and NodePort connectivity, then restart Vite with the correct `NEXOPS_API_TARGET`. |
| HPA does not scale | Check metrics-server, `kubectl top pods -n default`, CPU requests and `kubectl describe hpa api-hpa -n default`. |
| Grafana dashboard missing | Check the `grafana-data` PVC, dashboard ConfigMap and provisioning configuration. Restore from the exported JSON or a verified backup if necessary. |
| Registry images missing | Check registry PVC binding, volume mount, deployment and catalog. Republish the required tags from trusted images if needed. |
| Build fails after a rollout | Inspect the Jenkins console for the original error and any rollback errors. Verify live image references, readiness and smoke checks. |
| SCM polling does not trigger | Check the Git Polling Log, GitHub credentials, schedule and whether the Jenkins controller is running. |

Do not delete the Minikube cluster or PVCs as a routine recovery step. Local persistent volumes survive tested restarts, but they are not independent disaster-recovery backups. Store verified backups outside the cluster, and protect any sensitive data they contain.

## Screenshots and demonstration

Suggested evidence to capture for a portfolio demonstration (screenshots are not bundled in this README):

1. NexOps frontend showing live cluster infrastructure.
2. Grafana dashboard with application and Kubernetes metrics.
3. HPA scaling under load and returning to one replica.
4. Jenkins Build #3 successful deployment and Build #8 SCM-triggered success.
5. Jenkins Build #5 intentional failure and successful rollback logs.
6. Terminal verification of restored images, healthy endpoints and restricted RBAC.

Add sanitized screenshots under `docs/screenshots/` before linking them here. Avoid exposing passwords, tokens, personal email addresses or private infrastructure details in public screenshots.

## Scope and future improvements

NexOps is a local DevOps/SRE demonstrator, not a production-ready managed platform. The current release intentionally excludes ML-based prediction. Scaling is reactive and CPU-based, and healing uses Kubernetes-native mechanisms. Jenkins builds the frontend but does not deploy it. The local registry uses HTTP within the lab; production delivery would need authenticated TLS, image scanning and stronger isolation. Other future improvements include digest-pinned promotion, full automated tests, independent off-cluster backups, reproducible fresh-host provisioning, stronger rollback failure handling, and multi-node/cloud deployment.

The controlled rollback is exception-driven and does not guarantee recovery from cluster outages, registry loss, abrupt Jenkins termination or every failure mode. The token rotation and polling workflows require the WSL host and relevant services to be available; node address changes may require configuration updates.

