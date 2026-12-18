# Lab 96: Falco runtime security (eBPF), only while it's needed: just falco-up / just falco-down.
# Any other `terraform apply` leaves it off (the default), which keeps its memory free for the rest of the course.
variable "falco_enabled" {
  description = "Run Falco (Lab 96)."
  type        = bool
  default     = false
}

resource "helm_release" "falco" {
  count            = var.falco_enabled ? 1 : 0
  name             = "falco"
  repository       = "https://falcosecurity.github.io/charts"
  chart            = "falco"
  version          = "9.2.2"
  namespace        = "falco"
  create_namespace = true
  values = [
    file("${path.module}/values/falco.yaml"),
    yamlencode({ customRules = { "halcyon_rules.yaml" = file("${path.module}/../../observability/falco/halcyon_rules.yaml") } }),
  ]
  timeout = 600
}
