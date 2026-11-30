from kubernetes import client, config


def get_kubernetes_client():
    """Create a secure in-cluster Kubernetes API client."""

    configuration = client.Configuration()

    config.load_incluster_config(
        client_configuration=configuration
    )

    return client.ApiClient(configuration)


def get_kubernetes_apis():
    """Return Kubernetes Core and Apps API clients."""

    api_client = get_kubernetes_client()

    core_api = client.CoreV1Api(api_client)
    apps_api = client.AppsV1Api(api_client)

    return core_api, apps_api
