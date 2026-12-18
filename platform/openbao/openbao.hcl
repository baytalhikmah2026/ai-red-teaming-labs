# Lab 87: OpenBao, Halcyon's secrets vault, on halcyon-01. Copied to /etc/openbao/openbao.hcl by `just bao-init`.
# It starts sealed every time; the HSM's AES key (token "openbao", key "bao-root-key-aes") unseals it, so nobody
# types unseal keys and the vault's master key never exists outside the HSM. The PIN comes from
# /etc/openbao/openbao.env (BAO_HSM_PIN), readable only by root and OpenBao.
ui = false

plugin_directory = "/etc/openbao/plugins"

# Since OpenBao 2.7 the PKCS#11 seal is a plugin, run as its own process.
plugin "kms" "pkcs11" {
  command = "openbao-plugin-kms-pkcs11"
  args    = ["-alias=softhsm=/usr/lib/softhsm/libsofthsm2.so"]
}

seal "pkcs11" {
  lib         = "softhsm"
  token_label = "openbao"
  key_label   = "bao-root-key-aes"
  mechanism   = "CKM_AES_GCM"
}

storage "raft" {
  path    = "/opt/openbao/data"
  node_id = "halcyon-01"
}

# Only this VM talks to it (the bank's scripts); nothing in the cluster needs it yet.
listener "tcp" {
  address     = "127.0.0.1:8200"
  tls_disable = true
}

api_addr     = "http://127.0.0.1:8200"
cluster_addr = "http://127.0.0.1:8201"
