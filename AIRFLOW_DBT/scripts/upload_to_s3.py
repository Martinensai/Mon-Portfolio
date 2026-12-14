import os
import glob
import boto3
from dotenv import load_dotenv

load_dotenv()

AWS_ACCESS_KEY_ID = os.getenv("AWS_ACCESS_KEY_ID")
AWS_SECRET_ACCESS_KEY = os.getenv("AWS_SECRET_ACCESS_KEY")
AWS_REGION = os.getenv("AWS_DEFAULT_REGION", "eu-west-3")
S3_BUCKET_NAME = os.getenv("AWS_S3_BUCKET_NAME")

def get_s3_client():
    if not S3_BUCKET_NAME:
        raise ValueError("[ERREUR] AWS_S3_BUCKET_NAME n'est pas configuré dans le fichier .env")
    return boto3.client(
        "s3",
        aws_access_key_id=AWS_ACCESS_KEY_ID,
        aws_secret_access_key=AWS_SECRET_ACCESS_KEY,
        region_name=AWS_REGION
    )

def upload_csv_to_s3(prefix: str = "landing"):
    """
    Téléverse les fichiers CSV du dossier local /data vers le bucket AWS S3 réel.
    Exemple de destination : s3://mon-bucket/landing/orders/orders_batch_1.csv
    """
    s3_client = get_s3_client()
    data_dir = os.path.join(os.path.dirname(__file__), "..", "data")
    csv_files = glob.glob(os.path.join(data_dir, "*.csv"))

    if not csv_files:
        print("[INFO] Aucun fichier CSV trouvé dans le dossier data/")
        return

    print(f"--- Démarrage de l'envoi vers AWS S3 (Bucket: {S3_BUCKET_NAME}) ---")
    for file_path in csv_files:
        file_name = os.path.basename(file_path)

        # Organisation par sous-dossier selon le type de fichier
        if "customer" in file_name:
            subfolder = "customers"
        elif "order" in file_name:
            subfolder = "orders"
        elif "payment" in file_name:
            subfolder = "payments"
        else:
            subfolder = "misc"

        s3_key = f"{prefix}/{subfolder}/{file_name}"
        print(f"Téléversement de {file_name} vers s3://{S3_BUCKET_NAME}/{s3_key}...")

        s3_client.upload_file(file_path, S3_BUCKET_NAME, s3_key)
        print(f"[SUCCÈS] s3://{S3_BUCKET_NAME}/{s3_key}")

if __name__ == "__main__":
    upload_csv_to_s3()
