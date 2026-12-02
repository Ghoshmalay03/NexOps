
import json
import os
import subprocess
import time
import urllib.request

NAMESPACE = "default"
REGISTRY = "localhost:5000"
TAG = os.environ["IMAGE_TAG"]
API_URL = os.environ["NEXOPS_API_URL"]

TARGETS = [
    ("worker-deployment", "worker-container", "nexops-worker"),
    ("api-deployment", "api-container", "nexops-api"),
]


def kubectl(*args):
    return subprocess.check_output(
        ["kubectl", "-n", NAMESPACE, *args],
        text=True,
        timeout=30
    )


def get_deployment(name):
    return json.loads(
        kubectl("get", "deployment", name, "-o", "json")
    )


def patch_image(deployment, container, image, policy,
                dry_run=False):

    patch = {
        "spec": {
            "template": {
                "spec": {
                    "containers": [{
                        "name": container,
                        "image": image,
                        "imagePullPolicy": policy
                    }]
                }
            }
        }
    }

    args = [
        "patch", "deployment", deployment,
        "--type=strategic",
        "-p", json.dumps(patch)
    ]

    if dry_run:
        args.append("--dry-run=server")

    print(kubectl(*args), flush=True)


def wait_for_rollout(name, image, container):
    deadline = time.monotonic() + 240

    while time.monotonic() < deadline:
        deployment = get_deployment(name)
        spec = deployment["spec"]
        status = deployment.get("status", {})
        generation = deployment["metadata"]["generation"]
        desired = spec.get("replicas", 1)

        current = next(
            c for c in spec["template"]["spec"]["containers"]
            if c["name"] == container
        )

        if (
            current["image"] == image
            and status.get("observedGeneration", 0) >= generation
            and status.get("updatedReplicas", 0) == desired
            and status.get("availableReplicas", 0) == desired
            and status.get("replicas", 0) == desired
        ):
            print(f"Rollout successful: {name}", flush=True)
            return

        time.sleep(5)

    raise RuntimeError(f"Rollout timed out: {name}")


def smoke_test():
    endpoints = [
        "/health",
        "/api/v1/kubernetes/nodes",
        "/api/v1/kubernetes/pods",
        "/api/v1/kubernetes/deployments",
        "/api/v1/kubernetes/namespaces",
        "/api/v1/metrics/infrastructure",
    ]

    for endpoint in endpoints:
        with urllib.request.urlopen(
            API_URL + endpoint, timeout=15
        ) as response:

            if response.status != 200:
                raise RuntimeError(f"Failed: {endpoint}")

            json.loads(response.read())

            print(
                f"PASS: {endpoint} -> HTTP 200",
                flush=True
            )


previous = {}
attempted = []

dry_run = os.environ.get("DEPLOY", "false").lower() != "true"

test_rollback = (
    os.environ.get("TEST_ROLLBACK", "false").lower() == "true"
)

if test_rollback and dry_run:
    raise RuntimeError("Rollback testing requires DEPLOY=true")

try:
    for deployment, container, repository in TARGETS:
        current = get_deployment(deployment)

        original = next(
            c for c in current["spec"]["template"]["spec"]["containers"]
            if c["name"] == container
        )

        previous[deployment] = (
            original["image"],
            original["imagePullPolicy"]
        )

        image = f"{REGISTRY}/{repository}:{TAG}"

        if not dry_run:
            attempted.append((deployment, container))

        patch_image(
            deployment, container, image,
            "IfNotPresent", dry_run
        )

        if not dry_run:
            wait_for_rollout(deployment, image, container)

    if dry_run:
        print("Deployment dry run successful.")
    else:
        smoke_test()

        if test_rollback:
            print(
                "CONTROLLED FAILURE: Testing automatic rollback",
                flush=True
            )
            raise RuntimeError("Intentional rollback test failure")

        print("NexOps deployment successful.")

except Exception:
    print("Deployment failed.", flush=True)

    for deployment, container in reversed(attempted):
        old_image, old_policy = previous[deployment]

        try:
            print(f"Restoring {deployment}", flush=True)

            patch_image(
                deployment, container,
                old_image, old_policy
            )

            wait_for_rollout(
                deployment, old_image, container
            )

        except Exception as rollback_error:
            print(f"Rollback failed: {rollback_error}")

    raise
