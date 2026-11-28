
import os
from kubernetes import client
from kubernetes.client.exceptions import ApiException


KUBERNETES_API_URL = os.getenv(
    "KUBERNETES_API_URL",
    "https://192.168.49.2:8443"
)

TOKEN_FILE = os.getenv(
    "KUBERNETES_TOKEN_FILE",
    "/var/run/secrets/kubernetes.io/serviceaccount/token"
)

CA_FILE = os.getenv(
    "KUBERNETES_CA_FILE",
    "/var/run/secrets/kubernetes.io/serviceaccount/ca.crt"
)


def get_kubernetes_client():
    """Create a secure Kubernetes API client."""

    if not os.path.isfile(TOKEN_FILE):
        raise RuntimeError("Kubernetes service account token not found")

    if not os.path.isfile(CA_FILE):
        raise RuntimeError("Kubernetes CA certificate not found")

    with open(TOKEN_FILE, "r") as token_file:
        token = token_file.read().strip()

    if not token:
        raise RuntimeError("Kubernetes service account token is empty")

    configuration = client.Configuration()
    configuration.host = KUBERNETES_API_URL
    configuration.verify_ssl = True
    configuration.ssl_ca_cert = CA_FILE

    configuration.api_key = {
        "authorization": token
    }

    configuration.api_key_prefix = {
        "authorization": "Bearer"
    }

    return client.ApiClient(configuration)


def get_kubernetes_apis():
    """Return Kubernetes Core and Apps API clients."""

    api_client = get_kubernetes_client()

    core_api = client.CoreV1Api(api_client)
    apps_api = client.AppsV1Api(api_client)

    return core_api, apps_api
