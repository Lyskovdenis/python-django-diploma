from celery import shared_task
from django.core.mail import send_mail

from catalog.models import Order


@shared_task
def send_order_confirmation_email(order_id):
    order = Order.objects.get(pk=order_id)

    if not order.email:
        return "Order has no email"

    send_mail(
        subject=f"Заказ №{order.id} оформлен",
        message=(
            f"Здравствуйте, {order.full_name or order.user.username}!\n\n"
            f"Ваш заказ №{order.id} на сумму {order.total_cost} оформлен."
        ),
        from_email=None,
        recipient_list=[order.email],
        fail_silently=False,
    )

    return f"Confirmation email sent for order {order.id}"