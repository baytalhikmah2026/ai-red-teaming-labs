resource "kubernetes_namespace_v1" "ns" {
  for_each = toset(var.namespaces)

  metadata {
    name = each.key
    labels = {
      "app.kubernetes.io/part-of" = "halcyon-ai"
    }
  }
}
