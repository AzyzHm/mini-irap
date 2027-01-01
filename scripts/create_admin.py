"""Create the first admin: python -m scripts.create_admin"""
from getpass import getpass

from fastapi import HTTPException
from pydantic import ValidationError

from backend.schemas import RegisterIn
from backend.users import create_user


def main():
    try:
        admin = RegisterIn(email=input("E-mail : ").strip(),
                           full_name=input("Nom complet : ").strip(),
                           password=getpass("Mot de passe (8 caractères minimum) : "))
        create_user(admin.email, admin.full_name, admin.password, role="admin")
    except ValidationError as error:
        raise SystemExit(f"Saisie invalide : {error}")
    except HTTPException as error:
        raise SystemExit(error.detail)
    print("Administrateur créé.")


if __name__ == "__main__":
    main()