from django.db.models.signals import pre_save, post_save
from django.dispatch import receiver
from django.core.mail import send_mail
from django.conf import settings
from django.utils import timezone
from .models import Product, RestockAlert

@receiver(pre_save, sender=Product)
def remember_previous_stock(sender, instance, **kwargs):
    if instance.pk:
        instance._previous_quantity = sender.objects.filter(pk=instance.pk).values_list("quantity", flat=True).first()
    else:
        instance._previous_quantity = None

@receiver(post_save, sender=Product)
def notify_restock(sender, instance, created, **kwargs):
    if created or getattr(instance, "_previous_quantity", None) != 0 or instance.quantity <= 0:
        return
    pending = list(RestockAlert.objects.filter(product=instance, notified_at__isnull=True))
    if not pending: return
    recipients = [alert.email for alert in pending]
    send_mail(f"{instance.name} is back in stock", f"Good news! {instance.name} is now back in stock at MaxStores. Visit the store to place your order.", getattr(settings, "DEFAULT_FROM_EMAIL", "MaxStores <store@localhost>"), recipients, fail_silently=True)
    RestockAlert.objects.filter(pk__in=[a.pk for a in pending]).update(notified_at=timezone.now())
