# Cafe DevOps — Full Toolchain Practice Project

A small Flask + SQLite cafe app (menu + orders dashboard) used to practise the complete DevOps toolchain.

## The 13 tools used

| # | Tool | Where in this project |
|---|---|---|
| 1 | **Python web app** | `app.py` — Flask menu, orders, /health, /metrics |
| 2 | **Linux administration** | `scripts/linux-admin.sh` |
| 3 | **GitHub source control** | `.github/`, push this folder to a new repo |
| 4 | **Docker** | `Dockerfile`, `docker-compose.yml` |
| 5 | **GitHub Actions** | `.github/workflows/ci.yml` — pytest + Docker build |
| 6 | **Render deployment** | `render.yaml` — Docker web service + disk |
| 7 | **Terraform** | `terraform/main.tf` — containers, network, volumes |
| 8 | **Ansible** | `ansible/site.yml` — host prep + venv + Docker |
| 9 | **Minikube / Kubernetes** | `k8s/` — namespace, deployment, NodePort service |
| 10 | **Prometheus** | `monitoring/prometheus/` — scrape config + alert rules |
| 11 | **Grafana** | `monitoring/grafana/` — datasources + dashboard JSON |
| 12 | **Loki** | `monitoring/loki/` + Promtail — log collection |
| 13 | **Automated alerts** | `monitoring/prometheus/alerts.yml` + Alertmanager |

## Quick start (local)

```bash
pip install -r requirements-dev.txt
python app.py          # http://127.0.0.1:5000
pytest -v              # 6 tests
```

## Full stack (Docker)

```bash
docker compose up -d --build
```

- App: http://localhost:5000
- Prometheus: http://localhost:9090
- Alertmanager: http://localhost:9093
- Grafana: http://localhost:3000 (admin / admin-change-me)
- Loki: http://localhost:3100

In Grafana, the **Cafe DevOps Overview** dashboard is auto-loaded under the DevOps folder.

## Terraform (IaC)

```bash
cd terraform
terraform init
terraform validate
terraform plan
terraform apply
terraform destroy
```

## Ansible

```bash
cd ansible
ansible-playbook -i inventory.ini site.yml
```

## Kubernetes (Minikube)

```bash
minikube start
eval $(minikube docker-env)
docker build -t cafe-devops:local .
kubectl apply -f k8s/
minikube service cafe-app -n cafe
```

## Render

Push to GitHub, create a Blueprint from `render.yaml`, and Render deploys the Docker image with a 1 GB persistent disk.

## Metrics exposed

- `cafe_orders_total{item,status}`
- `cafe_revenue_total{item}`
- `cafe_http_requests_total{method,endpoint,status}`
- `cafe_http_request_duration_seconds{endpoint}`

## Alerts

- `CafeAppDown` — app unreachable for 1 minute
- `HighErrorRate` — 5xx rate above 0.1 for 2 minutes
- `SlowRequests` — avg response above 0.5s for 5 minutes
- `NoOrders` — no orders in 1 hour (informational)

Configure a real receiver (Slack/email/webhook) in `monitoring/alertmanager/config.yml` to deliver notifications.
