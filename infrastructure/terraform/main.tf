terraform {
  required_version = ">= 1.8.0"
  required_providers {
    aws = {
      source  = "hashicorp/aws"
      version = "~> 5.0"
    }
    kubernetes = {
      source  = "hashicorp/kubernetes"
      version = "~> 2.29"
    }
    helm = {
      source  = "hashicorp/helm"
      version = "~> 2.13"
    }
  }
  backend "s3" {
    bucket         = "ai-trading-terraform-state"
    key            = "production/terraform.tfstate"
    region         = "us-east-1"
    encrypt        = true
    dynamodb_table = "ai-trading-terraform-locks"
  }
}

provider "aws" {
  region = var.aws_region
  default_tags {
    tags = {
      Project     = "ai-trading"
      Environment = var.environment
      ManagedBy   = "terraform"
    }
  }
}

# ── VPC ──────────────────────────────────────────────────────
module "vpc" {
  source  = "terraform-aws-modules/vpc/aws"
  version = "5.8.1"

  name = "ai-trading-vpc"
  cidr = "10.0.0.0/16"

  azs             = ["${var.aws_region}a", "${var.aws_region}b", "${var.aws_region}c"]
  private_subnets = ["10.0.1.0/24", "10.0.2.0/24", "10.0.3.0/24"]
  public_subnets  = ["10.0.101.0/24", "10.0.102.0/24", "10.0.103.0/24"]

  enable_nat_gateway   = true
  single_nat_gateway   = false  # HA NAT
  enable_vpn_gateway   = false
  enable_dns_hostnames = true
  enable_dns_support   = true
}

# ── EKS Cluster ───────────────────────────────────────────────
module "eks" {
  source  = "terraform-aws-modules/eks/aws"
  version = "20.11.1"

  cluster_name    = "ai-trading-${var.environment}"
  cluster_version = "1.30"

  vpc_id                         = module.vpc.vpc_id
  subnet_ids                     = module.vpc.private_subnets
  cluster_endpoint_public_access = true

  eks_managed_node_groups = {
    # General workloads
    general = {
      min_size     = 2
      max_size     = 10
      desired_size = 3
      instance_types = ["t3.xlarge"]
      capacity_type  = "ON_DEMAND"
      labels = { workload = "general" }
    }
    # AI/ML workloads
    ai_workers = {
      min_size     = 1
      max_size     = 5
      desired_size = 2
      instance_types = ["m5.2xlarge"]
      capacity_type  = "ON_DEMAND"
      labels = { workload = "ai" }
      taints = [{ key = "ai", value = "true", effect = "NO_SCHEDULE" }]
    }
  }
}

# ── RDS PostgreSQL ────────────────────────────────────────────
module "rds" {
  source  = "terraform-aws-modules/rds/aws"
  version = "6.6.0"

  identifier = "ai-trading-${var.environment}"

  engine            = "postgres"
  engine_version    = "15.6"
  instance_class    = "db.t3.large"
  allocated_storage = 100
  storage_encrypted = true  # Always encrypt

  db_name  = "aitrade_db"
  username = "aitrade"
  port     = "5432"

  vpc_security_group_ids = [aws_security_group.rds.id]
  db_subnet_group_name   = module.vpc.database_subnet_group

  # High availability
  multi_az = var.environment == "production" ? true : false

  # Backup
  backup_retention_period = 30
  backup_window           = "03:00-04:00"
  maintenance_window      = "Mon:04:00-Mon:05:00"

  # Deletion protection
  deletion_protection = var.environment == "production" ? true : false

  # Monitoring
  enabled_cloudwatch_logs_exports       = ["postgresql", "upgrade"]
  create_cloudwatch_log_group           = true
  performance_insights_enabled          = true
  performance_insights_retention_period = 7
}

# ── ElastiCache Redis ────────────────────────────────────────
resource "aws_elasticache_replication_group" "redis" {
  replication_group_id = "ai-trading-redis-${var.environment}"
  description          = "AI Trading Redis cluster"

  node_type             = "cache.t3.medium"
  num_cache_clusters    = var.environment == "production" ? 3 : 1
  automatic_failover_enabled = var.environment == "production" ? true : false

  at_rest_encryption_enabled = true
  transit_encryption_enabled = true

  subnet_group_name  = aws_elasticache_subnet_group.redis.name
  security_group_ids = [aws_security_group.redis.id]

  log_delivery_configuration {
    destination      = aws_cloudwatch_log_group.redis.name
    destination_type = "cloudwatch-logs"
    log_format       = "json"
    log_type         = "slow-log"
  }
}

# ── S3 for model registry ──────────────────────────────────────
resource "aws_s3_bucket" "models" {
  bucket = "ai-trading-models-${var.environment}-${data.aws_caller_identity.current.account_id}"
}

resource "aws_s3_bucket_versioning" "models" {
  bucket = aws_s3_bucket.models.id
  versioning_configuration { status = "Enabled" }
}

resource "aws_s3_bucket_server_side_encryption_configuration" "models" {
  bucket = aws_s3_bucket.models.id
  rule {
    apply_server_side_encryption_by_default {
      sse_algorithm = "aws:kms"
    }
  }
}

# ── Security Groups ───────────────────────────────────────────
resource "aws_security_group" "rds" {
  name_prefix = "ai-trading-rds-"
  vpc_id      = module.vpc.vpc_id

  ingress {
    from_port       = 5432
    to_port         = 5432
    protocol        = "tcp"
    security_groups = [module.eks.node_security_group_id]
  }
}

resource "aws_security_group" "redis" {
  name_prefix = "ai-trading-redis-"
  vpc_id      = module.vpc.vpc_id

  ingress {
    from_port       = 6379
    to_port         = 6379
    protocol        = "tcp"
    security_groups = [module.eks.node_security_group_id]
  }
}

resource "aws_elasticache_subnet_group" "redis" {
  name       = "ai-trading-redis-subnet"
  subnet_ids = module.vpc.private_subnets
}

resource "aws_cloudwatch_log_group" "redis" {
  name              = "/aws/elasticache/ai-trading-redis"
  retention_in_days = 30
}

data "aws_caller_identity" "current" {}

variable "aws_region" { default = "us-east-1" }
variable "environment" { default = "production" }
