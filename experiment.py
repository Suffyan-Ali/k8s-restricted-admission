"""Check restricted Pod admission."""

import json, yaml
from pathlib import Path

LABELS = [
    "pod-security.kubernetes.io/enforce=restricted",
    "pod-security.kubernetes.io/enforce-version=v1.36",
]

RULE = "The container drops all capabilities and disables privilege escalation."


def contract(m):
    return (
        m["Pod/compliant"]["spec"]["containers"][0]["securityContext"]["capabilities"][
            "drop"
        ]
        == ["ALL"]
        and m["Pod/compliant"]["spec"]["containers"][0]["securityContext"][
            "allowPrivilegeEscalation"
        ]
        is False
    )


def regress(m):
    m["Pod/compliant"]["spec"]["containers"][0]["securityContext"]["capabilities"][
        "drop"
    ] = []


def run(l, check):
    l.ready("pod/compliant")
    check(l.inside("compliant", "id", "-u") == "10001", "Effective user is 10001")
    bad = yaml.safe_load(Path(__file__).with_name("lab.yaml").read_text())
    bad["metadata"]["name"] = "incomplete"
    del bad["spec"]["containers"][0]["securityContext"]["allowPrivilegeEscalation"]
    l.k(
        "create",
        "--dry-run=server",
        "-f",
        "-",
        data=json.dumps(bad),
        reject="violates PodSecurity",
    )
    check(len(l.obj("pods")["items"]) == 1, "Only the compliant Pod exists")
