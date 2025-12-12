from django.test import TestCase
from django.contrib.auth.models import User
from django.utils import timezone
from datetime import timedelta
from rest_framework.test import APIClient
from rest_framework import status
from rest_framework_simplejwt.tokens import RefreshToken

from .models import Event, RSVP, Review, UserProfile, EventInvitation


class EventAPITestCase(TestCase):
    

    def setUp(self):
        """Set up test data."""
        self.client = APIClient()
        
        # Create test users
        self.user1 = User.objects.create_user(
            username='organizer',
            email='organizer@test.com',
            password='testpass123'
        )
        self.user2 = User.objects.create_user(
            username='attendee',
            email='attendee@test.com',
            password='testpass123'
        )
        
        # Create user profiles
        UserProfile.objects.create(user=self.user1, full_name='Organizer User')
        UserProfile.objects.create(user=self.user2, full_name='Attendee User')

        # Create events
        self.public_event = Event.objects.create(
            title='Public Event',
            description='A public event',
            organizer=self.user1,
            location='Test Location',
            start_time=timezone.now() + timedelta(days=1),
            end_time=timezone.now() + timedelta(days=1, hours=2),
            is_public=True
        )

        self.private_event = Event.objects.create(
            title='Private Event',
            description='A private event',
            organizer=self.user1,
            location='Private Location',
            start_time=timezone.now() + timedelta(days=2),
            end_time=timezone.now() + timedelta(days=2, hours=2),
            is_public=False
        )

    def get_token(self, user):
        
        refresh = RefreshToken.for_user(user)
        return str(refresh.access_token)

    def test_create_event_authenticated(self):
        
        token = self.get_token(self.user1)
        self.client.credentials(HTTP_AUTHORIZATION=f'Bearer {token}')
        
        data = {
            'title': 'New Event',
            'description': 'Test description',
            'location': 'Test Location',
            'start_time': (timezone.now() + timedelta(days=3)).isoformat(),
            'end_time': (timezone.now() + timedelta(days=3, hours=2)).isoformat(),
            'is_public': True
        }
        
        response = self.client.post('/api/events/', data, format='json')
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertEqual(Event.objects.count(), 3)
        self.assertEqual(Event.objects.get(title='New Event').organizer, self.user1)

    def test_create_event_unauthenticated(self):
        
        data = {
            'title': 'New Event',
            'description': 'Test description',
            'location': 'Test Location',
            'start_time': (timezone.now() + timedelta(days=3)).isoformat(),
            'end_time': (timezone.now() + timedelta(days=3, hours=2)).isoformat(),
        }
        
        response = self.client.post('/api/events/', data, format='json')
        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)

    def test_list_public_events(self):
        
        response = self.client.get('/api/events/')
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(len(response.data['results']), 1)  # Only public event

    def test_get_event_detail(self):
        
        response = self.client.get(f'/api/events/{self.public_event.id}/')
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data['title'], 'Public Event')

    def test_update_event_as_organizer(self):
        
        token = self.get_token(self.user1)
        self.client.credentials(HTTP_AUTHORIZATION=f'Bearer {token}')
        
        data = {'title': 'Updated Event Title'}
        response = self.client.patch(f'/api/events/{self.public_event.id}/', data, format='json')
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.public_event.refresh_from_db()
        self.assertEqual(self.public_event.title, 'Updated Event Title')

    def test_update_event_as_non_organizer(self):
        
        token = self.get_token(self.user2)
        self.client.credentials(HTTP_AUTHORIZATION=f'Bearer {token}')
        
        data = {'title': 'Hacked Title'}
        response = self.client.patch(f'/api/events/{self.public_event.id}/', data, format='json')
        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)

    def test_delete_event_as_organizer(self):
        
        token = self.get_token(self.user1)
        self.client.credentials(HTTP_AUTHORIZATION=f'Bearer {token}')
        
        response = self.client.delete(f'/api/events/{self.public_event.id}/')
        self.assertEqual(response.status_code, status.HTTP_204_NO_CONTENT)
        self.assertEqual(Event.objects.count(), 1)

    def test_access_private_event_without_invitation(self):
        
        token = self.get_token(self.user2)
        self.client.credentials(HTTP_AUTHORIZATION=f'Bearer {token}')
        
        response = self.client.get(f'/api/events/{self.private_event.id}/')
        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)

    def test_access_private_event_with_invitation(self):
        
        EventInvitation.objects.create(event=self.private_event, user=self.user2)
        
        token = self.get_token(self.user2)
        self.client.credentials(HTTP_AUTHORIZATION=f'Bearer {token}')
        
        response = self.client.get(f'/api/events/{self.private_event.id}/')
        self.assertEqual(response.status_code, status.HTTP_200_OK)

    def test_rsvp_to_event(self):
        
        token = self.get_token(self.user2)
        self.client.credentials(HTTP_AUTHORIZATION=f'Bearer {token}')
        
        data = {'status': 'Going'}
        response = self.client.post(f'/api/events/{self.public_event.id}/rsvp/', data, format='json')
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertTrue(RSVP.objects.filter(event=self.public_event, user=self.user2).exists())

    def test_create_review(self):
        
        token = self.get_token(self.user2)
        self.client.credentials(HTTP_AUTHORIZATION=f'Bearer {token}')
        
        data = {
            'rating': 5,
            'comment': 'Great event!'
        }
        response = self.client.post(f'/api/events/{self.public_event.id}/reviews/', data, format='json')
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertTrue(Review.objects.filter(event=self.public_event, user=self.user2).exists())

    def test_list_reviews(self):
        
        Review.objects.create(
            event=self.public_event,
            user=self.user2,
            rating=5,
            comment='Great event!'
        )
        
        response = self.client.get(f'/api/events/{self.public_event.id}/reviews_list/')
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(len(response.data), 1)

    def test_search_events(self):
        
        response = self.client.get('/api/events/?search=Public')
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(len(response.data['results']), 1)

    def test_filter_events_by_location(self):
        
        response = self.client.get('/api/events/?location=Test')
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(len(response.data['results']), 1)


class RSVPTestCase(TestCase):
    

    def setUp(self):
        
        self.user = User.objects.create_user(
            username='testuser',
            email='test@test.com',
            password='testpass123'
        )
        self.event = Event.objects.create(
            title='Test Event',
            description='Test',
            organizer=self.user,
            location='Test',
            start_time=timezone.now() + timedelta(days=1),
            end_time=timezone.now() + timedelta(days=1, hours=2),
        )

    def test_unique_rsvp_per_user_per_event(self):
        
        RSVP.objects.create(event=self.event, user=self.user, status='Going')
        
        rsvp2 = RSVP(event=self.event, user=self.user, status='Maybe')
        with self.assertRaises(Exception):  # Should raise IntegrityError
            rsvp2.save()


class ReviewTestCase(TestCase):

    def setUp(self):
        self.user = User.objects.create_user(
            username='testuser',
            email='test@test.com',
            password='testpass123'
        )
        self.event = Event.objects.create(
            title='Test Event',
            description='Test',
            organizer=self.user,
            location='Test',
            start_time=timezone.now() + timedelta(days=1),
            end_time=timezone.now() + timedelta(days=1, hours=2),
        )

    def test_unique_review_per_user_per_event(self):
        Review.objects.create(event=self.event, user=self.user, rating=5, comment='Great')
        
        review2 = Review(event=self.event, user=self.user, rating=4, comment='Good')
        with self.assertRaises(Exception):  # Should raise IntegrityError
            review2.save()

    def test_rating_validation(self):
        review = Review(event=self.event, user=self.user, rating=6, comment='Test')
        with self.assertRaises(Exception):
            review.full_clean()

