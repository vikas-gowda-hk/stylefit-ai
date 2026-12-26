"""Command line tools: `python -m app.cli <command>`."""

from __future__ import annotations

import argparse
import getpass
import sys

from pydantic import ValidationError
from sqlalchemy import exists, select

from app.core.config import get_settings
from app.core.database import get_session_factory
from app.core.security import hash_password, utcnow
from app.models import User, UserProfile, UserRole
from app.schemas.user import RegisterIn
from app.seed.seeder import seed_catalogue
from app.services.auth import find_by_email
from app.services.tryon import close_stale_sessions, purge_expired


def seed(_: argparse.Namespace) -> None:
    with get_session_factory()() as db:
        created = seed_catalogue(db)
        has_admin = db.scalar(select(exists().where(User.role == UserRole.ADMIN)))
    print("Seed complete: " + ", ".join(f"{count} new {name}" for name, count in created.items()))
    settings = get_settings()
    if settings.admin_email and settings.admin_password.get_secret_value():
        save_admin(settings.admin_email, settings.admin_password.get_secret_value(), "Store Admin")
    elif not has_admin:
        print(
            "No admin created. Set ADMIN_EMAIL and ADMIN_PASSWORD, or run: python -m app.cli create-admin you@example.com"
        )


def save_admin(email: str, password: str, name: str) -> None:
    try:
        data = RegisterIn(full_name=name, email=email, password=password, confirm_password=password)
    except ValidationError as exc:
        sys.exit("\n".join(f"{'.'.join(map(str, e['loc'])) or 'input'}: {e['msg']}" for e in exc.errors()))
    with get_session_factory()() as db:
        user = find_by_email(db, data.email)
        if user is None:
            db.add(
                User(
                    email=data.email,
                    full_name=name,
                    password_hash=hash_password(password),
                    role=UserRole.ADMIN,
                    email_verified_at=utcnow(),
                    profile=UserProfile(),
                )
            )
            print(f"Created admin {data.email}")
        else:
            # An existing password is never replaced here, so re-running the seed cannot reset it.
            user.role = UserRole.ADMIN
            print(f"{data.email} already exists and is an admin. Its password was not changed.")
        db.commit()


def create_admin(args: argparse.Namespace) -> None:
    password = get_settings().admin_password.get_secret_value() or getpass.getpass(
        "Password (8+ characters, a letter and a number): "
    )
    save_admin(args.email, password, args.name)


def purge(_: argparse.Namespace) -> None:
    with get_session_factory()() as db:
        print(f"Closed {close_stale_sessions(db)} interrupted try-ons, deleted {purge_expired(db)} expired try-ons")


def main() -> None:
    parser = argparse.ArgumentParser(prog="python -m app.cli")
    commands = parser.add_subparsers(required=True)
    commands.add_parser(
        "seed", help="load the sample catalogue, plus an admin from ADMIN_EMAIL and ADMIN_PASSWORD"
    ).set_defaults(run=seed)
    admin = commands.add_parser("create-admin", help="create an admin or promote an existing user")
    admin.add_argument("email")
    admin.add_argument("--name", default="Store Admin")
    admin.set_defaults(run=create_admin)
    commands.add_parser("purge-expired", help="apply the photo retention policy now").set_defaults(run=purge)
    args = parser.parse_args()
    args.run(args)


if __name__ == "__main__":
    main()
