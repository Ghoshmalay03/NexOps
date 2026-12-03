import json
import subprocess

KUBECTL = "/usr/local/bin/kubectl"

ADMIN = [
    "/usr/sbin/runuser", "-u", "malay", "--",
    KUBECTL,
    "--kubeconfig=/home/malay/.kube/config",
    "--context=minikube"
]

SERVER = "https://192.168.49.2:8443"
ACCOUNT = "nexops-jenkins-deployer"

cluster_config = json.loads(
    subprocess.check_output(
        ADMIN + [
            "config", "view",
            "--raw", "--minify", "--flatten",
            "-o", "json"
        ],
        text=True,
        timeout=30
    )
)

cluster = cluster_config["clusters"][0]["cluster"]
ca_data = cluster["certificate-authority-data"]

response = json.loads(
    subprocess.check_output(
        ADMIN + [
            "--server=" + SERVER,
            "--request-timeout=15s",
            "create", "token", ACCOUNT,
            "-n", "default",
            "--duration=24h",
            "-o", "json"
        ],
        text=True,
        timeout=30
    )
)

config = {
    "apiVersion": "v1",
    "kind": "Config",
    "clusters": [{
        "name": "minikube",
        "cluster": {
            "server": SERVER,
            "certificate-authority-data": ca_data
        }
    }],
    "users": [{
        "name": ACCOUNT,
        "user": {
            "token": response["status"]["token"]
        }
    }],
    "contexts": [{
        "name": "nexops-ci",
        "context": {
            "cluster": "minikube",
            "user": ACCOUNT,
            "namespace": "default"
        }
    }],
    "current-context": "nexops-ci"
}

writer = """
import json
import os
import sys
import tempfile
import subprocess

directory = "/home/nexops-ci/.kube"

fd, path = tempfile.mkstemp(dir=directory)

try:
    with os.fdopen(fd, "w") as file:
        file.write(sys.stdin.read())

    os.chmod(path, 0o600)

    result = json.loads(
        subprocess.check_output([
            "/usr/local/bin/kubectl",
            "--kubeconfig=" + path,
            "--request-timeout=10s",
            "auth", "whoami", "-o", "json"
        ], text=True, timeout=20)
    )

    identity = result["status"]["userInfo"]["username"]

    expected = (
        "system:serviceaccount:default:"
        "nexops-jenkins-deployer"
    )

    if identity != expected:
        raise RuntimeError("Unexpected Kubernetes identity")

    os.replace(path, directory + "/config")

finally:
    if os.path.exists(path):
        os.unlink(path)
"""

subprocess.run(
    [
        "/usr/sbin/runuser", "-u", "nexops-ci",
        "--", "/usr/bin/python3", "-c", writer
    ],
    input=json.dumps(config),
    text=True,
    check=True,
    timeout=30
)

print("Jenkins token renewed successfully.")
print("Expiration:", response["status"]["expirationTimestamp"])
