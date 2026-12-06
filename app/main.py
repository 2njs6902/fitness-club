from getpass import getpass

import psycopg

def registerMember(connection):
    name = input("Name: ").strip()
    email = input("Email: ").strip().lower()

    if not name or not email:
        print("Name and email are required.")
        return

    try:
        with connection.transaction():
            with connection.cursor() as cursor:
                cursor.execute(
                    """
                    INSERT INTO members (name, email)
                    VALUES (%s, %s)
                    RETURNING member_id;
                    """,
                    (name, email)
                )

                memberId = cursor.fetchone()[0]

        print(f"Member registered! Your ID is {memberId}.")

    except psycopg.errors.UniqueViolation:
        print("That email is already registered.")

def updateProfile(connection):
    try:
        memberId = int(input("Member ID: "))
    except ValueError:
        print("Member ID must be a number.")
        return

    name = input("New name: ").strip()
    phone = input("New phone number: ").strip()

    if not name:
        print("Name is required.")
        return

    if len(name) > 255 or len(phone) > 15:
        print("Name or phone number is too long.")
        return

    with connection.cursor() as cursor:
        cursor.execute(
            """
            UPDATE members
            SET name = %s, phone = %s
            WHERE member_id = %s
            RETURNING member_id;
            """,
            (name, phone or None, memberId)
        )

        updatedMember = cursor.fetchone()

    if updatedMember is None:
        print("No member found with that ID.")
    else:
        print("Profile updated!")

def main():
    password = getpass("PostgreSQL password: ")

    with psycopg.connect(
        host="localhost",
        port=5432,
        dbname="fitness_club",
        user="postgres",
        password=password,
        connect_timeout=5,
        autocommit=True
    ) as connection:

        while True:
            print("\nFitness Club")
            print("1. Register member")
            print("2. Update profile")
            print("0. Exit")

            choice = input("Choose an option: ").strip()

            if choice == "1":
                registerMember(connection)
            elif choice == "2":
                updateProfile(connection)
            elif choice == "0":
                break
            else:
                print("Please choose 1, 2, or 0.")


if __name__ == "__main__":
    main()