from app.database import SessionLocal, initialize_database
from app.demo_data import seed_devices


def main():
    initialize_database()
    with SessionLocal() as session:
        inserted, skipped = seed_devices(session)
    print(f"Device seed complete: inserted={inserted}, skipped={skipped}")


if __name__ == "__main__":
    main()
