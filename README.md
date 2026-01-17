# End-to-End MLOps with MLflow

A complete MLOps project demonstrating end-to-end machine learning workflow using MLflow for experiment tracking, model registry, and model serving. This repository showcases infrastructure-as-code (Terraform), configuration management (Ansible), and Kubernetes deployment for production ML systems.

## 🎯 Project Overview

This project implements a wine quality prediction model with:
- **MLflow Tracking Server**: Experiment tracking and metrics logging
- **MLflow Model Registry**: Model versioning and lifecycle management
- **Model Serving**: Multiple deployment options (local, VM, Kubernetes)
- **Infrastructure as Code**: Automated cloud infrastructure provisioning
- **Configuration Management**: Automated server setup and deployment

## 📋 Table of Contents

- [Architecture](#architecture)
- [Prerequisites](#prerequisites)
- [Quick Start](#quick-start)
- [Project Structure](#project-structure)
- [Usage Guide](#usage-guide)
  - [1. Local Development](#1-local-development)
  - [2. Cloud Infrastructure Setup](#2-cloud-infrastructure-setup)
  - [3. Model Training and Registry](#3-model-training-and-registry)
  - [4. Model Deployment](#4-model-deployment)
  - [5. Making Predictions](#5-making-predictions)
- [Deployment Options](#deployment-options)
- [Configuration](#configuration)
- [Troubleshooting](#troubleshooting)

## 🏗️ Architecture

```
┌─────────────────────────────────────────────────────────────┐
│                     Data Scientists                          │
│              (Train Models, Track Experiments)               │
└─────────────────┬───────────────────────────────────────────┘
                  │
                  ▼
┌─────────────────────────────────────────────────────────────┐
│                  MLflow Tracking Server                      │
│            (PostgreSQL + DigitalOcean Spaces)                │
└─────────────────┬───────────────────────────────────────────┘
                  │
                  ▼
┌─────────────────────────────────────────────────────────────┐
│                   MLflow Model Registry                      │
│              (Version Control, Staging, Production)          │
└─────────────────┬───────────────────────────────────────────┘
                  │
                  ▼
┌─────────────────────────────────────────────────────────────┐
│                   Model Serving Options                      │
│  ┌───────────┬──────────────┬─────────────────────────┐    │
│  │   Local   │  VM (Nginx)  │  Kubernetes Cluster     │    │
│  └───────────┴──────────────┴─────────────────────────┘    │
└─────────────────────────────────────────────────────────────┘
```

## 🔧 Prerequisites

### Required Software
- **Python 3.12+** - Programming language
- **uv** - Fast Python package installer (recommended) or pip
- **Terraform** - Infrastructure provisioning
- **Ansible** - Configuration management
- **kubectl** - Kubernetes CLI (for K8s deployment)
- **Docker** - Container runtime (optional, for local testing)

### Cloud Accounts
- **DigitalOcean Account** - For cloud infrastructure
  - API Token with read/write access
  - SSH key added to your account

### Installation

```bash
# Install uv (Python package manager)
curl -LsSf https://astral.sh/uv/install.sh | sh

# Clone the repository
git clone <your-repo-url>
cd ml-flow

# Install Python dependencies
uv sync
# OR using pip
pip install -r requirements.txt
```

## 🚀 Quick Start

### Option 1: Local Development (No Cloud Required)

```bash
# 1. Train a model locally
python local/train_model.py

# 2. Start MLflow UI locally
mlflow ui

# 3. View experiments at http://localhost:5000
```

### Option 2: Full Cloud Deployment

```bash
# 1. Set up infrastructure
cd terraform
terraform init
terraform apply

# 2. Deploy MLflow server
cd ../ansible
ansible-playbook -i <inventory> playbook.yml

# 3. Train and register models
python scripts/train_model.py
python scripts/register_model.py

# 4. Deploy to Kubernetes
kubectl apply -f k8s/
```

## 📁 Project Structure

```
ml-flow/
├── local/              # Local development scripts
│   ├── train_model.py          # Train model locally
│   ├── register_model.py       # Register model to MLflow
│   ├── load_model.py           # Load model from registry
│   ├── request_real_time_test.py   # Test real-time predictions
│   └── request_batch_test.py   # Test batch predictions
│
├── scripts/            # Production scripts (same as local/)
│   └── ...             # Scripts for cloud/production use
│
├── terraform/          # Infrastructure as Code
│   ├── main.tf         # Main infrastructure definition
│   ├── variables.tf    # Variable declarations
│   ├── outputs.tf      # Output values
│   └── terraform.tfvars # Your configuration values
│
├── ansible/            # Configuration Management
│   ├── playbook.yml            # MLflow server deployment
│   ├── playbook_mlserver.yml   # MLServer deployment
│   └── roles/          # Ansible roles
│       ├── mlflow/     # MLflow setup and services
│       ├── mlserver/   # MLServer serving setup
│       └── nginx/      # Reverse proxy configuration
│
├── k8s/                # Kubernetes manifests
│   ├── mlflow-inference-deployment.yaml
│   ├── inference-pipeline-with-observability.yaml
│   └── ingress.yaml
│
├── pyproject.toml      # Python project configuration
└── README.md           # This file
```

## 📖 Usage Guide

### 1. Local Development

Perfect for experimentation and testing without cloud costs.

#### Train Your First Model

```bash
# Navigate to local directory
cd local

# Train a model with MLflow tracking
python train_model.py
```

This script will:
- Load the wine quality dataset
- Train an ElasticNet regression model
- Log parameters, metrics, and model to MLflow
- Output performance metrics (RMSE, MAE, R²)

#### View Experiments

```bash
# Start MLflow UI
mlflow ui

# Open browser to http://localhost:5000
# Explore experiments, runs, and models
```

### 2. Cloud Infrastructure Setup

Deploy a production-ready MLflow server on DigitalOcean.

#### Configure Terraform

```bash
cd terraform

# Create terraform.tfvars file
cat > terraform.tfvars << EOF
do_token = "your_digitalocean_api_token"
ssh_key_name = "your_ssh_key_name"
region = "nyc3"
project_name = "mlflow"
mlflow_user = "mlflow"
mlflow_password = "your_secure_password"
domain_name = ""  # Optional: your domain
EOF
```

#### Provision Infrastructure

```bash
# Initialize Terraform
terraform init

# Preview changes
terraform plan

# Apply infrastructure
terraform apply

# Save outputs for later use
terraform output > ../outputs.txt
```

**What gets created:**
- VPC for private networking
- PostgreSQL database (MLflow backend)
- DigitalOcean Spaces bucket (artifact storage)
- Droplet (VM) for MLflow server
- Optional: MLServer serving droplet
- Firewall rules and security settings

#### Deploy MLflow Server with Ansible

```bash
cd ../ansible

# Create inventory file with your droplet IP
cat > inventory.ini << EOF
[mlflow_servers]
mlflow_server ansible_host=YOUR_DROPLET_IP ansible_user=root
EOF

# Run Ansible playbook
ansible-playbook -i inventory.ini playbook.yml
```

**What gets configured:**
- Python environment and dependencies
- MLflow tracking server (port 5000)
- MLflow serving server (port 5001)
- Nginx reverse proxy with SSL (optional)
- Systemd services for auto-start
- Database connections and S3 storage

### 3. Model Training and Registry

Train models and manage them through the MLflow Model Registry.

#### Set Environment Variables

```bash
# Create .env file or export variables
export MLFLOW_TRACKING_URI="http://your-mlflow-server.com"
export MLFLOW_USERNAME="mlflow"
export MLFLOW_PASSWORD="your_secure_password"
export AWS_ACCESS_KEY_ID="your_spaces_key"
export AWS_SECRET_ACCESS_KEY="your_spaces_secret"
export MLFLOW_S3_ENDPOINT_URL="https://nyc3.digitaloceanspaces.com"
```

#### Train Models

```bash
cd scripts

# Train a model
python train_model.py

# View the run in MLflow UI
# Navigate to http://your-mlflow-server.com
```

#### Register Models

```bash
# Register the best model from an experiment
python register_model.py
```

This script will:
1. Find the best performing model from your experiment
2. Register it in the Model Registry
3. Optionally transition it to "Staging" or "Production"

#### Load and Use Models

```bash
# Load a model from the registry
python load_model.py
```

### 4. Model Deployment

Deploy your models for real-time or batch predictions.

#### Option A: Local Docker Deployment

```bash
# Serve a model locally with MLflow
mlflow models serve \
  -m "models:/wine-quality-model/Production" \
  -h 0.0.0.0 -p 5001

# Test the endpoint
python local/request_real_time_test.py
```

#### Option B: VM Deployment with MLServer

```bash
cd ansible

# Deploy MLServer on a dedicated droplet
ansible-playbook -i inventory.ini playbook_mlserver.yml
```

Benefits:
- High performance serving with MLServer
- Nginx load balancing
- Production-ready deployment
- Health checks and monitoring

#### Option C: Kubernetes Deployment

```bash
cd k8s

# Deploy to Kubernetes cluster
kubectl apply -f mlflow-inference-deployment.yaml

# Check deployment status
kubectl get pods
kubectl get services

# Deploy with observability (includes Prometheus metrics)
kubectl apply -f inference-pipeline-with-observability.yaml

# Set up ingress (if using domain)
kubectl apply -f ingress.yaml
```

Features:
- Auto-scaling (3 replicas)
- Load balancing
- Health checks (liveness & readiness probes)
- Prometheus metrics integration
- Resource limits (CPU/Memory)

### 5. Making Predictions

#### Real-time Predictions

```bash
# Test local/VM deployment
python scripts/request_real_time_test.py

# Test Kubernetes deployment
python scripts/request_k8s_real_time.py
```

Example request format:
```python
import requests

payload = {
    "dataframe_split": {
        "columns": ["feature_0", "feature_1", ..., "feature_12"],
        "data": [[1.2, 3.4, 5.6, ...]]  # Your features
    }
}

response = requests.post(
    "http://your-endpoint/invocations",
    json=payload,
    headers={"Content-Type": "application/json"}
)

print(response.json())  # Predictions
```

#### Batch Predictions

```bash
# Test batch inference
python scripts/request_batch_test.py

# Kubernetes batch inference
python scripts/request_k8s_batch.py
```

## 🎛️ Deployment Options

### Comparison

| Feature | Local | VM (Ansible) | Kubernetes |
|---------|-------|--------------|------------|
| **Cost** | Free | ~$24-42/month | ~$100+/month |
| **Setup Time** | Minutes | 30 minutes | 1-2 hours |
| **Scalability** | Limited | Manual | Auto-scaling |
| **High Availability** | No | Limited | Yes |
| **Best For** | Development | Small/Medium Apps | Production |
| **Monitoring** | Basic | Nginx logs | Prometheus/Grafana |

### When to Use Each

- **Local**: Development, testing, learning
- **VM Deployment**: Cost-effective production for low-traffic applications
- **Kubernetes**: High-traffic production, need for auto-scaling and HA

## ⚙️ Configuration

### MLflow Configuration

Key environment variables:

```bash
# Tracking Server
MLFLOW_TRACKING_URI=http://your-server.com
MLFLOW_TRACKING_USERNAME=mlflow
MLFLOW_TRACKING_PASSWORD=your_password

# Artifact Storage (DigitalOcean Spaces)
AWS_ACCESS_KEY_ID=your_spaces_key
AWS_SECRET_ACCESS_KEY=your_spaces_secret
MLFLOW_S3_ENDPOINT_URL=https://nyc3.digitaloceanspaces.com

# Database (for backend store)
DATABASE_URL=postgresql://user:pass@host:port/dbname
```

### Ansible Variables

Edit `ansible/roles/mlflow/defaults/main.yml`:

```yaml
mlflow_tracking_port: 5000
mlflow_serving_port: 5001
domain_name: ""  # Optional
enable_ssl: false  # Set true for HTTPS
```

### Kubernetes Configuration

Edit `k8s/mlflow-inference-deployment.yaml`:

```yaml
spec:
  replicas: 3  # Number of pods
  resources:
    limits:
      cpu: "1"
      memory: "1Gi"
    requests:
      cpu: "0.5"
      memory: "512Mi"
```

## 🐛 Troubleshooting

### Common Issues

#### MLflow Connection Error

```bash
# Check if MLflow server is running
curl http://your-mlflow-server.com/health

# Verify credentials
echo $MLFLOW_TRACKING_USERNAME
echo $MLFLOW_TRACKING_URI
```

#### Artifact Storage Issues

```bash
# Test S3/Spaces connectivity
aws s3 ls --endpoint-url=https://nyc3.digitaloceanspaces.com

# Verify credentials
echo $AWS_ACCESS_KEY_ID
```

#### Model Serving 404 Error

```bash
# Check if model exists in registry
mlflow models list

# Verify model URI format
# Correct: models:/model-name/Production
# Incorrect: runs:/run-id/model
```

#### Kubernetes Pod Crashes

```bash
# Check pod logs
kubectl logs <pod-name>

# Check pod description
kubectl describe pod <pod-name>

# Check resource limits
kubectl top pods
```

### Getting Help

1. Check MLflow documentation: https://mlflow.org/docs/latest/
2. Review Terraform/Ansible logs for infrastructure issues
3. Check application logs in `/opt/mlflow/logs/` on the server
4. Use `kubectl logs` for Kubernetes deployments

## 🔒 Security Best Practices

1. **Never commit secrets** to version control
2. Use **environment variables** for sensitive data
3. Enable **SSL/TLS** for production deployments
4. Use **strong passwords** for MLflow authentication
5. Configure **firewall rules** to restrict access
6. Regularly **update dependencies** and security patches
7. Use **Kubernetes secrets** for K8s deployments

## 📚 Additional Resources

- [MLflow Documentation](https://mlflow.org/docs/latest/)
- [Terraform DigitalOcean Provider](https://registry.terraform.io/providers/digitalocean/digitalocean/latest/docs)
- [Ansible Documentation](https://docs.ansible.com/)
- [Kubernetes Documentation](https://kubernetes.io/docs/)

## 🤝 Contributing

Contributions are welcome! Please:
1. Fork the repository
2. Create a feature branch
3. Make your changes
4. Submit a pull request

## 📝 License

This project is provided as-is for educational and demonstration purposes.

## 👤 Author

Paulo Yun Cha

---

**Happy MLOps! 🚀**