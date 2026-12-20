# CampusAssist — Campus Complaint & Maintenance Management System

A small desktop application developed in Python with a Tkinter GUI and a **MongoDB Community Server** database running locally. It follows the supplied CSE-494 project paper's limitations.

## Interface

COMSATS University Islamabad, Sahiwal Campus theme: COMSATS purple and blue with gold highlights, the university seal, and the Sahiwal campus photo on the login screen.

**Login screen:** two cards side by side.

| Card | Login with | Opens |
|---|---|---|
| Student Panel (blue) | Registration number + password | Student dashboard |
| Admin Panel (purple) | Admin ID + password | Administrator dashboard |

A student account cannot open the Admin Panel and the other way round (the app tells the user which panel to use).

**Dashboards:** top bar, purple-to-blue sidebar, colourful statistic tiles (Pending = amber, In Progress = blue, Resolved = green), coloured category icons, status badges, a complaint table with a details panel, and donut/bar charts. Everything is standard-library Tkinter - the redesign added **no** module, feature, table or role.

| File | Purpose |
|---|---|
| `main.py` | Screens / pages (login, student pages, admin pages) |
| `assets/` | PNG images (login background, banner, sidebar watermark, COMSATS seal) |
| `assets/source/` | Original logo and campus photo used by `build_assets.py` |
| `build_assets.py` | Optional: regenerates `assets/` (needs Pillow; the app itself does not) |
| `ui.py` | Reusable widgets (cards, badges, table, charts) - presentation only |
| `services.py` | Business operations |
| `database.py` | MongoDB connection, collections and indexes |
| `db_config.ini` | MongoDB address and database name |
| `check_database.py` | Shows whether MongoDB is connected and what it stores |
| `export_database.py` / `import_database.py` | JSON export / import of the database |
| `demo_data.py` | Optional sample data loader for demonstration |
| `tests/test_services.py` | 4 test cases (2 positive, 2 negative) |

## Exactly 3 functional modules

1. **Student Complaint Module** — students submit a facility complaint and view their own complaint history/status.
2. **Admin Complaint Management Module** — administrator views all complaints and updates their status.
3. **Complaint Summary Module** — administrator views totals by status and facility category.

Login is an access-control screen, not an additional functional module.

## Technology and compliance

- Python 3.10 or newer, Tkinter / ttk GUI, `pymongo` (installed automatically by `run.bat`)
- **MongoDB Community Server** on the local computer - one database type only; database `campus_complaints`
- 2 collections (like tables): `users`, `complaints`
- 2 roles: Student, Admin
- No AI, machine learning, ChatGPT API, third-party automation, external API, cloud service or payment gateway (MongoDB runs on `localhost`)
- No more than 3 main modules; no extra business features

## MongoDB local server

Full step-by-step guide with every command: **`MONGODB_SETUP.md`** (parent folder). Short version:

1. Install MongoDB Community Server (MSI, "Install as a Service", keep Compass ticked).
2. Make sure the Windows service **MongoDB Server** is Running (`services.msc`).
3. `py check_database.py` - must say CONNECTED.
4. `py demo_data.py` (sample data), then `run.bat`.
5. Show the database: MongoDB Compass -> `mongodb://localhost:27017` -> `campus_complaints` -> `users` / `complaints`.

Settings are in `db_config.ini`. If MongoDB is not running the application shows a message telling you to start the service.
`py export_database.py` writes `database_export/users.json` and `complaints.json`; `py import_database.py` restores them.

## Demo login accounts

| Panel | ID | Password |
|---|---|---|
| Admin Panel | `admin` | `admin123` |
| Student Panel | `FA23-BSE-001` (registration number) | `student123` |

With the sample data the other students are `FA23-BSE-014`, `FA23-BSE-027`, `FA23-BSE-033`, `FA23-BSE-041`, `FA23-BSE-052` (all `student123`). The registration number is stored in the existing `users.username` column, so the database still has only 2 tables. Passwords are stored as salted PBKDF2-HMAC-SHA256 hashes.

## Sample data (optional)

To see the dashboard populated with realistic complaints, run once (or double-click `load_demo_data.bat`):

```powershell
py demo_data.py
```

This adds 5 demo students (password `student123`, e.g. `FA23-BSE-014`) and 14 sample complaints. It does nothing if complaints already exist. To start from a blank system, drop the `campus_complaints` database in MongoDB Compass; it is re-created on the next launch.

## Tests

Run from this folder (MongoDB must be running; the tests use a separate database `campus_complaints_test`):

```powershell
py -m unittest discover -s tests -v
```

Included test coverage:
- Positive: student submits a complaint and sees it in their history.
- Negative: blank location/details are rejected.
- Negative: a student account cannot open the Admin Panel; a wrong password is rejected.
- Positive: admin status update is reflected in the complaint summary.

## Scope notes

Facility categories: Classroom, Laboratory, Furniture, Electricity, Internet Connectivity, Other.

Complaint statuses: Pending, In Progress, Resolved.

The program is designed for the paper's small, local, three-day project scope. It is not a production multi-computer deployment; it does not include online access, email/SMS notifications, AI, analytics beyond the required summary, or external integrations.
