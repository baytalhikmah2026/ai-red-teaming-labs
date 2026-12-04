# Terraform talks to K3s with the same private kubeconfig as kubectl (Lab 2).
provider "kubernetes" {
  config_path = "~/.kube/config"
}
