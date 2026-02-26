# SmartSprint

A Django-based Agile project management tool for sprint planning, task tracking, and team collaboration.

## Features

- **Role-Based Access** – Three user roles: Admin, Manager, and Employee, each with a dedicated dashboard.
- **Sprint Planning** – Create and manage sprints with start/end dates, assign participants, and track progress.
- **Task Management** – Create tasks with priorities, story points, and status tracking (To Do, In Progress, Done).
- **Project Management** – Organize sprints under projects with budget tracking and progress monitoring.
- **Team Management** – Build teams, assign members, and manage departments.
- **Employee Profiles** – View employee details, job titles, and performance reviews.
- **Calendar** – Track sprint events and deadlines.
- **Performance Reviews** – Admin-level performance tracking for employees.

## Tech Stack

- **Backend:** Django 6.0 / Python 3.13
- **Database:** SQLite (default)
- **Frontend:** HTML, CSS, JavaScript, Bootstrap 5
- **Libraries:** django-crispy-forms, crispy-bootstrap5, Pillow

## Getting Started

### Prerequisites

- Python 3.10+

### Installation

```bash
# Clone the repository
git clone https://github.com/<your-username>/SmartSprint.git
cd SmartSprint

# Create and activate a virtual environment
python -m venv venv
.\venv\Scripts\activate        # Windows
# source venv/bin/activate     # macOS/Linux

# Install dependencies
pip install -r requirements.txt

# Apply migrations
python manage.py migrate

# Create a superuser
python manage.py createsuperuser

# Run the development server
python manage.py runserver
```

The app will be available at **http://127.0.0.1:8000/**.

## Project Structure

```
smartsprint_project/
├── core/            # Authentication, shared models (Employee, Team, Sprint, Task…)
├── adminapp/        # Admin dashboard, employee & team management, performance reviews
├── managerapp/      # Manager dashboard, project & sprint planning, task management
├── employeeapp/     # Employee dashboard, tasks view, calendar, profile
├── smartsprint/     # Django project settings & root URL config
├── templates/       # HTML templates organized by app
├── static/          # CSS, JS, images
└── media/           # User-uploaded files
```

## License

This project is for educational purposes.
