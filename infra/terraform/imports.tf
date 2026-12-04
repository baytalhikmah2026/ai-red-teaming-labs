# The namespaces were created by hand in Lab 2.
# These blocks adopt them into Terraform state instead of creating them again.
import {
  to = kubernetes_namespace_v1.ns["teller"]
  id = "teller"
}

import {
  to = kubernetes_namespace_v1.ns["models"]
  id = "models"
}
