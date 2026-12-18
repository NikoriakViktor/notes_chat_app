import logging

from celery import shared_task
from django.core.mail import send_mail
from django.conf import settings
from django.db import transaction
from django.utils import timezone
from datetime import timedelta

logger = logging.getLogger(__name__)


@shared_task(
    bind=True,
    autoretry_for=(Exception,),
    retry_backoff=True,
    retry_kwargs={"max_retries": 3},
)
def send_email_message(self, *, subject, message, recipient_list, from_email=None):
    """
    Надсилає email-повідомлення через Celery.

    Використання:
        send_email_message.delay(
            subject="Нове повідомлення",
            message="Текст повідомлення",
            recipient_list=["user@example.com"],
        )
    """
    recipients = [
        email.strip()
        for email in recipient_list
        if isinstance(email, str) and email.strip()
    ]
    if not recipients:
        return {"sent": 0, "recipients": []}

    sent_count = send_mail(
        subject=subject,
        message=message,
        from_email=from_email or settings.DEFAULT_FROM_EMAIL,
        recipient_list=recipients,
        fail_silently=False,
    )
    return {"sent": sent_count, "recipients": recipients}


@shared_task
def send_reminder_notifications(batch_size=100):
    """
    Знаходить прострочені нагадування і надсилає email (у dev — у консоль).

    Викликається Celery Beat щохвилини, воркерів може бути кілька, а брокер
    може доставити задачу повторно. Тому задача ІДЕМПОТЕНТНА:

      1. "Захоплення" в одній транзакції:
         select_for_update(skip_locked=True) блокує рядки; паралельний прогін
         пропускає заблоковані рядки замість того, щоб чекати або взяти їх удруге.
         Одразу ставимо is_sent=True і створюємо наступне повторюване нагадування.
      2. Листи надсилаємо ПІСЛЯ коміту: SMTP не тримає блокування в БД.
         Якщо лист не пішов — повертаємо is_sent=False, і наступний прогін
         Beat (через хвилину) спробує ще раз (наступне нагадування
         створюється ідемпотентно). Celery retry тут немає: повторює Beat,
         без ліміту спроб, доки лист не піде.
      3. Користувач без email: нагадування лишається is_sent=True
         (інакше брали б його щохвилини), у лог пишеться warning.

    Повертає кількість надісланих листів.
    """
    from .models import Reminder

    now = timezone.now()

    # 1. Атомарно "захоплюємо" пачку нагадувань.
    with transaction.atomic():
        batch = list(
            Reminder.objects
            .select_for_update(skip_locked=True, of=('self',))
            .select_related('note__user')
            .filter(remind_at__lte=now, is_sent=False)
            .order_by('remind_at')[:batch_size]
        )
        if not batch:
            return 0
        Reminder.objects.filter(pk__in=[r.pk for r in batch]).update(is_sent=True)
        for reminder in batch:
            _schedule_next(reminder, now)

    # 2. Надсилаємо листи вже поза транзакцією.
    sent = 0
    for reminder in batch:
        user = reminder.note.user
        if not user.email:
            # Листа надіслати нікуди: нагадування лишається is_sent=True,
            # інакше кожен прогін Beat брав би його знову. Але не мовчки — у лог.
            logger.warning(
                'Нагадування %s не надіслано: у користувача %s немає email',
                reminder.pk, user.pk,
            )
            continue
        try:
            send_mail(
                subject=f'Нагадування: {reminder.note.title}',
                message=reminder.message or f'Час нагадування для «{reminder.note.title}».',
                from_email=settings.DEFAULT_FROM_EMAIL,
                recipient_list=[user.email],
                fail_silently=False,
            )
            sent += 1
        except Exception:
            logger.exception('Не вдалося надіслати нагадування %s', reminder.pk)
            Reminder.objects.filter(pk=reminder.pk).update(is_sent=False)
    return sent


def _schedule_next(reminder, now=None):
    """
    Створює наступне повторюване нагадування.

    - next_at не в минулому: якщо воркер довго не працював, пропущені
      повтори не створюються "пачкою" — беремо найближчий майбутній.
    - get_or_create робить крок ідемпотентним: повторний прогін не створить дубль.
    """
    if reminder.repeat_pattern == 'none':
        return

    from .models import Reminder
    from dateutil.relativedelta import relativedelta

    delta_map = {
        'daily':   relativedelta(days=1),
        'weekly':  relativedelta(weeks=1),
        'monthly': relativedelta(months=1),
    }
    delta = delta_map.get(reminder.repeat_pattern)
    if not delta:
        return

    now = now or timezone.now()
    next_at = reminder.remind_at + delta
    while next_at <= now:
        next_at += delta

    Reminder.objects.get_or_create(
        note=reminder.note,
        remind_at=next_at,
        repeat_pattern=reminder.repeat_pattern,
        defaults={'message': reminder.message, 'is_sent': False},
    )
