# Event Management System API

A comprehensive Event Management API built with Django and Django REST Framework. This API allows users to create events, RSVP, and leave reviews with proper authentication, permissions, and validation.

## Features

- **User Authentication**: JWT-based authentication for secure API access
- **Event Management**: Create, read, update, and delete events
- **RSVP System**: Users can RSVP to events with status (Going, Maybe, Not Going)
- **Review System**: Users can leave reviews and ratings for events
- **Custom Permissions**: Organizer-only edit/delete, private event access control
- **Pagination**: Paginated listings for events and reviews
- **Filtering & Search**: Filter events by title, location, organizer, date range, and public/private status
- **Private Events**: Private events accessible only to invited users
- **Email Notifications**: Async email updates using Celery (bonus feature)
- **Unit Tests**: Comprehensive test coverage (bonus feature)

## Installation

### Prerequisites

- Python 3.8 or higher
- Redis (for Celery task queue)

### Setup Steps

1. **Clone the repository**
   ```bash
   git clone <repository-url>
   cd django-project
   ```

2. **Create a virtual environment**
   ```bash
   python -m venv venv
   
   # On Windows
   venv\Scripts\activate
   
   # On Linux/Mac
   source venv/bin/activate
   ```

3. **Install dependencies**
   ```bash
   pip install -r requirements.txt
   ```

4. **Set up Redis** (for Celery)
   ```bash
   # On Windows (using WSL or Docker)
   # On Linux/Mac
   sudo apt-get install redis-server
   # or
   brew install redis
   
   # Start Redis
   redis-server
   ```

5. **Run migrations**
   ```bash
   python manage.py makemigrations
   python manage.py migrate
   ```

6. **Create a superuser** (optional, for admin access)
   ```bash
   python manage.py createsuperuser
   ```

7. **Start the development server**
   ```bash
   python manage.py runserver
   ```

8. **Start Celery worker** (in a separate terminal, for async tasks)
   ```bash
   celery -A event_management worker --loglevel=info
   ```

## API Endpoints

### Authentication

- `POST /api/token/` - Obtain JWT access token
  ```json
  {
    "username": "your_username",
    "password": "your_password"
  }
  ```

- `POST /api/token/refresh/` - Refresh JWT token
  ```json
  {
    "refresh": "your_refresh_token"
  }
  ```

### Events

- `GET /api/events/` - List all public events (with pagination, filtering, search)
  - Query parameters: `?search=keyword&location=city&is_public=true&ordering=-created_at`
  
- `GET /api/events/{id}/` - Get event details

- `POST /api/events/` - Create a new event (authenticated)
  ```json
  {
    "title": "Event Title",
    "description": "Event Description",
    "location": "Event Location",
    "start_time": "2024-01-01T10:00:00Z",
    "end_time": "2024-01-01T12:00:00Z",
    "is_public": true
  }
  ```

- `PUT /api/events/{id}/` - Update event (organizer only)

- `PATCH /api/events/{id}/` - Partial update event (organizer only)

- `DELETE /api/events/{id}/` - Delete event (organizer only)

- `POST /api/events/{id}/rsvp/` - RSVP to an event
  ```json
  {
    "status": "Going"  // Options: "Going", "Maybe", "Not Going"
  }
  ```

- `GET /api/events/{id}/rsvps/` - List all RSVPs for an event

- `POST /api/events/{id}/reviews/` - Add a review for an event
  ```json
  {
    "rating": 5,  // 1-5
    "comment": "Great event!"
  }
  ```

- `GET /api/events/{id}/reviews_list/` - List all reviews for an event

- `POST /api/events/{id}/invite/` - Invite a user to a private event (organizer only)
  ```json
  {
    "user_id": 1
  }
  ```

### RSVPs

- `GET /api/rsvps/` - List all RSVPs (filterable by event, user, status)

- `GET /api/rsvps/{id}/` - Get RSVP details

- `PATCH /api/rsvps/{id}/` - Update RSVP status (owner only)

### Reviews

- `GET /api/reviews/` - List all reviews (filterable by event, user, rating)

- `GET /api/reviews/{id}/` - Get review details

- `PATCH /api/reviews/{id}/` - Update review (owner only)

## Usage Examples

### 1. Get JWT Token

```bash
curl -X POST http://localhost:8000/api/token/ \
  -H "Content-Type: application/json" \
  -d '{"username": "your_username", "password": "your_password"}'
```

Response:
```json
{
  "access": "eyJ0eXAiOiJKV1QiLCJhbGc...",
  "refresh": "eyJ0eXAiOiJKV1QiLCJhbGc..."
}
```

### 2. Create an Event

```bash
curl -X POST http://localhost:8000/api/events/ \
  -H "Authorization: Bearer YOUR_ACCESS_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{
    "title": "Tech Conference 2024",
    "description": "Annual tech conference",
    "location": "San Francisco",
    "start_time": "2024-06-01T09:00:00Z",
    "end_time": "2024-06-01T17:00:00Z",
    "is_public": true
  }'
```

### 3. RSVP to an Event

```bash
curl -X POST http://localhost:8000/api/events/1/rsvp/ \
  -H "Authorization: Bearer YOUR_ACCESS_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{"status": "Going"}'
```

### 4. Add a Review

```bash
curl -X POST http://localhost:8000/api/events/1/reviews/ \
  -H "Authorization: Bearer YOUR_ACCESS_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{
    "rating": 5,
    "comment": "Amazing event! Had a great time."
  }'
```

### 5. Search Events

```bash
curl "http://localhost:8000/api/events/?search=conference&location=San%20Francisco"
```

## Permissions

- **Public Events**: Can be viewed by anyone, but only authenticated users can create/update/delete
- **Private Events**: Only accessible to the organizer and invited users
- **Event Updates**: Only the organizer can update or delete their events
- **RSVP Updates**: Users can only update their own RSVPs
- **Review Updates**: Users can only update their own reviews

## Testing

Run the test suite:

```bash
python manage.py test
```

The test suite includes:
- Event CRUD operations
- Authentication and authorization
- RSVP functionality
- Review functionality
- Private event access control
- Search and filtering

## Project Structure

```
django-project/
├── event_management/          # Django project settings
│   ├── __init__.py
│   ├── settings.py
│   ├── urls.py
│   ├── wsgi.py
│   ├── asgi.py
│   └── celery.py
├── events/                    # Events app
│   ├── __init__.py
│   ├── models.py             # UserProfile, Event, RSVP, Review models
│   ├── serializers.py        # DRF serializers
│   ├── views.py              # ViewSets and API views
│   ├── permissions.py        # Custom permissions
│   ├── filters.py            # Filtering classes
│   ├── urls.py               # URL routing
│   ├── tasks.py              # Celery tasks
│   ├── tests.py              # Unit tests
│   └── admin.py              # Admin configuration
├── manage.py
├── requirements.txt
└── README.md
```

## Configuration

### Email Settings (for Celery tasks)

Update `event_management/settings.py` with your email configuration:

```python
EMAIL_HOST = 'smtp.gmail.com'
EMAIL_PORT = 587
EMAIL_USE_TLS = True
EMAIL_HOST_USER = 'your_email@gmail.com'
EMAIL_HOST_PASSWORD = 'your_app_password'
```

### Celery Configuration

Ensure Redis is running on `localhost:6379` (default). To change this, update `CELERY_BROKER_URL` and `CELERY_RESULT_BACKEND` in `settings.py`.

## Bonus Features

1. **Unit Tests**: Comprehensive test coverage for all major functionality
2. **Celery Integration**: Async email notifications for event updates

## Technologies Used

- Django 4.2
- Django REST Framework 3.14
- JWT Authentication (djangorestframework-simplejwt)
- Django Filter (for advanced filtering)
- Celery (for async tasks)
- Redis (Celery broker)
- Pillow (for image handling)

## License

This project is created for educational purposes.

## Author

Created as part of the Event Management System assignment.

