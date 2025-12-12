from celery import shared_task
from django.core.mail import send_mail
from django.conf import settings
from .models import Event


@shared_task
def send_event_update_email(event_id, action):
    
    try:
        event = Event.objects.get(id=event_id)
    except Event.DoesNotExist:
        return f"Event {event_id} not found"

    subject = f"Event {action.capitalize()}: {event.title}"
    
    if action == 'created':
        message = f"""
        A new event has been created:
        
        Title: {event.title}
        Description: {event.description}
        Location: {event.location}
        Start Time: {event.start_time}
        End Time: {event.end_time}
        Organizer: {event.organizer.username}
        
        Visit the event page to RSVP!
        """
    elif action == 'updated':
        message = f"""
        The event "{event.title}" has been updated.
        
        Check out the latest details on the event page!
        """
    elif action == 'deleted':
        message = f"""
        The event "{event.title}" has been cancelled.
        """
    else:
        message = f"The event {event.title} has been {action}."

    # Get all users who RSVP'd to the event
    rsvp_users = event.rsvps.values_list('user__email', flat=True).distinct()
    
    # Also include invited users for private events
    if not event.is_public:
        invited_emails = event.invitations.values_list('user__email', flat=True).distinct()
        rsvp_users = list(rsvp_users) + list(invited_emails)

    recipient_list = list(set(rsvp_users))  # Remove duplicates
    
    if recipient_list:
        send_mail(
            subject=subject,
            message=message,
            from_email=settings.EMAIL_HOST_USER or 'noreply@eventmanagement.com',
            recipient_list=recipient_list,
            fail_silently=False,
        )
        return f"Email sent to {len(recipient_list)} recipients"
    else:
        return "No recipients found"

