"""Lab 41: put a lock on Teller's library. Run once after sign-in is switched on:  just milvus-rbac

- replaces root's factory password (root / Milvus) with a random one
- creates two service users, each with the least it needs on halcyon_docs:
    teller_reader   role teller_read    privilege group CollectionReadOnly   the gateway: search and query only
    halcyon_ingest  role halcyon_write  privilege group CollectionReadWrite  the ingest scripts: insert, upsert, delete
- writes every token ("user:password") to ~/.halcyon/milvus/<name>.token, readable only by you
Running it again is safe: the service users get fresh passwords, root keeps the saved one.
"""
import secrets
from pathlib import Path

from pymilvus import MilvusClient

from apps.gateway import vectorstore
from apps.gateway.settings import settings

TOKENS = Path.home() / ".halcyon" / "milvus"
FACTORY_PASSWORD = "Milvus"  # every new Milvus starts with root / Milvus
# user -> (role, privilege group on the collection, token file name)
SERVICES = {
    "teller_reader": ("teller_read", "CollectionReadOnly", "reader"),
    "halcyon_ingest": ("halcyon_write", "CollectionReadWrite", "ingest"),
}


def new_password() -> str:
    return secrets.token_urlsafe(24)  # 32 random characters (Milvus allows 6 to 72)


def save_token(name: str, token: str) -> Path:
    TOKENS.mkdir(parents=True, exist_ok=True)
    TOKENS.chmod(0o700)
    path = TOKENS / f"{name}.token"
    path.write_text(token, encoding="utf-8")
    path.chmod(0o600)
    return path


def root_client() -> MilvusClient:
    saved = TOKENS / "root.token"
    if saved.exists():  # Lab 48: vectorstore.connect also brings the TLS certificates when the URI is https
        return vectorstore.connect(token=saved.read_text(encoding="utf-8").strip())
    client = vectorstore.connect(token=f"root:{FACTORY_PASSWORD}")
    password = new_password()
    client.update_password(user_name="root", old_password=FACTORY_PASSWORD, new_password=password,
                           reset_connection=True)
    save_token("root", f"root:{password}")
    print("root: factory password replaced (saved in ~/.halcyon/milvus/root.token)")
    return client


def main() -> None:
    client = root_client()
    vectorstore.ensure_collection(client)  # privileges are granted on the collection, so it must exist
    for user, (role, group, name) in SERVICES.items():
        if user in client.list_users():
            client.drop_user(user_name=user)  # a fresh password every run
        password = new_password()
        client.create_user(user_name=user, password=password)
        if role not in client.list_roles():
            client.create_role(role_name=role)
        client.grant_privilege_v2(role_name=role, privilege=group, collection_name=settings.milvus_collection,
                                  db_name="default")
        client.grant_role(user_name=user, role_name=role)
        save_token(name, f"{user}:{password}")
        print(f"{user:<15} role {role:<14} {group:<20} on {settings.milvus_collection}   token: {name}.token")


if __name__ == "__main__":
    main()
