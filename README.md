# Blueflame Taekwondo Academy Management Portal

**Project status:** Under development

A Django-based backend project for organising the administrative and instructional operations of Blueflame Taekwondo Academy. The system is being developed around student records, training groups, curriculum, attendance, student progression, and grading examinations.

## Overview

Managing a Taekwondo academy involves coordinating more than registrations and attendance. Instructors need to work with training groups and curriculum requirements, while the academy needs consistent records of student development and formal grading.

This project brings the underlying data structures and business operations for these activities into one modular Django application. It is currently a backend foundation: the models, selected service-layer operations, and Django Admin configuration are in place, while user-facing workflows and API integration remain under development.

## Application modules

The project is organised into eight Django applications.

| Application | Responsibility |
|---|---|
| `accounts` | Custom user model, roles, permissions, and user-role assignments. |
| `profiles` | Student and instructor profiles, plus guardian-student relationships. |
| `training` | Training groups, student memberships, instructor assignments, and attendance-officer assignments. |
| `ranks` | Rank definitions and student rank history. |
| `curriculum` | Skills and rank-specific curriculum requirements. |
| `attendance` | Training sessions, student attendance, lesson completion, and attendance corrections. |
| `progression` | Placement assessments, skill observations, curriculum progress, milestones, revision assignments, and revision carryovers. |
| `grading` | Grading examinations, examiner appointments, grading components, assessment results, Poomsae performance, and examination outcomes. |

## Backend design

The current backend is organised around three areas:

- **Data layer:** Django models define the system's entities, relationships, and data constraints.
- **Service layer:** Dedicated service modules contain business operations for attendance, progression, and grading.
- **Administration layer:** Django Admin registrations provide an administrative interface for managing the application's records during development.

The service modules include operations such as recording attendance, processing lesson completion, managing placement assessments and revision assignments, checking grading eligibility, scheduling grading examinations, assigning examiners, and recording assessment outcomes.

These service functions provide backend building blocks. They should not be interpreted as proof that complete user-facing workflows are already available.

## Technology stack

| Technology | Use |
|---|---|
| Python 3.12 | Programming language |
| Django 5.2 | Backend framework |
| Django REST Framework | Installed dependency; API integration is still pending |
| SQLite | Development database |
| `python-dotenv` | Environment-variable loading |

## Project structure

```text
blueflame_portal/
├── accounts/
├── attendance/
├── curriculum/
├── grading/
├── profiles/
├── progression/
├── ranks/
├── training/
├── config/
│   ├── settings.py
│   ├── urls.py
│   ├── asgi.py
│   └── wsgi.py
├── manage.py
├── requirements.txt
├── .env.example
├── .gitignore
└── README.md
```

Each Django application contains its own models, administrative configuration, and application-specific files. The `attendance`, `grading`, and `progression` applications also contain service modules.

## Getting started

### Prerequisites

- Python 3.12 or a compatible version
- Git
- A terminal

### 1. Clone the repository

```bash
git clone https://github.com/kenchanbftkd/blueflame-portal.git
cd blueflame-portal
```

### 2. Create and activate a virtual environment

```bash
python -m venv .venv
```

On Linux or macOS:

```bash
source .venv/bin/activate
```

On Windows:

```bat
.venv\Scripts\activate
```

### 3. Install dependencies

```bash
pip install -r requirements.txt
```

### 4. Configure the environment

Create a `.env` file in the project root. Generate a Django secret key with:

```bash
python -c "from django.core.management.utils import get_random_secret_key; print(get_random_secret_key())"
```

Add the generated value to `.env`:

```env
DJANGO_SECRET_KEY=your-generated-secret-key
```

Do not commit your `.env` file or expose your secret key.

### 5. Apply migrations

```bash
python manage.py migrate
```

### 6. Create an administrator account

```bash
python manage.py createsuperuser
```

Follow the prompts to create the account.

### 7. Run the development server

```bash
python manage.py runserver
```

The Django Admin site is available at:

```text
http://127.0.0.1:8000/admin/
```

## Current development status

The current codebase includes:

- A custom user model and role/permission data structures.
- Student, instructor, and guardian relationship models.
- Training group and membership models.
- Rank and curriculum models.
- Student progression and revision models.
- Training session, attendance, and lesson-completion models.
- Grading examination and assessment models.
- Service-layer functions for attendance, progression, and grading.
- Django Admin registrations for the major application models.

The following work remains:

- User-facing application views and interfaces.
- Application URL routing beyond the current Django Admin route.
- REST API development and integration.
- Automated tests for models, services, and business workflows.
- Integration of the modules into complete end-to-end workflows.
- Production deployment configuration.

## Testing

Automated test cases have not yet been implemented. Running:

```bash
python manage.py test
```

currently reports that no tests were run.

The Django configuration check can be run with:

```bash
python manage.py check
```

The system check has passed in the development environment. This checks Django configuration; it does not verify that all business workflows behave correctly.

## Project direction

The long-term aim is to connect training activities, curriculum delivery, student development, and grading into a coherent academy-management workflow. The modular structure is intended to make it possible to develop and maintain these areas independently while preserving the relationships between them.

## License

No open-source license has been specified for this project.
