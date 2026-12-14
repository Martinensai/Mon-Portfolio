"""Download the public dataset from the UCI Machine Learning Repository."""

from credit_scoring.data import download_dataset


def main() -> None:
    path = download_dataset()
    print(f"Jeu de données UCI enregistré dans {path}.")


if __name__ == "__main__":
    main()
