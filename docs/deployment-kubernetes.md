# Deployment to Kubernetes (local cluster with kind)

**Kubernetes** runs containers and keeps them running: it starts the requested number of copies, restarts any that fail,
and puts one address in front of them. **kind** ("Kubernetes in Docker") creates a full Kubernetes cluster inside Docker on
your own machine, free and with no cloud account.

## What gets deployed

| File | What it does |
|---|---|
| `k8s/deployment.yaml` | Runs **2 pods** (copies) of the API container. Health checks on `/health`: a pod gets traffic only once the model is loaded, and is restarted if it stops responding. CPU and memory limits per pod. |
| `k8s/service.yaml` | One stable address (`stock-volatility`, port 80) in front of the pods, forwarding to port 9696 |
| `k8s/deploy.sh` | Builds the image, creates the cluster if needed, loads the image into it, applies both files and waits until the pods are ready |

## Prerequisites

- Docker (running)
- kind and kubectl. On Linux (x86-64), installed to `~/.local/bin`:

```bash
curl -Lo kind https://github.com/kubernetes-sigs/kind/releases/download/v0.33.0/kind-linux-amd64
curl -Lo kubectl "https://dl.k8s.io/release/$(curl -Ls https://dl.k8s.io/release/stable.txt)/bin/linux/amd64/kubectl"
install -m 755 kind kubectl ~/.local/bin/
```

Other systems: [kind](https://kind.sigs.k8s.io/docs/user/quick-start/#installation), [kubectl](https://kubernetes.io/docs/tasks/tools/).

## Deploy

From the project folder:

```bash
bash k8s/deploy.sh
```

Takes about 2 minutes the first time (creating the cluster). Ends with both pods `Running`:

```
NAME                                    READY   STATUS    RESTARTS   AGE
pod/stock-volatility-58d976448b-n52fn   1/1     Running   0          6s
pod/stock-volatility-58d976448b-wm9kh   1/1     Running   0          12s

NAME                       TYPE        CLUSTER-IP     PORT(S)
service/stock-volatility   ClusterIP   10.96.189.56   80/TCP
```

## Test

Make the service reachable from your machine (keep this running):

```bash
kubectl --context kind-stock-volatility port-forward service/stock-volatility 9696:80
```

In a second terminal, use any option from the README's Quick start, for example:

```bash
python3 predict_test.py
```

```json
{"ticker": "TSLA", "as_of": "2025-12-23", "predicted_volatility": 27.92, "expected_weekly_move_pct": 3.93}
```

Or open http://localhost:9696/docs → `POST /predict` → **Try it out** → **Execute**.

## See Kubernetes replace a failed pod

```bash
kubectl --context kind-stock-volatility delete pod -l app=stock-volatility --wait=false
kubectl --context kind-stock-volatility get pods -l app=stock-volatility
```

Both pods are deleted, and Kubernetes starts two new ones within seconds to get back to the 2 requested.

## Update after a code or model change

Run `bash k8s/deploy.sh` again: it rebuilds the image and replaces the pods one at a time, so the service stays available.

## Clean up

```bash
kind delete cluster --name stock-volatility
```
