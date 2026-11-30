#!/usr/bin/env bash

set -euo pipefail
umask 077

cd "$(dirname "$0")/../../.."

TEMP_DIR=$(mktemp -d)
trap 'rm -rf "$TEMP_DIR"' EXIT

export TEMP_DIR

python3 - <<'PY'
import json
import yaml
import os
from pathlib import Path

base = Path("monitoring/grafana")
temp = Path(os.environ["TEMP_DIR"])

# Prepare dashboard
data = json.loads(
    (base / "dashboards/ai-autoscaling-grafana-dashboard.json").read_text()
)

dashboard = data.get("dashboard", data)

assert dashboard["uid"] == "ai-autoscaling-monitoring"
assert len(dashboard["panels"]) == 15

dashboard.pop("id", None)

(temp / "dashboard.json").write_text(
    json.dumps(dashboard, indent=2)
)

# Prepare contact points
contacts = yaml.safe_load(
    (base / "alerting/contact-points.yaml").read_text()
)

contacts["contactPoints"] = [
    contact for contact in contacts["contactPoints"]
    if contact["name"] == "NexOps Email Alerts"
]

assert len(contacts["contactPoints"]) == 1

for contact in contacts["contactPoints"]:
    for receiver in contact["receivers"]:
        assert receiver.get("uid")

(temp / "contact-points.yaml").write_text(
    yaml.safe_dump(contacts, sort_keys=False)
)

print("Dashboard and contact point configuration validated.")
PY

kubectl create configmap nexops-grafana-dashboard \
  -n monitoring \
  --from-file=ai-autoscaling-grafana-dashboard.json="$TEMP_DIR/dashboard.json" \
  --dry-run=client -o yaml | kubectl apply -f -

kubectl create configmap nexops-grafana-alerting \
  -n monitoring \
  --from-file=nexops-alert-rules.yaml=monitoring/grafana/alerting/nexops-alert-rules.yaml \
  --from-file=contact-points.yaml="$TEMP_DIR/contact-points.yaml" \
  --from-file=notification-policies.yaml=monitoring/grafana/alerting/notification-policies.yaml \
  --dry-run=client -o yaml | kubectl apply -f -

echo "NexOps Grafana ConfigMaps configured successfully."
