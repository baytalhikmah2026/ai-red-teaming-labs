variable "namespaces" {
  description = "Namespaces of the Halcyon AI platform, managed by Terraform."
  type        = list(string)
  default     = ["teller", "models", "observability", "redteam", "sandbox", "security", "agents"]
}
