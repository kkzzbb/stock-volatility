#!/usr/bin/env bash
# Deploy the API to a local Kubernetes cluster with kind. Run from the project folder: bash k8s/deploy.sh
set -euo pipefail

CLUSTER=stock-volatility
IMAGE=stock-volatility:v1

echo "1/4 Building the Docker image $IMAGE"
docker build -t "$IMAGE" .

echo "2/4 Creating the kind cluster '$CLUSTER' (skipped if it exists)"
kind get clusters | grep -qx "$CLUSTER" || kind create cluster --name "$CLUSTER"

echo "3/4 Loading the image into the cluster"
kind load docker-image "$IMAGE" --name "$CLUSTER"

echo "4/4 Deploying"
EXISTS=$(kubectl --context "kind-$CLUSTER" get deployment stock-volatility --ignore-not-found -o name)
kubectl --context "kind-$CLUSTER" apply -f k8s/deployment.yaml -f k8s/service.yaml
if [ -n "$EXISTS" ]; then
  kubectl --context "kind-$CLUSTER" rollout restart deployment/stock-volatility   # redeploy: pick up the rebuilt image
fi
kubectl --context "kind-$CLUSTER" rollout status deployment/stock-volatility --timeout=180s
kubectl --context "kind-$CLUSTER" get pods,service -l app=stock-volatility -o wide

echo
echo "Done. To send requests, run:"
echo "  kubectl --context kind-$CLUSTER port-forward service/stock-volatility 9696:80"
echo "then, in another terminal: python3 predict_test.py"
