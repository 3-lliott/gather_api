
import argparse

from sqlalchemy.orm import Session

from gather_api.auth import hash_password
from gather_api.database import SessionLocal
from gather_api.models import User, Person, Ministry, MinistryMember


def seed_database():
    db: Session = SessionLocal()

    try:
        # Check whether the database already contains data.
        if (
            db.query(User).first()
            or db.query(Person).first()
            or db.query(Ministry).first()
        ):
            print("Error: Database already contains data. Seeding cancelled.")
            return

        # Create the admin user.
        admin = User(
            email="admin@gather.local",
            hashed_password=hash_password("AdminPassword123"),
            role="admin",
            is_active=True,
        )

        # Create the ministry leader.
        leader = User(
            email="leader@gather.local",
            hashed_password=hash_password("LeaderPassword123"),
            role="ministry_leader",
            is_active=True,
        )

        db.add_all([admin, leader])
        db.flush()

        # Create two ministries assigned to the leader.
        choir = Ministry(
            name="Choir",
            description="Church choir ministry",
            leader_user_id=leader.id,
        )

        ushers = Ministry(
            name="Ushers",
            description="Church ushering ministry",
            leader_user_id=leader.id,
        )

        db.add_all([choir, ushers])
        db.flush()

        # Create eight people.
        people_data = [
            ("John Ade", "+2348012345001"),
            ("Mary James", "+2348012345002"),
            ("David Samuel", "+2348012345003"),
            ("Grace Peter", "+2348012345004"),
            ("Daniel Paul", "+2348012345005"),
            ("Sarah Moses", "+2348012345006"),
            ("Michael Joseph", "+2348012345007"),
            ("Esther Daniel", "+2348012345008"),
        ]

        people = [
            Person(
                name=name,
                phone_e164=phone,
                status="active",
            )
            for name, phone in people_data
        ]

        db.add_all(people)
        db.flush()

        # Assign four people to the Choir.
        choir_members = [
            MinistryMember(
                ministry_id=choir.id,
                person_id=person.id,
                ministry_role=role,
                is_active=True,
            )
            for person, role in zip(
                people[:4],
                ["Soprano", "Alto", "Tenor", "Bass"],
            )
        ]

        # Assign the other four people to the Ushers.
        usher_members = [
            MinistryMember(
                ministry_id=ushers.id,
                person_id=person.id,
                ministry_role="Usher",
                is_active=True,
            )
            for person in people[4:]
        ]

        db.add_all(choir_members + usher_members)

        # Save everything to the database.
        db.commit()

        print("Database seeded successfully!")
        print("Created:")
        print("- 1 admin user")
        print("- 1 ministry leader")
        print("- 2 ministries")
        print("- 8 people")
        print("- 8 ministry memberships")

        print("\nDemo login credentials:")
        print("Admin: admin@gather.local / AdminPassword123")
        print("Leader: leader@gather.local / LeaderPassword123")

    except Exception:
        db.rollback()
        raise

    finally:
        db.close()


def main():
    parser = argparse.ArgumentParser(
        prog="gather",
        description="Gather API command-line tool",
    )

    subparsers = parser.add_subparsers(
        dest="command",
        required=True,
    )

    subparsers.add_parser(
        "seed",
        help="Populate the database with demo data",
    )

    args = parser.parse_args()

    if args.command == "seed":
        seed_database()


if __name__ == "__main__":
    main()
