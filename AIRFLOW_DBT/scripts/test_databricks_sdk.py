import os
from dotenv import load_dotenv
from databricks.sdk import WorkspaceClient

load_dotenv()

def verify_databricks_connection():
    print("Tentative de connexion à Databricks via databricks-sdk...")

    host = os.getenv("DATABRICKS_HOST")
    token = os.getenv("DATABRICKS_TOKEN")

    if not host or not token:
        print("[ERREUR] DATABRICKS_HOST ou DATABRICKS_TOKEN non défini dans le fichier .env !")
        return

    w = WorkspaceClient(host=host, token=token)

    try:
        current_user = w.current_user.me()
        print(f"[SUCCÈS] Connecté à Databricks en tant que : {current_user.user_name}")

        print("\nRecherche des clusters disponibles :")
        clusters = list(w.clusters.list())
        if not clusters:
            print("Aucun cluster actif trouvé.")
        else:
            for c in clusters:
                print(f"- Cluster: {c.cluster_name} (ID: {c.cluster_id}, État: {c.state})")
    except Exception as e:
        print(f"[ERREUR] Échec de la connexion : {e}")

if __name__ == "__main__":
    verify_databricks_connection()
