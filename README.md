Installing requirements: python -m pip install -r requirements.txt

Creating DB: python database.py

Start Application: python app.py

app.py is responsible for handling which html file to render and registering backend api blueprints

Flask API endpoints for orders should be created in orders.py inside the routes folder
Database operations should be handled in order_repository inside db folder
js files are inside static folder

Flask workflow: 
1. Javascript calls API endpoint and sends any necessary data
2. API endpoint handles and validates data
3. API calls a function in db_repo
4. db_repo handles db operations
5. API endpoint returns response in JSON format
6. Javascript processes response and updates webpage


Logins:
The database starts with one admin account. Log in with it, change its
password right away (Change Password in the sidebar), then create the
other accounts from the Accounts page.
- Username: admin
- Password: ChangeMe123

Roles:
- Admin: creates accounts, views all orders and inventory, cannot change them
- Supply Chain Manager: sees every order and can add, edit and cancel; views inventory
- Warehouse Manager: sees In Transit and Delivered orders; adds, edits and deletes inventory
- Employee: view only, sees Delivered orders

Passwords are salted and hashed with PBKDF2-SHA256 (passwords.py) before
they are stored. Every user can change their own password.
The app runs database setup on start. supply_chain.db is not kept in Git;
each person's copy is created the first time they run the app. If you have an
old supply_chain.db from before accounts were hashed, delete it and restart.
Roles and permissions are in auth.py.


Running tests:
python -m pip install -r requirements-dev.txt
python -m pytest

Tests use a temporary database, so they never touch supply_chain.db.
GitHub Actions runs the same tests on every push and pull request
(.github/workflows/ci.yml).

## Run in Docker

Start Docker Desktop with Linux containers enabled. From the repository root,
build the image, start the container, and wait for the login page to respond.

```powershell
# Build the image, start the app in the background, and wait until it is healthy.
docker compose up --build --detach --wait
# Show the container status and published port.
docker compose ps
```

Open <http://127.0.0.1:8000>. A fresh Docker database starts with username
`admin` and password `ChangeMe123`.
The Dockerfile uses the same Python version as CI, installs Flask from
`requirements.txt`, and copies the app, schema, templates, and static files into
the image. The container runs Flask as a non-root user for the local demo.
Flask listens on port 8000 inside the container. Compose publishes that port
only to localhost and checks that the login page responds.

On startup, the app initializes SQLite in the `supply_chain_data` volume.
This is a separate database from the local `supply_chain.db`. The volume keeps
data when the container is rebuilt or removed. To verify persistence, change
the admin password, run the commands below, and sign in with the new password.

```powershell
# Stop and remove the container while keeping the database volume.
docker compose down
# Start the app in the background with the saved database and wait until it is healthy.
docker compose up --detach --wait
```

Use `docker compose logs web` to inspect startup errors and
`docker compose down` to stop the demo. The Compose default session key is
for the local demo. To use your own key, set `$env:SECRET_KEY` in PowerShell
before starting Compose.

### Delete the Docker database

Run this from the repository root to stop the app and permanently delete the
Docker database, including its users, orders, and inventory. Your local `supply_chain.db` will not be affected.

```powershell
# Stop the app and permanently delete its Docker database volume.
docker compose down --volumes
```
