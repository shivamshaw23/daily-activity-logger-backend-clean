from django.contrib import admin
from django.contrib.auth.admin import UserAdmin as BaseUserAdmin
from .models import User, EmergencyContact, EmergencyMessage


class EmergencyContactInline(admin.TabularInline):
    model = EmergencyContact
    extra = 0
    max_num = 4
    readonly_fields = ('id', 'created_at', 'updated_at')


class UserAdmin(BaseUserAdmin):
    list_display = ('username', 'email', 'gender', 'is_staff')
    fieldsets = BaseUserAdmin.fieldsets + (
        ('Demographics', {'fields': ('gender',)}),
    )
    add_fieldsets = BaseUserAdmin.add_fieldsets + (
        ('Demographics', {'fields': ('gender',)}),
    )
    class EmergencyMessageInline(admin.TabularInline):
        model = EmergencyMessage
        extra = 0
        max_num = 5
        readonly_fields = ("id", "created_at", "updated_at")

    inlines = [EmergencyContactInline, EmergencyMessageInline]


admin.site.register(User, UserAdmin)
admin.site.register(EmergencyContact)
admin.site.register(EmergencyMessage)
