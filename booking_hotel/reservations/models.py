from django.db import models
from django.core.exceptions import ValidationError

class Hotel(models.Model):
    name = models.CharField(max_length=200, verbose_name="نام هتل")
    city = models.CharField(max_length=100, verbose_name="شهر")
    address = models.TextField(verbose_name="آدرس")
    stars = models.IntegerField(
        verbose_name="تعداد ستاره‌ها",
        choices=[(1, '1 ستاره'), (2, '2 ستاره'), (3, '3 ستاره'), 
                (4, '4 ستاره'), (5, '5 ستاره')]
    )
    
    class Meta:
        verbose_name = 'هتل'
        verbose_name_plural = 'هتل‌ها'
        ordering = ['name']
    
    def __str__(self):
        return f"{self.name} - {self.city} ({self.stars} ستاره)"

class Room(models.Model):
    STATUS_CHOICES = [
        ('available', 'قابل رزرو'),
        ('reserved', 'رزرو شده'),
        ('maintenance', 'در تعمیر و نگهداری'),
    ]
    
    hotel = models.ForeignKey(
        Hotel, 
        on_delete=models.CASCADE, 
        related_name='rooms',
        verbose_name="هتل"
    )
    room_number = models.CharField(max_length=10, verbose_name="شماره اتاق")
    capacity = models.IntegerField(verbose_name="ظرفیت")
    price_per_night = models.DecimalField(
        max_digits=10, 
        decimal_places=2,
        verbose_name="قیمت هر شب"
    )
    status = models.CharField(
        max_length=20, 
        choices=STATUS_CHOICES, 
        default='available',
        verbose_name="وضعیت"
    )
    
    class Meta:
        unique_together = ['hotel', 'room_number']
        verbose_name = 'اتاق'
        verbose_name_plural = 'اتاق‌ها'
    
    def is_available_between(self, check_in, check_out):
        conflicting_reservations = self.reservations.filter(
            check_in_date__lt=check_out,
            check_out_date__gt=check_in
        )
        return not conflicting_reservations.exists() and self.status == 'available'
    
    def __str__(self):
        return f"اتاق {self.room_number} - هتل {self.hotel.name}"

class Reservation(models.Model):
    customer_name = models.CharField(max_length=200, verbose_name="نام مشتری")
    phone_number = models.CharField(max_length=15, verbose_name="شماره تماس")
    check_in_date = models.DateField(verbose_name="تاریخ ورود")
    check_out_date = models.DateField(verbose_name="تاریخ خروج")
    room = models.ForeignKey(
        Room, 
        on_delete=models.CASCADE, 
        related_name='reservations',
        verbose_name="اتاق"
    )
    created_at = models.DateTimeField(auto_now_add=True, verbose_name="تاریخ ایجاد")
    
    def clean(self):
        if self.check_out_date <= self.check_in_date:
            raise ValidationError('تاریخ خروج باید بعد از تاریخ ورود باشد.')
        
        conflicting_reservations = Reservation.objects.filter(
            room=self.room,
            check_in_date__lt=self.check_out_date,
            check_out_date__gt=self.check_in_date
        ).exclude(pk=self.pk)
        
        if conflicting_reservations.exists():
            raise ValidationError('این اتاق در بازه زمانی انتخابی رزرو شده است.')
    
    def save(self, *args, **kwargs):
        self.clean()
        is_new = self.pk is None
        
        if is_new and self.room.status != 'available':
            raise ValidationError('این اتاق در حال حاضر قابل رزرو نیست.')
        
        super().save(*args, **kwargs)
        
        if is_new:
            self.room.status = 'reserved'
            self.room.save()
    
    def delete(self, *args, **kwargs):
        room = self.room
        super().delete(*args, **kwargs)
        if not Reservation.objects.filter(room=room).exists():
            room.status = 'available'
            room.save()
    
    def __str__(self):
        return f"رزرو {self.id} - {self.customer_name} - اتاق {self.room.room_number}"