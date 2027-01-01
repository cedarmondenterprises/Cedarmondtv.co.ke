import threading,signal
from datetime import timedelta
from django.core.management.base import BaseCommand
from django.utils import timezone
from news.models import BackupSettings
from news.backup import send_backup_everywhere
class Command(BaseCommand):
    help='Send full site backup every 24 hours when enabled in admin.'
    def handle(self,*a,**o):
        stop=threading.Event(); signal.signal(signal.SIGTERM,lambda *x:stop.set()); signal.signal(signal.SIGINT,lambda *x:stop.set())
        while not stop.is_set():
            cfg=BackupSettings.objects.first()
            if cfg and cfg.enabled and (not cfg.last_backup_at or timezone.now()-cfg.last_backup_at>=timedelta(hours=cfg.interval_hours)):
                try:
                    cfg.last_status=send_backup_everywhere(cfg); cfg.last_backup_at=timezone.now()
                except Exception as e: cfg.last_status=f'Failed: {e}'[:500]
                cfg.save(update_fields=['last_backup_at','last_status'])
            stop.wait(300)
