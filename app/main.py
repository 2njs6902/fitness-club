from getpass import getpass
from datetime import date, datetime
from decimal import Decimal, InvalidOperation
from hashlib import pbkdf2_hmac
from hmac import compare_digest
from secrets import token_bytes
import sys

import psycopg

# Trainer

def setAvailability(connection, trainerId):
    try:
        startTime = datetime.strptime(
            input("Start (YYYY-MM-DD HH:MM): ").strip(),
            "%Y-%m-%d %H:%M"
        )
        endTime = datetime.strptime(
            input("End   (YYYY-MM-DD HH:MM): ").strip(),
            "%Y-%m-%d %H:%M"
        )
    except ValueError:
        print("Enter a date and time like 2027-01-15 09:00.")
        return

    if endTime <= startTime:
        print("The end must be after the start.")
        return

    overlap = connection.execute(
        """
        SELECT 1
        FROM trainerAvailability
        WHERE trainer_id = %s
          AND start_time < %s
          AND end_time > %s
        LIMIT 1;
        """,
        (trainerId, endTime, startTime)
    ).fetchone()

    if overlap:
        print("That overlaps an existing availability window.")
        return

    connection.execute(
        """
        INSERT INTO trainerAvailability (trainer_id, start_time, end_time)
        VALUES (%s, %s, %s);
        """,
        (trainerId, startTime, endTime)
    )

    print("Availability saved.")

def viewTrainerSchedule(connection, trainerId):
    classes = connection.execute(
        """
        SELECT class_name, room_name, start_time, end_time
        FROM class_schedule
        WHERE trainer_id = %s
        ORDER BY start_time, class_id;
        """,
        (trainerId,)
    ).fetchall()

    if not classes:
        print("No classes assigned to this trainer.")
        return

    for name, room, startTime, endTime in classes:
        print(
            f"{name} | {room} | "
            f"{startTime:%Y-%m-%d %H:%M} to {endTime:%Y-%m-%d %H:%M}"
        )

#Admin

def createClass(connection):
    name = input("Class name: ").strip()
    if not name or len(name) > 255:
        print("Enter a class name between 1 and 255 characters.")
        return

    try:
        trainerId = int(input("Trainer ID: "))
        roomId = int(input("Room ID: "))
        capacity = int(input("Class capacity: "))
        startTime = datetime.strptime(input("Start (YYYY-MM-DD HH:MM): "), "%Y-%m-%d %H:%M")
        endTime = datetime.strptime(input("End   (YYYY-MM-DD HH:MM): "), "%Y-%m-%d %H:%M")
    except ValueError:
        print("Enter whole numbers for IDs and capacity, and valid dates and times.")
        return

    if capacity <= 0 or endTime <= startTime:
        print("Capacity must be positive and the end must be after the start.")
        return

    available = connection.execute(
        """
        SELECT 1 FROM trainerAvailability
        WHERE trainer_id = %s AND start_time <= %s AND end_time >= %s
        LIMIT 1;
        """,
        (trainerId, startTime, endTime)
    ).fetchone()

    if not available:
        print("That trainer has no availability covering the full class.")
        return

    conflict = connection.execute(
        """
        SELECT 1 FROM fitnessClasses
        WHERE trainer_id = %s AND start_time < %s AND end_time > %s
        LIMIT 1;
        """,
        (trainerId, endTime, startTime)
    ).fetchone()

    if conflict:
        print("That trainer already has a class at that time.")
        return

    error = roomBookingError(connection, roomId, startTime, endTime, capacity)
    if error:
        print(error)
        return

    classId = connection.execute(
        """
        INSERT INTO fitnessClasses
            (trainer_id, room_id, name, start_time, end_time, capacity)
        VALUES (%s, %s, %s, %s, %s, %s)
        RETURNING class_id;
        """,
        (trainerId, roomId, name, startTime, endTime, capacity)
    ).fetchone()[0]

    print(f"Class created. Class ID: {classId}")

def roomBookingError(connection, roomId, startTime, endTime, capacity, classId=0):
    room = connection.execute(
        "SELECT capacity FROM rooms WHERE room_id = %s;",
        (roomId,)
    ).fetchone()

    if room is None:
        return "Room not found."

    if capacity > room[0]:
        return "The room is too small for this class."

    conflict = connection.execute(
        """
        SELECT 1
        FROM fitnessClasses
        WHERE room_id = %s
          AND start_time < %s
          AND end_time > %s
          AND class_id <> %s
        LIMIT 1;
        """,
        (roomId, endTime, startTime, classId)
    ).fetchone()

    if conflict:
        return "That room is already booked at that time."

    return None

def changeClassRoom(connection):
    try:
        classId = int(input("Class ID: "))
        roomId = int(input("New room ID: "))
    except ValueError:
        print("Enter a number for each ID.")
        return

    selectedClass = connection.execute(
        """
        SELECT start_time, end_time, capacity
        FROM fitnessClasses
        WHERE class_id = %s;
        """,
        (classId,)
    ).fetchone()

    if selectedClass is None:
        print("Class not found.")
        return

    startTime, endTime, capacity = selectedClass
    error = roomBookingError(connection, roomId, startTime, endTime, capacity, classId)

    if error:
        print(error)
        return

    connection.execute(
        "UPDATE fitnessClasses SET room_id = %s WHERE class_id = %s;",
        (roomId, classId)
    )

    print("Class room updated.")

def addAccount(connection):
    username = input("New username: ").strip().lower()
    role = input("Role (member/trainer/admin): ").strip().lower()

    if not username or role not in ("member", "trainer", "admin"):
        print("Enter a username and a valid role.")
        return

    memberId = None
    trainerId = None

    try:
        if role == "member":
            memberId = int(input("Existing member ID: "))
        elif role == "trainer":
            trainerId = int(input("Existing trainer ID: "))
    except ValueError:
        print("Enter a numeric ID.")
        return

    password = getpass("New app password: ")
    if not password or password != getpass("Confirm app password: "):
        print("Enter a password and confirm it.")
        return

    salt = token_bytes(16)
    try:
        connection.execute(
            """
            INSERT INTO app_accounts
                (username, password_salt, password_hash, role, member_id, trainer_id)
            VALUES (%s, %s, %s, %s, %s, %s);
            """,
            (username, salt, hashPassword(password, salt), role, memberId, trainerId)
        )
    except psycopg.errors.UniqueViolation:
        print("That username or linked profile already has an account.")
        return
    except psycopg.errors.ForeignKeyViolation:
        print("That member or trainer ID does not exist.")
        return

    print("Account created.")


# Member

def registerMember(connection):
    name = input("Name: ").strip()
    email = input("Email: ").strip().lower()

    if not name or not email:
        print("Name and email are required.")
        return

    if len(name) > 255 or len(email) > 255:
        print("Name and email must be at most 255 characters.")
        return

    try:
        memberId = connection.execute(
            """
            INSERT INTO members (name, email)
            VALUES (%s, %s)
            RETURNING member_id;
            """,
            (name, email)
        ).fetchone()[0]
    except psycopg.errors.UniqueViolation:
        print("That email is already registered.")
        return

    print(f"Member registered! Your ID is {memberId}.")

def updateProfile(connection, memberId):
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

def createGoal(connection, memberId):
    with connection.cursor() as cursor:
        cursor.execute(
            "SELECT member_id FROM members WHERE member_id = %s;",
            (memberId,)
        )

        if cursor.fetchone() is None:
            print("Member not found.")
            return

    goalType = input(
        "Goal type, including units (e.g. Weight (kg)): "
    ).strip()

    if not goalType:
        print("Goal type is required.")
        return

    try:
        targetValue = Decimal(input("Target value: ").strip())

        if not targetValue.is_finite() or targetValue <= 0:
            print("Target must be a positive number.")
            return

        targetDate = date.fromisoformat(
            input("Target date (YYYY-MM-DD): ").strip()
        )
    except (InvalidOperation, ValueError):
        print("Enter a valid number and date in YYYY-MM-DD format.")
        return

    if targetDate < date.today():
        print("Target date cannot be in the past.")
        return

    with connection.cursor() as cursor:
        cursor.execute(
            """
            INSERT INTO fitnessGoals
                (member_id, goal_type, target_value, target_date, status)
            VALUES (%s, %s, %s, %s, %s)
            RETURNING goal_id;
            """,
            (memberId, goalType, targetValue, targetDate, "active")
        )

        goalId = cursor.fetchone()[0]

    print(f"Goal created! Goal ID: {goalId}")

def editGoalTarget(connection, memberId):
    with connection.cursor() as cursor:
        cursor.execute(
            """
            SELECT goal_id, goal_type, target_value, target_date
            FROM fitnessGoals
            WHERE member_id = %s
            ORDER BY goal_id;
            """,
            (memberId,)
        )

        goals = cursor.fetchall()

    if not goals:
        print("No goals found for that member.")
        return

    for goalId, goalType, targetValue, targetDate in goals:
        print(
            f"Goal {goalId}: {goalType} | "
            f"Target: {targetValue} | Due: {targetDate}"
        )

    try:
        goalId = int(input("Goal ID to edit: "))

        if goalId not in [goal[0] for goal in goals]:
            print("That goal does not belong to this member.")
            return

        targetValue = Decimal(input("New target value: ").strip())

        if not targetValue.is_finite() or targetValue <= 0:
            print("Target must be a positive number.")
            return

        targetDate = date.fromisoformat(
            input("New target date (YYYY-MM-DD): ").strip()
        )
    except (InvalidOperation, ValueError):
        print("Enter a valid ID, number, and date.")
        return

    if targetDate < date.today():
        print("Target date cannot be in the past.")
        return

    with connection.cursor() as cursor:
        cursor.execute(
            """
            UPDATE fitnessGoals
            SET target_value = %s, target_date = %s
            WHERE goal_id = %s AND member_id = %s
            RETURNING goal_id;
            """,
            (targetValue, targetDate, goalId, memberId)
        )

        if cursor.fetchone() is None:
            print("Goal no longer exists.")
        else:
            print("Goal target updated!")

def updateGoal(connection, memberId):
    with connection.cursor() as cursor:
        cursor.execute(
            """
            SELECT goal_id, goal_type, target_value, target_date, status
            FROM fitnessGoals
            WHERE member_id = %s
            ORDER BY goal_id;
            """,
            (memberId,)
        )

        goals = cursor.fetchall()

    if not goals:
        print("No goals found for that member.")
        return

    for goalId, goalType, targetValue, targetDate, status in goals:
        print(
            f"Goal {goalId}: {goalType} | "
            f"Target: {targetValue} | Due: {targetDate} | {status}"
        )

    try:
        goalId = int(input("Goal ID to update: "))
    except ValueError:
        print("Goal ID must be a number.")
        return

    status = input("New status (active/completed/cancelled): ").strip().lower()

    if status not in ("active", "completed", "cancelled"):
        print("Please enter active, completed, or cancelled.")
        return

    with connection.cursor() as cursor:
        cursor.execute(
            """
            UPDATE fitnessGoals
            SET status = %s
            WHERE goal_id = %s AND member_id = %s
            RETURNING goal_id;
            """,
            (status, goalId, memberId)
        )

        updatedGoal = cursor.fetchone()

    if updatedGoal is None:
        print("That goal does not belong to this member.")
    else:
        print("Goal status updated!")

def healthHistory(connection, memberId):
    with connection.cursor() as cursor:
        cursor.execute(
            "SELECT name FROM members WHERE member_id = %s;",
            (memberId,)
        )
        member = cursor.fetchone()

    if member is None:
        print("Member not found.")
        return

    while True:
        print(f"\nHealth history — {member[0]}")
        print("1. Add measurements")
        print("2. View history")
        print("0. Back")

        choice = input("Choose an option: ").strip()

        if choice == "0":
            return

        elif choice == "1":
            try:
                weight = Decimal(input("Weight (kg): ").strip())
                height = Decimal(input("Height (cm): ").strip())
                heartRate = int(input("Resting heart rate (bpm): "))

                if (
                    not weight.is_finite()
                    or not height.is_finite()
                    or weight <= 0
                    or height <= 0
                    or heartRate <= 0
                ):
                    print("All measurements must be positive numbers.")
                    continue

            except (InvalidOperation, ValueError):
                print("Enter numbers; heart rate must be a whole number.")
                continue

            with connection.cursor() as cursor:
                cursor.execute(
                    """
                    INSERT INTO healthMetrics
                        (member_id, weight_kg, height_cm, heart_rate)
                    VALUES (%s, %s, %s, %s)
                    RETURNING record_date;
                    """,
                    (memberId, weight, height, heartRate)
                )
                recordedAt = cursor.fetchone()[0]

            print(f"Measurements saved at {recordedAt}.")

        elif choice == "2":
            with connection.cursor() as cursor:
                cursor.execute(
                    """
                    SELECT record_date, weight_kg, height_cm, heart_rate
                    FROM healthMetrics
                    WHERE member_id = %s
                    ORDER BY record_date DESC, metric_id DESC;
                    """,
                    (memberId,)
                )
                measurements = cursor.fetchall()

            if not measurements:
                print("No measurements recorded yet.")
                continue

            for recordedAt, weight, height, heartRate in measurements:
                print(
                    f"{recordedAt:%Y-%m-%d %H:%M:%S} | "
                    f"Weight: {weight} kg | Height: {height} cm | "
                    f"Heart rate: {heartRate} bpm"
                )

        else:
            print("Please choose 1, 2, or 0.")

def registerForClass(connection, memberId):
    with connection.cursor() as cursor:
        cursor.execute(
            """
            SELECT class_id, class_name, start_time, spots_left
            FROM class_schedule
            WHERE start_time > LOCALTIMESTAMP
            ORDER BY start_time, class_id;
            """
        )
        classes = cursor.fetchall()

    if not classes:
        print("No upcoming classes.")
        return

    for classId, name, startTime, spotsLeft in classes:
        print(f"{classId}. {name} | {startTime} | {spotsLeft} spots left")

    try:
        classId = int(input("Class ID: "))
    except ValueError:
        print("Enter a numeric class ID.")
        return

    with connection.cursor() as cursor:
        cursor.execute(
            """
            SELECT start_time, end_time
            FROM fitnessClasses
            WHERE class_id = %s AND start_time > LOCALTIMESTAMP
            """,
            (classId,)
        )
        selectedClass = cursor.fetchone()
        if selectedClass is None:
            print("That class is unavailable or has already started.")
            return

        startTime, endTime = selectedClass

        cursor.execute(
            """
            SELECT spots_left FROM class_schedule WHERE class_id = %s;
            """,
            (classId,)
        )
        if cursor.fetchone()[0] <= 0:
            print("That class is full.")
            return

        cursor.execute(
            """
            SELECT fc.class_id
            FROM classRegistrations AS cr
            JOIN fitnessClasses AS fc ON fc.class_id = cr.class_id
            WHERE cr.member_id = %s
              AND fc.start_time < %s
              AND fc.end_time > %s;
            """,
            (memberId, endTime, startTime)
        )
        conflicts = cursor.fetchall()

        if (classId,) in conflicts:
            print("You are already registered for that class.")
            return

        if conflicts:
            print("You already have a class at that time.")
            return

        cursor.execute(
            """
            INSERT INTO classRegistrations (class_id, member_id)
            VALUES (%s, %s);
            """,
            (classId, memberId)
        )

    print("Class registration successful!")




def hashPassword(password, salt):
    return pbkdf2_hmac("sha256", password.encode("utf-8"), salt, 600_000)

def trainerMenu(connection, trainerId):
    trainer = connection.execute(
        "SELECT name FROM trainers WHERE trainer_id = %s;",
        (trainerId,)
    ).fetchone()

    if trainer is None:
        print("Trainer not found.")
        return

    while True:
        print(f"\nTrainer menu — {trainer[0]}")
        print("1. Add availability")
        print("2. View assigned classes")
        print("0. Back")

        choice = input("Choose an option: ").strip()
        if choice == "1":
            setAvailability(connection, trainerId)
        elif choice == "2":
            viewTrainerSchedule(connection, trainerId)
        elif choice == "0":
            return
        else:
            print("Choose 1, 2, or 0.")

def memberMenu(connection, memberId):
    while True:
        print("\nMember menu")
        print("1. Update profile")
        print("2. Update goal status")
        print("3. Create fitness goal")
        print("4. Edit goal target")
        print("5. Health measurements and history")
        print("6. Register for a class")
        print("0. Sign out")

        choice = input("Choose an option: ").strip()
        if choice == "1":
            updateProfile(connection, memberId)
        elif choice == "2":
            updateGoal(connection, memberId)
        elif choice == "3":
            createGoal(connection, memberId)
        elif choice == "4":
            editGoalTarget(connection, memberId)
        elif choice == "5":
            healthHistory(connection, memberId)
        elif choice == "6":
            registerForClass(connection, memberId)
        elif choice == "0":
            return
        else:
            print("Choose an option from 0 to 6.")

def adminMenu(connection):
    while True:
        print("\nAdmin menu")
        print("1. Create class")
        print("2. Change class room")
        print("0. Back")

        choice = input("Choose an option: ").strip()

        if choice == "1":
            createClass(connection)
        elif choice == "2":
            changeClassRoom(connection)
        elif choice == "0":
            return
        else:
            print("Choose 1, 2, or 0.")

def signIn(connection):
    username = input("Username: ").strip().lower()
    password = getpass("App password: ")

    account = connection.execute(
        """
        SELECT password_salt, password_hash, role, member_id, trainer_id
        FROM app_accounts
        WHERE username = %s;
        """,
        (username,)
    ).fetchone()

    if account is None:
        print("Invalid username or password.")
        return

    salt, savedHash, role, memberId, trainerId = account
    if not compare_digest(hashPassword(password, salt), savedHash):
        print("Invalid username or password.")
        return

    if role == "member":
        memberMenu(connection, memberId)
    elif role == "trainer":
        trainerMenu(connection, trainerId)
    elif role == "admin":
        adminMenu(connection)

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
        if sys.argv[1:] == ["--add-account"]:
            addAccount(connection)
            return

        while True:
            print("\nFitness Club")
            print("1. Sign in")
            print("2. Register member")
            print("0. Exit")

            choice = input("Choose an option: ").strip()
            if choice == "1":
                signIn(connection)
            elif choice == "2":
                registerMember(connection)
            elif choice == "0":
                return
            else:
                print("Choose 1, 2, or 0.")


if __name__ == "__main__":
    main()