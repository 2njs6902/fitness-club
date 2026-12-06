INSERT INTO members (name, email, date_of_birth, gender, phone)
VALUES
    ('Alex Chen', 'alex@example.com', '2002-04-12', 'Male', '6135550101'),
    ('Sara Ali', 'sara@example.com', '2001-08-23', 'Female', '6135550102'),
    ('Jordan Lee', 'jordan@example.com', '2003-01-17', 'Other', '6135550103');

INSERT INTO trainers (name, email)
VALUES
    ('Morgan Smith', 'morgan@example.com'),
    ('Taylor Brown', 'taylor@example.com'),
    ('Casey Wilson', 'casey@example.com');

INSERT INTO rooms (name, capacity)
VALUES
    ('Studio A', 20),
    ('Studio B', 15),
    ('Training Room', 5);

INSERT INTO fitnessGoals
    (member_id, goal_type, target_value, target_date, status)
VALUES
    (1, 'Weight (kg)', 75, '2027-03-01', 'active'),
    (2, 'Weight (kg)', 60, '2027-03-01', 'active'),
    (3, 'Resting heart rate (bpm)', 65, '2027-03-01', 'active');

INSERT INTO healthMetrics
    (member_id, record_date, weight_kg, height_cm, heart_rate)
VALUES
    (1, '2026-11-01 08:00:00', 82, 178, 76),
    (1, '2026-11-04 08:00:00', 81.5, 178, 74),
    (2, '2026-11-04 09:00:00', 65, 165, 72),
    (3, '2026-11-04 10:00:00', 78, 180, 80);

INSERT INTO trainerAvailability
    (trainer_id, start_time, end_time)
VALUES
    (1, '2026-12-07 09:00:00', '2026-12-07 12:00:00'),
    (2, '2026-12-07 12:00:00', '2026-12-07 15:00:00'),
    (3, '2026-12-07 15:00:00', '2026-12-07 18:00:00');

INSERT INTO fitnessClasses
    (trainer_id, room_id, name, start_time, end_time, capacity)
VALUES
    (1, 1, 'Morning Yoga',
     '2026-12-07 09:00:00', '2026-12-07 10:00:00', 15),

    (2, 2, 'Core Fitness',
     '2026-12-07 12:00:00', '2026-12-07 13:00:00', 10),

    (3, 3, 'Strength Basics',
     '2026-12-07 15:00:00', '2026-12-07 16:00:00', 5);

INSERT INTO classRegistrations (class_id, member_id)
VALUES
    (1, 1),
    (1, 2),
    (2, 3);