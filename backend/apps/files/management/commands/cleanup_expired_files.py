from django.core.management.base import BaseCommand
from django.utils import timezone

from apps.files.models import StoredFile
from apps.files.services import absolute_path


class Command(BaseCommand):
    help = "Delete expired stored files from disk and mark them deleted."

    def handle(self, *args, **options):
        now = timezone.now()
        qs = StoredFile.objects.filter(deleted_at__isnull=True, expires_at__lt=now)
        removed = 0
        for record in qs.iterator():
            path = absolute_path(record)
            try:
                if path.exists():
                    path.unlink()
            except OSError:
                pass
            record.deleted_at = now
            record.save(update_fields=["deleted_at"])
            removed += 1
        self.stdout.write(self.style.SUCCESS(f"Cleaned {removed} expired file(s)."))
