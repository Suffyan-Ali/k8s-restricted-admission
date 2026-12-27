# Check restricted Pod admission

**Kubernetes fieldwork · 10 / 25 · Networking and access**  
[Suffyan Ali](https://github.com/Suffyan-Ali) · [All 25 projects](https://github.com/Suffyan-Ali/Suffyan-Ali/blob/main/KUBERNETES.md) · [Technical reference](https://kubernetes.io/docs/concepts/security/pod-security-admission/)

Run a non-root workload and dry-run a deliberately incomplete security context against namespace admission.

## The engineering problem

A manifest can be valid YAML and still fail policy admission. The runner labels only its own namespace for the restricted profile, starts an unprivileged container and then removes one required field from a second proposal. The rejected proposal is a server dry run.

~~~mermaid
flowchart TD
  A[Pod specification] --> B{Restricted checks}
  B -->|Pass| C[Verify real UID]
  B -->|Missing control| D[Admission refusal]
~~~

## Read the implementation

- [lab.yaml](lab.yaml) defines `Pod/compliant`.
- [experiment.py](experiment.py) contains the live assertions and a deliberately broken in-memory example. **The container drops all capabilities and disables privilege escalation.**
- [lab.py](lab.py) manages the isolated namespace, limits the wait time and stops on errors.

## 1. Run the offline test

On Ubuntu, use Python 3.10 or newer with venv and Git. Each repository stands alone.

~~~bash
git clone https://github.com/Suffyan-Ali/k8s-restricted-admission.git
cd k8s-restricted-admission
python3 -m venv .venv
source .venv/bin/activate
python3 -m pip install PyYAML==6.0.3
python3 lab.py test
~~~

Expect a passing rule and a rejected mutation. Open `regress()` to see which field changed. This test checks a specific design assumption without contacting a cluster.

## 2. Reproduce the experiment

Use Docker, [kind v0.33.0](https://kind.sigs.k8s.io/docs/user/quick-start/) and [kubectl](https://kubernetes.io/docs/tasks/tools/install-kubectl-linux/) 1.36. Run the following once for the series if you do not already have a dedicated `suffyan-labs` cluster. Cluster creation can change your active context. The runner always targets `kind-suffyan-labs`.

~~~bash
kind create cluster --name suffyan-labs --image kindest/node:v1.36.4@sha256:099e049362a1526b2db71494e1947aae99bd16290d7c895f2b7ea312e3cbfaed --wait 180s --config=- <<'EOF'
kind: Cluster
apiVersion: kind.x-k8s.io/v1alpha4
nodes:
- role: control-plane
- role: worker
- role: worker
EOF
~~~

From the repository directory, run the experiment once in a fresh namespace. Internet access is needed for the initial image pulls.

~~~bash
python3 lab.py run
~~~

## 3. Inspect the evidence

~~~bash
kubectl --context kind-suffyan-labs -n sa-restricted-admission get pod compliant -o yaml
kubectl --context kind-suffyan-labs -n sa-restricted-admission exec compliant -- id
kubectl --context kind-suffyan-labs -n sa-restricted-admission get namespace sa-restricted-admission --show-labels
~~~

The live user is 10001. The second request should fail with a PodSecurity violation. The only persisted Pod is compliant.

**If the result differs.** Check the namespace labels and make sure the lab administrator is not exempt from Pod Security Admission. Run `python3 lab.py inspect` for workload status and recent events. Keep the failing namespace until you have captured the relevant observations.

## Design review

Restricted controls reduce exposure. They do not replace image review, access control or isolation between tenants. Read-only root filesystems are an extra lab choice.

**Try a change.** Change only the expected UID in the test. Explain why admission can still pass while runtime verification fails.

## 4. Clean up

~~~bash
python3 lab.py clean
~~~

This removes the labeled `sa-restricted-admission` namespace and its lab data. Clean before repeating. After the last project, `kind delete cluster --name suffyan-labs` removes the entire disposable cluster. Use it only when you no longer need anything on that cluster.
