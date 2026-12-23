# Job Application Tracker API

A REST API to track job applications. Built with Django, Django REST Framework,
JWT authentication and PostgreSQL (SQLite for quick local runs).

## Features
- Register and log in with JWT access/refresh tokens
- Each user sees only their own applications
- Create, read, update and delete applications (company, role, status, date, link, notes)
- Status values: applied, screening, interview, offer, rejected
- Filter (`?status=interview`), search (`?search=python`), order (`?ordering=-applied_date`)
- Pagination (10 per page)
- `/api/applications/summary/` shows a count per status
- `/api/applications/export/` downloads applications as a CSV file
- 12 automated tests

## Setup
```bash
python -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate
pip install -r requirements.txt
python manage.py migrate
python manage.py test            # should show 12 tests OK
python manage.py runserver
```

### Use PostgreSQL
Create a database, then set these variables before `migrate` and `runserver`:
```bash
export POSTGRES_DB=jobtracker POSTGRES_USER=postgres POSTGRES_PASSWORD=yourpassword
```
Without `POSTGRES_DB` the project uses SQLite.

## Endpoints
| Method | URL | Purpose |
| --- | --- | --- |
| POST | /api/register/ | Create account |
| POST | /api/token/ | Log in, returns access + refresh tokens |
| POST | /api/token/refresh/ | Get a new access token |
| GET, POST | /api/applications/ | List / create |
| GET, PUT, PATCH, DELETE | /api/applications/{id}/ | Detail / update / delete |
| GET | /api/applications/summary/ | Count per status |
| GET | /api/applications/export/ | CSV download |

Send the token as `Authorization: Bearer <access token>`.

## Try it
```bash
curl -X POST localhost:8000/api/register/ -H "Content-Type: application/json" \
  -d '{"username":"maggie","email":"m@example.com","password":"StrongPass#123"}'
curl -X POST localhost:8000/api/token/ -H "Content-Type: application/json" \
  -d '{"username":"maggie","password":"StrongPass#123"}'
curl -X POST localhost:8000/api/applications/ -H "Authorization: Bearer <access>" \
  -H "Content-Type: application/json" \
  -d '{"company":"Acme","role":"Python Developer","applied_date":"2026-12-13"}'
```

## Notes
- For anything other than local use, set `DJANGO_SECRET_KEY` and turn `DEBUG` off in `config/settings.py`.
