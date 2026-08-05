#!/bin/bash
set -e

echo "===== Updating System ====="
sudo apt update -y

echo "===== Installing Docker ====="
curl -fsSL https://get.docker.com | sudo sh
sudo systemctl enable docker
sudo systemctl start docker

sudo usermod -aG docker ubuntu

echo "===== Installing Kind ====="
curl -Lo ./kind https://kind.sigs.k8s.io/dl/latest/kind-linux-amd64
chmod +x kind
sudo mv kind /usr/local/bin/

echo "===== Installing kubectl ====="
curl -LO "https://dl.k8s.io/release/$(curl -L -s https://dl.k8s.io/release/stable.txt)/bin/linux/amd64/kubectl"
chmod +x kubectl
sudo mv kubectl /usr/local/bin/

echo "===== Creating Kind Cluster ====="
kind create cluster --name gitlab-demo

echo "===== Installing GitLab Runner ====="
curl -L https://packages.gitlab.com/install/repositories/runner/gitlab-runner/script.deb.sh | sudo bash
sudo apt install gitlab-runner -y

echo "===== Registering Runner ====="

sudo gitlab-runner register \
  --non-interactive \
  --url "$GITLAB_URL" \
  --token "$GITLAB_RUNNER_TOKEN" \
  --executor "docker" \
  --docker-image "alpine:latest" \
  --description "kind-runner" \
  --tag-list "docker,kind,kubernetes" \
  --run-untagged="true" \
  --locked="false"

echo "===== Copy kubeconfig ====="

sudo mkdir -p /home/gitlab-runner/.kube
sudo cp ~/.kube/config /home/gitlab-runner/.kube/config
sudo chown -R gitlab-runner:gitlab-runner /home/gitlab-runner/.kube

echo "===== Restart Runner ====="

sudo systemctl enable gitlab-runner
sudo systemctl restart gitlab-runner

echo "===== Installation Completed ====="