# Terraform talks to K3s with the same private kubeconfig as kubectl (Lab 2).
provider "kubernetes" {
  config_path = "~/.kube/config"
}

# The Helm provider does not read KUBECONFIG, so it gets the path too.
provider "helm" {
  kubernetes = {
    config_path = "~/.kube/config"
  }
}
