#!/usr/bin/env bash
# Linux administration helper for the Cafe DevOps project.
set -euo pipefail

echo "== Cafe DevOps Linux setup =="
sudo apt-get update -y
sudo apt-get install -y python3 python3-venv python3-pip docker.io git curl || true
sudo systemctl enable --now docker || true

python3 -m venv .venv
source .venv/bin/activate
pip install --upgrade pip
pip install -r requirements-dev.txt

echo "Setup complete."
echo "Run app:    python app.py"
echo "Run tests:  pytest -v"
echo "Docker:     docker compose up -d --build"
echo "Terraform:  cd terraform && terraform init && terraform apply"
echo "Ansible:    cd ansible && ansible-playbook -i inventory.ini site.yml"
echo "Kubernetes: minikube start && kubectl apply -f k8s/"
