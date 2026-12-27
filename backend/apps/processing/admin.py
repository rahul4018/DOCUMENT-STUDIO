from django.contrib import admin

from apps.processing.models import IdempotencyRecord, JobEvent, ProcessingJob


class JobEventInline(admin.TabularInline):
    model = JobEvent
    extra = 0


@admin.register(ProcessingJob)
class ProcessingJobAdmin(admin.ModelAdmin):
    list_display = ("id", "tool_id", "status", "owner", "created_at")
    list_filter = ("status", "tool_id")
    inlines = [JobEventInline]


@admin.register(IdempotencyRecord)
class IdempotencyRecordAdmin(admin.ModelAdmin):
    list_display = ("key", "owner", "operation", "created_at")
