# Telemetry for Teller: metrics (Prometheus), logs (Loki, collected by Alloy) and dashboards (Grafana).
# The Grafana admin password lives only in the Kubernetes Secret "grafana-admin", never in Terraform.

resource "helm_release" "kube_prometheus_stack" {
  name       = "kube-prometheus-stack"
  repository = "https://prometheus-community.github.io/helm-charts"
  chart      = "kube-prometheus-stack"
  version    = "94.4.0"
  namespace  = kubernetes_namespace_v1.ns["observability"].metadata[0].name
  values     = [file("${path.module}/values/kube-prometheus-stack.yaml")]
  timeout    = 900
}

resource "helm_release" "loki" {
  name       = "loki"
  repository = "https://grafana-community.github.io/helm-charts"
  chart      = "loki"
  version    = "21.6.5"
  namespace  = kubernetes_namespace_v1.ns["observability"].metadata[0].name
  values     = [file("${path.module}/values/loki.yaml")]
  timeout    = 600
}

resource "helm_release" "alloy" {
  name       = "alloy"
  repository = "https://grafana.github.io/helm-charts"
  chart      = "alloy"
  version    = "1.16.0"
  namespace  = kubernetes_namespace_v1.ns["observability"].metadata[0].name
  values     = [file("${path.module}/values/alloy.yaml")]
  timeout    = 600

  depends_on = [helm_release.loki]
}
