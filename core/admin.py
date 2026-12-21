from django.contrib import admin

from .models import (ApplicationPack, ApplicationTracker, DocumentVault,
                     Notification, Opportunity, Profile)


@admin.register(Opportunity)
class OpportunityAdmin(admin.ModelAdmin):
    list_display = ["title", "kind", "country", "funding_type", "deadline",
                    "verification_status", "source_type", "last_verified"]
    list_filter = ["kind", "funding_type", "verification_status", "source_type", "country"]
    search_fields = ["title", "organisation"]


admin.site.register(Profile)
admin.site.register(Notification)
admin.site.register(DocumentVault)
admin.site.register(ApplicationTracker)
admin.site.register(ApplicationPack)
