# Quick Setup Instructions

## Initial Setup

1. **Install dependencies:**
   ```bash
   pip install -r requirements.txt
   ```

2. **Run migrations:**
   ```bash
   python manage.py makemigrations
   python manage.py migrate
   ```

3. **Create a superuser (optional):**
   ```bash
   python manage.py createsuperuser
   ```

4. **Start the development server:**
   ```bash
   python manage.py runserver
   ```

5. **Start Celery worker (in a separate terminal):**
   ```bash
   celery -A event_management worker --loglevel=info
   ```

## Testing the API

### 1. Get JWT Token
```bash
POST http://localhost:8000/api/token/
Body: {
    "username": "your_username",
    "password": "your_password"
}
```

### 2. Create an Event
```bash
POST http://localhost:8000/api/events/
Headers: Authorization: Bearer YOUR_ACCESS_TOKEN
Body: {
    "title": "Test Event",
    "description": "Test Description",
    "location": "Test Location",
    "start_time": "2024-12-01T10:00:00Z",
    "end_time": "2024-12-01T12:00:00Z",
    "is_public": true
}
```

### 3. RSVP to Event
```bash
POST http://localhost:8000/api/events/1/rsvp/
Headers: Authorization: Bearer YOUR_ACCESS_TOKEN
Body: {
    "status": "Going"
}
```

### 4. Add Review
```bash
POST http://localhost:8000/api/events/1/reviews/
Headers: Authorization: Bearer YOUR_ACCESS_TOKEN
Body: {
    "rating": 5,
    "comment": "Great event!"
}
```

## Running Tests

```bash
python manage.py test
```

## Notes

- Make sure Redis is running for Celery tasks
- Update email settings in `event_management/settings.py` if you want to send real emails
- The API uses JWT authentication - make sure to include the Bearer token in requests

