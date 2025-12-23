from django.contrib import admin
from django.utils.html import format_html
from .models import Hotel, Room, Reservation

@admin.register(Hotel)
class HotelAdmin(admin.ModelAdmin):
    list_display = ['name', 'city', 'stars', 'address_preview']
    list_filter = ['city', 'stars']
    search_fields = ['name', 'city', 'address']
    list_per_page = 20
    
    def address_preview(self, obj):
        if len(obj.address) > 50:
            return f"{obj.address[:50]}..."
        return obj.address
    address_preview.short_description = 'آدرس'

@admin.register(Room)
class RoomAdmin(admin.ModelAdmin):
    list_display = ['room_number', 'hotel_name', 'capacity', 'price_per_night', 
                   'status_display', 'is_available', 'status']
    list_filter = ['hotel__name', 'status', 'capacity']
    search_fields = ['room_number', 'hotel__name']
    list_editable = ['status']
    list_per_page = 30
    
    def formfield_for_foreignkey(self, db_field, request, **kwargs):
        if db_field.name == "hotel":
            kwargs["queryset"] = Hotel.objects.all().order_by('name')
            kwargs['empty_label'] = '--- هتل را انتخاب کنید ---'
        return super().formfield_for_foreignkey(db_field, request, **kwargs)
    
    def get_form(self, request, obj=None, **kwargs):
        form = super().get_form(request, obj, **kwargs)
        form.base_fields['hotel'].widget.can_add_related = False
        form.base_fields['hotel'].widget.can_change_related = False
        form.base_fields['hotel'].widget.can_delete_related = False
        form.base_fields['hotel'].widget.can_view_related = False
        return form
    
    def hotel_name(self, obj):
        return obj.hotel.name
    hotel_name.short_description = 'نام هتل'
    hotel_name.admin_order_field = 'hotel__name'
    
    def status_display(self, obj):
        status_colors = {
            'available': 'green',
            'reserved': 'red',
            'maintenance': 'orange'
        }
        status_text = {
            'available': 'قابل رزرو',
            'reserved': 'رزرو شده',
            'maintenance': 'در تعمیر'
        }
        color = status_colors.get(obj.status, 'gray')
        return format_html(
            '<span style="color: {}; font-weight: bold;">● {}</span>',
            color,
            status_text.get(obj.status, obj.status)
        )
    status_display.short_description = 'وضعیت'
    
    def is_available(self, obj):
        return obj.status == 'available'
    is_available.short_description = 'آزاد'
    is_available.boolean = True
    
    fieldsets = (
        ('اطلاعات اصلی', {
            'fields': ('hotel', 'room_number', 'status')
        }),
        ('جزئیات اتاق', {
            'fields': ('capacity', 'price_per_night'),
            'classes': ('collapse',)
        }),
    )

@admin.register(Reservation)
class ReservationAdmin(admin.ModelAdmin):
    list_display = ['customer_name', 'phone_number', 'room_info', 
                   'check_in_date', 'check_out_date', 'stay_duration',
                   'created_at_formatted']
    list_filter = ['check_in_date', 'room__hotel__name', 'room__status', 'created_at']
    search_fields = ['customer_name', 'phone_number', 'room__room_number']
    date_hierarchy = 'check_in_date'
    list_per_page = 30
    
    readonly_fields = ['created_at', 'total_price']
    
    def formfield_for_foreignkey(self, db_field, request, **kwargs):
        if db_field.name == "room":
            kwargs["queryset"] = Room.objects.filter(status='available')
        return super().formfield_for_foreignkey(db_field, request, **kwargs)
    
    def get_form(self, request, obj=None, **kwargs):
        form = super().get_form(request, obj, **kwargs)
        if 'room' in form.base_fields:
            form.base_fields['room'].widget.can_add_related = False
            form.base_fields['room'].widget.can_change_related = False
            form.base_fields['room'].widget.can_delete_related = False
        return form
    
    def room_info(self, obj):
        return format_html(
            '<strong>{} </strong><br><small>هتل: {}</small>',
            obj.room.room_number,
            obj.room.hotel.name
        )
    room_info.short_description = 'اتاق'
    room_info.admin_order_field = 'room__room_number'
    
    def stay_duration(self, obj):
        if obj.check_in_date and obj.check_out_date:
            days = (obj.check_out_date - obj.check_in_date).days
            return f"{days} شب"
        return "-"
    stay_duration.short_description = 'مدت اقامت'
    
    def created_at_formatted(self, obj):
        return obj.created_at.strftime("%Y-%m-%d %H:%M")
    created_at_formatted.short_description = 'تاریخ رزرو'
    created_at_formatted.admin_order_field = 'created_at'
    
    def total_price(self, obj):
        if obj.check_in_date and obj.check_out_date:
            days = (obj.check_out_date - obj.check_in_date).days
            return f"{days * obj.room.price_per_night:,} ریال"
        return "-"
    total_price.short_description = 'قیمت کل'
    
    fieldsets = (
        ('اطلاعات مشتری', {
            'fields': ('customer_name', 'phone_number')
        }),
        ('جزئیات رزرو', {
            'fields': ('room', 'check_in_date', 'check_out_date')
        }),
        ('اطلاعات سیستم', {
            'fields': ('created_at', 'total_price'),
            'classes': ('collapse',)
        }),
    )