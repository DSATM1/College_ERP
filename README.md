# College ERP System
A comprehensive Django-based Enterprise Resource Planning system designed for colleges and educational institutions to manage students, faculty, courses, attendance, examinations, fees, and library operations.
## Features
- **Student Management** - Complete student lifecycle management
- **Faculty Management** - Faculty profiles and assignments
- **Course Management** - Course creation and curriculum management
- **Attendance Tracking** - Automated attendance monitoring
- **Examination & Grading** - Exam scheduling and grade management
- **Fee Management** - Fee collection and tracking
- **Library Management** - Book catalog and borrowing system
- **User Authentication & Role-based Access** - Secure login with role permissions
## Tech Stack
| Component | Technology |
|-----------|------------|
| Backend | Django 4.x |
| Database | SQLite (default) / PostgreSQL |
| Frontend | HTML5, CSS3, Bootstrap 5 |
| Authentication | Django Built-in Auth |
## Installation
### Prerequisites
- Python 3.8+
- pip (Python package manager)
### Setup
```bash
# Clone the repository
git clone https://github.com/yourusername/college-erp.git
cd college-erp
# Create virtual environment
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate
# Install dependencies
pip install django
pip install Pillow
# Run migrations
python manage.py migrate
# Create admin user
python manage.py createsuperuser
# Start development server
python manage.py runserver
```
## Access
| Portal | URL |
|--------|-----|
| Admin Panel | http://localhost:8000/admin |
| Login Page | http://localhost:8000/ |
## Project Structure
```
college_erp/
├── accounts/          # User authentication & profiles
├── academics/         # Courses, subjects, classes
├── attendance/        # Attendance management
├── examination/       # Exams, results, grading
├── fees/              # Fee management
├── library/           # Library management
├── students/          # Student management
├── faculty/           # Faculty management
└── manage.py          # Django management script
```
## Screenshots
*(Add your screenshots here)*
## Contributing
1. Fork the repository
2. Create a feature branch (`git checkout -b feature/amazing-feature`)
3. Commit your changes (`git commit -m 'Add amazing feature'`)
4. Push to the branch (`git push origin feature/amazing-feature`)
5. Open a Pull Request
## License
This project is licensed under the MIT License - see the [LICENSE](LICENSE) file for details.
## Acknowledgments
- Built with Django Framework
- Designed for educational institutions
