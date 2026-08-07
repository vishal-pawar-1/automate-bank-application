#!/bin/bash
set -e

sudo apt update -y

# docker install
sudo apt-get install docker.io -y

sudo usermod -aG docker ubuntu
sudo systemctl start docker 
sudo systemctl enable docker
#kindcluster install

echo "===== Installing Kind ====="
curl -Lo ./kind https://kind.sigs.k8s.io/dl/latest/kind-linux-amd64
chmod +x ./kind
sudo mv ./kind /usr/local/bin/kind

# kubectl install
echo "===== Installing kubectl ====="
curl -LO "https://dl.k8s.io/release/$(curl -L -s https://dl.k8s.io/release/stable.txt)/bin/linux/amd64/kubectl"
chmod +x ./kubectl
sudo mv ./kubectl /usr/local/bin/kubectl


echo "===== Verifying Installation ====="
docker --version
kind --version
kubectl version --client

echo "===== Installing GitLab Runner ====="
curl -L https://packages.gitlab.com/install/repositories/runner/gitlab-runner/script.deb.sh 
sudo bash script.deb.sh
sudo apt install gitlab-runner -y

echo "===== Registering Runner ====="

sudo gitlab-runner register \
  --non-interactive \
  --url "https://gitlab.com" \
  --token "${gitlab_runner_token}" \
  --executor "shell" \
  --description "bank-runner"

sudo usermod -aG docker gitlab-runner

sudo systemctl start gitlab-runner
sudo systemctl enable gitlab-runner