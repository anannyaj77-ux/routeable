
# Routeable | Navigate Without Barriers

## Project Overview

Routeable is an accessibility-focused navigation web application designed to help users explore locations, find routes, and identify accessibility facilities.

The application combines interactive maps, accessibility information, and community-based reporting to support more inclusive navigation.

## Objectives

- Make location exploration more accessible.
- Help users identify accessibility facilities.
- Allow users to report accessibility barriers.
- Provide a simple and user-friendly navigation experience.
- Promote inclusive and independent mobility.

## Key Features

### User Authentication
- User registration and login.
- Secure password hashing.
- Role-based access for users and administrators.

### Interactive Navigation
- Interactive maps using OpenStreetMap and Leaflet.
- Location search.
- Current location detection.
- Route calculation between locations.
- Location and accessibility information.

### Accessibility Information
- Wheelchair accessibility information.
- Ramp and elevator information where available.
- Accessible toilet information where available.

### Accessibility Issue Reporting
- Report accessibility barriers.
- Upload supporting photographs.
- Track submitted reports.
- Monitor report verification status.

### User Dashboard
- View personal profile.
- Manage submitted reports.
- Save frequently visited locations.
- View report status updates.

### Admin Dashboard
- Manage accessibility reports.
- Review and verify submitted information.
- Update report statuses.
- Accept or reject reports.

## Application Screenshots

### Homepage
![Homepage](screenshots/homepage.png)

### Login Page
![Login](screenshots/login.png)

### Interactive Map
![Interactive Map](screenshots/map.png)

### Route Navigation
![Route Navigation](screenshots/navigation.png)

### Accessibility Issue Reporting
![Report an Issue](screenshots/report.png)

### User Dashboard
![User Dashboard](screenshots/dashboard.png)

### Admin Dashboard
![Admin Dashboard](screenshots/admin.png)


## Technology Stack

| Technology | Purpose |
|------------|---------|
| Python | Backend development |
| Flask | Web application framework |
| MySQL | Database management |
| HTML5 | Website structure |
| CSS3 | Styling and responsive design |
| JavaScript | Interactive functionality |
| Leaflet.js | Interactive maps |
| OpenStreetMap | Geographic and accessibility data |
| Nominatim | Location search and geocoding |
| OSRM | Route calculation |
| Gunicorn | Production application server |
| Git and GitHub | Version control |
| Railway | Cloud deployment (in progress) |

## System Architecture

User Interface
       |
Flask Backend
       |
MySQL Database

External Services:
- OpenStreetMap
- Nominatim
- OSRM

## Project Structure

```text
Routeable/
├── app.py
├── requirements.txt
├── Procfile
├── README.md
├── .gitignore
├── static/
│   ├── css/
│   └── js/
└── templates/
    ├── index.html
    ├── login.html
    ├── signup.html
    ├── report.html
    ├── dashboard.html
    └── admin.html
```

## Local Installation

1. Clone the repository.
2. Open the project folder.
3. Create a Python virtual environment.
4. Install the required dependencies.

```bash
pip install -r requirements.txt
```

5. Create and configure the MySQL database.
6. Create a `.env` file with the required environment variables.

```env
FLASK_SECRET_KEY=your_secret_key
DB_HOST=localhost
DB_USER=your_database_username
DB_PASSWORD=your_database_password
DB_NAME=routeable
```

7. Run the application.

```bash
python app.py
```

8. Open the local URL displayed in the terminal.

## Security

- Password hashing.
- Environment-based credential management.
- Role-based access control.
- File upload validation.
- Protected user and administrator routes.

## Current Limitations

- Accessibility information depends on available OpenStreetMap data.
- Calculated routes are not guaranteed to be wheelchair accessible.
- Community reports require administrator verification.
- Cloud deployment is currently in progress.

## Future Enhancements

- Accessibility-aware route recommendations.
- Improved accessibility data coverage.
- Advanced accessibility filters.
- Voice-assisted navigation.
- Enhanced mobile experience.

## Project Status

Core application development completed.

Cloud deployment and final testing are in progress.

## Developer

Anannya Joshi

Master of Computer Applications (MCA)

MIT World Peace University

---

**Routeable — Navigate Without Barriers.**
