# Fitness Club Management System

A Python terminal app for a fitness club. It uses PostgreSQL for member profiles, fitness goals, health records, class registrations, trainer availability, and room bookings.

## Set up the database

1. Open pgAdmin and create a PostgreSQL database named `fitness_club`.
2. Open Query Tool for that database. Run [sql/DDL.sql](sql/DDL.sql) to create the tables, view, trigger, and index.
3. Run [sql/DML.sql](sql/DML.sql) once to load the sample data into the new database. The sample rows refer to the IDs generated when the tables are first populated.

## Set up Python

From the project folder in PowerShell, run these commands with Python 3 installed:

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install "psycopg[binary]"
```

The app connects to PostgreSQL on `localhost:5432` as `postgres`. If your server uses a different host, port, or username, update the connection settings in [app/main.py](app/main.py).

## Create demo accounts

Run this command once per account:

```powershell
.\.venv\Scripts\python.exe app\main.py --add-account
```

Enter your PostgreSQL password first. Then choose a username, a role, and a separate app password. On a fresh database loaded with the sample data, you can use these accounts:

| Username | Role | Linked record |
| --- | --- | --- |
| `alex` | `member` | Member ID `1` |
| `morgan` | `trainer` | Trainer ID `1` |
| `clubadmin` | `admin` | No ID needed |

The public registration option creates a member profile. Use the account setup command with that profile's member ID to give the new member a sign-in.

## Run the app

```powershell
.\.venv\Scripts\python.exe app\main.py
```

Enter your PostgreSQL password, choose **Sign in**, and enter the username and app password you set up.

- **Member** — Register a profile from the welcome menu. After signing in, update your profile and goals, add or view health measurements, and sign up for classes.
- **Trainer** — Add availability and view your assigned classes.
- **Admin** — Create classes and change their rooms.

For a registration demo, add a future availability window as a trainer, create a class inside it as an admin, then register as a member. The member menu only lists classes that have yet to start.

## Demo video

Video link pending recording and upload.
