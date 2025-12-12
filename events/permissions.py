from rest_framework import permissions


class IsOrganizerOrReadOnly(permissions.BasePermission):
   
    def has_object_permission(self, request, view, obj):
        if request.method in permissions.SAFE_METHODS:
            return True
        
        return obj.organizer == request.user


class CanAccessPrivateEvent(permissions.BasePermission):
   

    def has_object_permission(self, request, view, obj):
        # Public events are accessible to everyone
        if obj.is_public:
            return True

        # Organizer can always access
        if obj.organizer == request.user:
            return True

        # Check if user is invited
        from .models import EventInvitation
        return EventInvitation.objects.filter(event=obj, user=request.user).exists()


class IsRSVPOwnerOrReadOnly(permissions.BasePermission):

    def has_object_permission(self, request, view, obj):
        # Read permissions are allowed to any request
        if request.method in permissions.SAFE_METHODS:
            return True

        # Write permissions are only allowed to the RSVP owner
        return obj.user == request.user


class IsReviewOwnerOrReadOnly(permissions.BasePermission):

    def has_object_permission(self, request, view, obj):
        # Read permissions are allowed to any request
        if request.method in permissions.SAFE_METHODS:
            return True

        # Write permissions are only allowed to the review owner
        return obj.user == request.user

