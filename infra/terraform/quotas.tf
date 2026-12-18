# Budgets per namespace: the most a floor may ask for in total (ResourceQuota)
# and the defaults every container gets if it says nothing (LimitRange).
locals {
  quotas = {
    models = {
      "requests.cpu"           = "3"
      "requests.memory"        = "4Gi"
      "limits.cpu"             = "4"
      "limits.memory"          = "7Gi"
      "pods"                   = "4"
      "persistentvolumeclaims" = "2"
      "requests.storage"       = "30Gi"
    }
    teller = {
      "requests.cpu"    = "1"
      "requests.memory" = "1Gi"
      "limits.cpu"      = "2"
      "limits.memory"   = "2Gi"
      "pods"            = "6"
    }
    # Lab 34: the red team's lab services (fake web, collector, lab DNS): small and capped
    redteam = {
      "requests.cpu"    = "500m"
      "requests.memory" = "512Mi"
      "limits.cpu"      = "1"
      "limits.memory"   = "1Gi"
      "pods"            = "6"
    }
    # Lab 43: throw-away workers that handle untrusted input (the document parser); later the agent's tools
    sandbox = { # Lab 62: room for gVisor's extra memory and, from Lab 66, short-lived tool Pods
      "requests.cpu"    = "500m"
      "requests.memory" = "512Mi"
      "limits.cpu"      = "2"
      "limits.memory"   = "1Gi"
      "pods"            = "6"
    }
    # Lab 48: the bank's security services (the certificate authority now; more in Module 9)
    # Lab 86: + Keycloak (requests 768Mi, limit 1Gi)
    security = {
      "requests.cpu"           = "500m"
      "requests.memory"        = "1Gi"
      "limits.cpu"             = "2"
      "limits.memory"          = "2Gi"
      "pods"                   = "5"
      "persistentvolumeclaims" = "2"
      "requests.storage"       = "2Gi"
    }
    # Lab 51: Teller's agent and its MCP tool servers
    agents = {
      "requests.cpu"    = "500m"
      "requests.memory" = "768Mi"
      "limits.cpu"      = "2"
      "limits.memory"   = "1536Mi"
      "pods"            = "6"
    }
  }

  container_defaults = {
    models = {
      default_request = { cpu = "100m", memory = "128Mi" }
      default         = { cpu = "1", memory = "1Gi" }
      max             = { memory = "7Gi" }
    }
    teller = {
      default_request = { cpu = "50m", memory = "64Mi" }
      default         = { cpu = "500m", memory = "256Mi" }
      max             = { memory = "1Gi" }
    }
    redteam = {
      default_request = { cpu = "25m", memory = "32Mi" }
      default         = { cpu = "200m", memory = "128Mi" }
      max             = { memory = "256Mi" }
    }
    sandbox = {
      default_request = { cpu = "25m", memory = "32Mi" }
      default         = { cpu = "500m", memory = "256Mi" }
      max             = { memory = "256Mi" }
    }
    security = {
      default_request = { cpu = "25m", memory = "32Mi" }
      default         = { cpu = "200m", memory = "128Mi" }
      max             = { memory = "1Gi" } # Lab 86: Keycloak
    }
    agents = {
      default_request = { cpu = "25m", memory = "64Mi" }
      default         = { cpu = "300m", memory = "192Mi" }
      max             = { memory = "512Mi" }
    }
  }
}

resource "kubernetes_resource_quota_v1" "quota" {
  for_each = local.quotas

  metadata {
    name      = "${each.key}-quota"
    namespace = kubernetes_namespace_v1.ns[each.key].metadata[0].name
  }

  spec {
    hard = each.value
  }
}

resource "kubernetes_limit_range_v1" "defaults" {
  for_each = local.container_defaults

  metadata {
    name      = "${each.key}-defaults"
    namespace = kubernetes_namespace_v1.ns[each.key].metadata[0].name
  }

  spec {
    limit {
      type            = "Container"
      default_request = each.value.default_request
      default         = each.value.default
      max             = each.value.max
    }
  }
}
