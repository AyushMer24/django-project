from rest_framework import viewsets, status, filters
from rest_framework.decorators import action
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated, AllowAny
from django_filters.rest_framework import DjangoFilterBackend
from django.shortcuts import get_object_or_404
from django.db.models import Q

from .models import Event, RSVP, Review, EventInvitation
from .serializers import (
    EventSerializer, RSVPSerializer, ReviewSerializer, EventInvitationSerializer
)
from .permissions import (
    IsOrganizerOrReadOnly, CanAccessPrivateEvent,
    IsRSVPOwnerOrReadOnly, IsReviewOwnerOrReadOnly
)
from .filters import EventFilter
from .tasks import send_event_update_email


class EventViewSet(viewsets.ModelViewSet):
    
    queryset = Event.objects.all()
    serializer_class = EventSerializer
    filter_backends = [DjangoFilterBackend, filters.SearchFilter, filters.OrderingFilter]
    filterset_class = EventFilter
    search_fields = ['title', 'description', 'location', 'organizer__username']
    ordering_fields = ['created_at', 'start_time', 'title']
    ordering = ['-created_at']
    permission_classes = [IsAuthenticated]

    def get_permissions(self):
        if self.action == 'list' or self.action == 'retrieve':
            permission_classes = [AllowAny]  # Public events can be viewed by anyone
        else:
            permission_classes = [IsAuthenticated, IsOrganizerOrReadOnly]
        return [permission() for permission in permission_classes]

    def get_queryset(self):
        """
        Filter events based on public/private status and user permissions.
        """
        queryset = Event.objects.all()
        user = self.request.user

        
        if user.is_authenticated:
            queryset = queryset.filter(
                Q(is_public=True) |
                Q(organizer=user) |
                Q(invitations__user=user)
            ).distinct()
        else:
            # Anonymous users can only see public events
            queryset = queryset.filter(is_public=True)

        return queryset

    def get_object(self):
        """
        Override to check private event access permissions.
        """
        obj = super().get_object()
        self.check_object_permissions(self.request, obj)
        

        if not obj.is_public:
            user = self.request.user
            if not user.is_authenticated:
                from rest_framework.exceptions import PermissionDenied
                raise PermissionDenied("Authentication required to view private events.")
            
            if obj.organizer != user and not EventInvitation.objects.filter(event=obj, user=user).exists():
                from rest_framework.exceptions import PermissionDenied
                raise PermissionDenied("You do not have permission to view this private event.")
        
        return obj

    def perform_create(self, serializer):
        """Set the organizer to the current user when creating an event."""
        event = serializer.save(organizer=self.request.user)
        send_event_update_email.delay(event.id, 'created')

    def perform_update(self, serializer):
        """Update event and send notification."""
        event = serializer.save()
        send_event_update_email.delay(event.id, 'updated')

    def perform_destroy(self, instance):
        """Delete event and send notification."""
        event_id = instance.id
        instance.delete()
        send_event_update_email.delay(event_id, 'deleted')

    @action(detail=True, methods=['post'], permission_classes=[IsAuthenticated])
    def rsvp(self, request, pk=None):
        """Create or update RSVP for an event."""
        event = self.get_object()
        user = request.user
        status_value = request.data.get('status', 'Maybe')

        if status_value not in ['Going', 'Maybe', 'Not Going']:
            return Response(
                {'error': 'Invalid status. Must be one of: Going, Maybe, Not Going'},
                status=status.HTTP_400_BAD_REQUEST
            )

        rsvp, created = RSVP.objects.get_or_create(
            event=event,
            user=user,
            defaults={'status': status_value}
        )

        if not created:
            rsvp.status = status_value
            rsvp.save()

        serializer = RSVPSerializer(rsvp)
        return Response(serializer.data, status=status.HTTP_201_CREATED if created else status.HTTP_200_OK)

    @action(detail=True, methods=['get'], permission_classes=[AllowAny])
    def rsvps(self, request, pk=None):
        """List all RSVPs for an event."""
        event = self.get_object()
        rsvps = RSVP.objects.filter(event=event)
        serializer = RSVPSerializer(rsvps, many=True)
        return Response(serializer.data)

    @action(detail=True, methods=['patch'], permission_classes=[IsAuthenticated], url_path='rsvp/(?P<user_id>[^/.]+)')
    def update_rsvp(self, request, pk=None, user_id=None):
        """Update RSVP status for a specific user."""
        event = self.get_object()
        
        
        if int(user_id) != request.user.id:
            return Response(
                {'error': 'You can only update your own RSVP.'},
                status=status.HTTP_403_FORBIDDEN
            )
        
        try:
            rsvp = RSVP.objects.get(event=event, user_id=user_id)
        except RSVP.DoesNotExist:
            return Response(
                {'error': 'RSVP not found.'},
                status=status.HTTP_404_NOT_FOUND
            )
        
        status_value = request.data.get('status')
        if status_value not in ['Going', 'Maybe', 'Not Going']:
            return Response(
                {'error': 'Invalid status. Must be one of: Going, Maybe, Not Going'},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        rsvp.status = status_value
        rsvp.save()
        
        serializer = RSVPSerializer(rsvp)
        return Response(serializer.data, status=status.HTTP_200_OK)

    @action(detail=True, methods=['post', 'get'], permission_classes=[AllowAny])
    def reviews(self, request, pk=None):
        """Create a review for an event (POST) or list all reviews (GET)."""
        event = self.get_object()
        
        if request.method == 'POST':
            
            if not request.user.is_authenticated:
                return Response(
                    {'error': 'Authentication required to create a review.'},
                    status=status.HTTP_401_UNAUTHORIZED
                )
            
            user = request.user
            
            
            if Review.objects.filter(event=event, user=user).exists():
                return Response(
                    {'error': 'You have already reviewed this event.'},
                    status=status.HTTP_400_BAD_REQUEST
                )

            serializer = ReviewSerializer(data=request.data)
            if serializer.is_valid():
                serializer.save(event=event, user=user)
                return Response(serializer.data, status=status.HTTP_201_CREATED)
            return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)
        else:
            
            reviews = Review.objects.filter(event=event)
            serializer = ReviewSerializer(reviews, many=True)
            return Response(serializer.data)

    @action(detail=True, methods=['post'], permission_classes=[IsAuthenticated])
    def invite(self, request, pk=None):
        """Invite a user to a private event (organizer only)."""
        event = self.get_object()

        if event.organizer != request.user:
            return Response(
                {'error': 'Only the organizer can invite users.'},
                status=status.HTTP_403_FORBIDDEN
            )

        user_id = request.data.get('user_id')
        if not user_id:
            return Response(
                {'error': 'user_id is required.'},
                status=status.HTTP_400_BAD_REQUEST
            )

        from django.contrib.auth.models import User
        try:
            invited_user = User.objects.get(id=user_id)
        except User.DoesNotExist:
            return Response(
                {'error': 'User not found.'},
                status=status.HTTP_404_NOT_FOUND
            )

        invitation, created = EventInvitation.objects.get_or_create(
            event=event,
            user=invited_user
        )

        if created:
            serializer = EventInvitationSerializer(invitation)
            return Response(serializer.data, status=status.HTTP_201_CREATED)
        else:
            return Response(
                {'error': 'User is already invited.'},
                status=status.HTTP_400_BAD_REQUEST
            )


class RSVPViewSet(viewsets.ModelViewSet):
    
    queryset = RSVP.objects.all()
    serializer_class = RSVPSerializer
    permission_classes = [IsAuthenticated, IsRSVPOwnerOrReadOnly]
    filter_backends = [DjangoFilterBackend, filters.OrderingFilter]
    filterset_fields = ['event', 'user', 'status']
    ordering_fields = ['created_at']
    ordering = ['-created_at']


class ReviewViewSet(viewsets.ModelViewSet):
    
    queryset = Review.objects.all()
    serializer_class = ReviewSerializer
    permission_classes = [IsAuthenticated, IsReviewOwnerOrReadOnly]
    filter_backends = [DjangoFilterBackend, filters.OrderingFilter]
    filterset_fields = ['event', 'user', 'rating']
    ordering_fields = ['created_at', 'rating']
    ordering = ['-created_at']

