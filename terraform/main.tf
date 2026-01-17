# SSH Key - Use existing key from DigitalOcean account
data "digitalocean_ssh_key" "mlflow" {
  name = var.ssh_key_name
}

# VPC for private networking
resource "digitalocean_vpc" "mlflow" {
  name     = "${var.project_name}-vpc"
  region   = var.region
  ip_range = "10.10.10.0/24"
}

# PostgreSQL Database for MLflow tracking
resource "digitalocean_database_cluster" "mlflow_db" {
  name       = "${var.project_name}-db"
  engine     = "pg"
  version    = "16"
  size       = var.db_size
  region     = var.region
  node_count = 1

  private_network_uuid = digitalocean_vpc.mlflow.id
}

# Database for MLflow
resource "digitalocean_database_db" "mlflow" {
  cluster_id = digitalocean_database_cluster.mlflow_db.id
  name       = "mlflow"
}

# Database user
resource "digitalocean_database_user" "mlflow" {
  cluster_id = digitalocean_database_cluster.mlflow_db.id
  name       = "mlflow"
}

# Random suffix for bucket name (must be globally unique)
resource "random_string" "bucket_suffix" {
  length  = 3
  special = false
  upper   = false
}

# Spaces bucket for artifact storage
resource "digitalocean_spaces_bucket" "mlflow_artifacts" {
  name   = "${var.project_name}-artifacts-${random_string.bucket_suffix.result}"
  region = var.region
  acl    = "private"

  versioning {
    enabled = true
  }
}

# Spaces access key for MLflow
# resource "digitalocean_spaces_bucket_object" "readme" {
#   region       = digitalocean_spaces_bucket.mlflow_artifacts.region
#   bucket       = digitalocean_spaces_bucket.mlflow_artifacts.name
#   key          = "README.txt"
#   content      = "MLflow Artifacts Storage"
#   content_type = "text/plain"
# }


# MLflow Server Droplet
resource "digitalocean_droplet" "mlflow" {
  image    = "ubuntu-22-04-x64"
  name     = "${var.project_name}-server"
  region   = var.region
  size     = var.droplet_size
  vpc_uuid = digitalocean_vpc.mlflow.id

  ssh_keys = [data.digitalocean_ssh_key.mlflow.id]

  tags = ["mlflow", "tracking", "serving"]

  # Wait for the droplet to be ready
  user_data = <<-EOF
    #!/bin/bash
    apt-get update
    apt-get install -y python3-pip python3-venv nginx certbot python3-certbot-nginx
  EOF
}

# Firewall
resource "digitalocean_firewall" "mlflow" {
  name = "${var.project_name}-firewall"

  droplet_ids = [digitalocean_droplet.mlflow.id]

  # SSH
  inbound_rule {
    protocol         = "tcp"
    port_range       = "22"
    source_addresses = ["0.0.0.0/0", "::/0"]
  }

  # HTTP
  inbound_rule {
    protocol         = "tcp"
    port_range       = "80"
    source_addresses = ["0.0.0.0/0", "::/0"]
  }

  # HTTPS
  inbound_rule {
    protocol         = "tcp"
    port_range       = "443"
    source_addresses = ["0.0.0.0/0", "::/0"]
  }

  # MLflow tracking server - allow from VPC
  inbound_rule {
    protocol         = "tcp"
    port_range       = "5000"
    source_addresses = ["10.10.10.0/24"]
  }

  # Allow all outbound
  outbound_rule {
    protocol              = "tcp"
    port_range            = "1-65535"
    destination_addresses = ["0.0.0.0/0", "::/0"]
  }

  outbound_rule {
    protocol              = "udp"
    port_range            = "1-65535"
    destination_addresses = ["0.0.0.0/0", "::/0"]
  }

  outbound_rule {
    protocol              = "icmp"
    destination_addresses = ["0.0.0.0/0", "::/0"]
  }
}

# Database firewall - allow access from both MLflow and MLServer droplets
resource "digitalocean_database_firewall" "mlflow_db" {
  cluster_id = digitalocean_database_cluster.mlflow_db.id

  # Allow MLflow tracking server
  rule {
    type  = "droplet"
    value = digitalocean_droplet.mlflow.id
  }

  # Allow MLServer serving droplet (for model registry metadata)
  rule {
    type  = "droplet"
    value = digitalocean_droplet.mlserver_serving.id
  }

  # Explicit dependency to ensure droplets are created first
  depends_on = [
    digitalocean_droplet.mlflow,
    digitalocean_droplet.mlserver_serving
  ]
}

# MLServer Serving Droplet (separate instance for model serving)
resource "digitalocean_droplet" "mlserver_serving" {
  image    = "ubuntu-22-04-x64"
  name     = "${var.project_name}-mlserver"
  region   = var.region
  size     = var.serving_droplet_size
  vpc_uuid = digitalocean_vpc.mlflow.id

  ssh_keys = [data.digitalocean_ssh_key.mlflow.id]

  tags = ["mlserver", "serving", "production"]

  user_data = <<-EOF
    #!/bin/bash
    apt-get update
    apt-get install -y python3-pip python3-venv nginx
  EOF
}

# Firewall for MLServer serving droplet
resource "digitalocean_firewall" "mlserver_serving" {
  name = "${var.project_name}-mlserver-firewall"

  droplet_ids = [digitalocean_droplet.mlserver_serving.id]

  # SSH
  inbound_rule {
    protocol         = "tcp"
    port_range       = "22"
    source_addresses = ["0.0.0.0/0", "::/0"]
  }

  # HTTP
  inbound_rule {
    protocol         = "tcp"
    port_range       = "80"
    source_addresses = ["0.0.0.0/0", "::/0"]
  }

  # HTTPS
  inbound_rule {
    protocol         = "tcp"
    port_range       = "443"
    source_addresses = ["0.0.0.0/0", "::/0"]
  }

  # MLServer gRPC (optional, for gRPC inference)
  inbound_rule {
    protocol         = "tcp"
    port_range       = "8081"
    source_addresses = ["0.0.0.0/0", "::/0"]
  }

  # Allow all outbound
  outbound_rule {
    protocol              = "tcp"
    port_range            = "1-65535"
    destination_addresses = ["0.0.0.0/0", "::/0"]
  }

  outbound_rule {
    protocol              = "udp"
    port_range            = "1-65535"
    destination_addresses = ["0.0.0.0/0", "::/0"]
  }

  outbound_rule {
    protocol              = "icmp"
    destination_addresses = ["0.0.0.0/0", "::/0"]
  }
}
