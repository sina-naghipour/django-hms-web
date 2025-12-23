import random
from django.core.management.base import BaseCommand
from django.utils import timezone
from faker import Faker
from reservations.models import Hotel, Room, Reservation
import decimal

class Command(BaseCommand):
    help = 'تولید داده‌های تستی برای سیستم رزرو هتل'
    
    def add_arguments(self, parser):
        parser.add_argument(
            '--hotels',
            type=int,
            default=5,
            help='تعداد هتل‌هایی که باید تولید شوند (پیش‌فرض: 5)',
        )
        parser.add_argument(
            '--rooms-per-hotel',
            type=int,
            default=10,
            help='تعداد اتاق در هر هتل (پیش‌فرض: 10)',
        )
        parser.add_argument(
            '--reservations',
            type=int,
            default=20,
            help='تعداد رزروهایی که باید تولید شوند (پیش‌فرض: 20)',
        )
        parser.add_argument(
            '--clear',
            action='store_true',
            help='حذف همه داده‌های موجود قبل از تولید داده‌های جدید',
        )
    
    def handle(self, *args, **options):
        fake = Faker('fa_IR')  # استفاده از زبان فارسی
        
        # حذف داده‌های موجود اگر گزینه clear انتخاب شده باشد
        if options['clear']:
            self.stdout.write(self.style.WARNING('حذف داده‌های موجود...'))
            Reservation.objects.all().delete()
            Room.objects.all().delete()
            Hotel.objects.all().delete()
            self.stdout.write(self.style.SUCCESS('✓ همه داده‌های موجود حذف شدند.'))
        
        hotels_count = options['hotels']
        rooms_per_hotel = options['rooms_per_hotel']
        reservations_count = options['reservations']
        
        # شهرهای مختلف ایران
        iran_cities = ['تهران', 'مشهد', 'اصفهان', 'شیراز', 'تبریز', 'کرج', 'قم', 'اهواز', 'کرمانشاه', 'ارومیه']
        
        self.stdout.write(self.style.SUCCESS(f'تولید {hotels_count} هتل...'))
        
        # ایجاد هتل‌ها
        hotels = []
        for i in range(hotels_count):
            city = random.choice(iran_cities)
            stars = random.randint(3, 5)  # هتل‌های ۳ تا ۵ ستاره
            
            hotel = Hotel.objects.create(
                name=f"هتل {fake.company()}",
                city=city,
                address=fake.address(),
                stars=stars
            )
            hotels.append(hotel)
            
            self.stdout.write(f'  ✓ هتل "{hotel.name}" در {city} ({stars} ستاره) ایجاد شد.')
        
        self.stdout.write(self.style.SUCCESS(f'\nتولید {rooms_per_hotel} اتاق برای هر هتل...'))
        
        # ایجاد اتاق‌ها برای هر هتل
        rooms = []
        for hotel in hotels:
            for j in range(rooms_per_hotel):
                # تعیین ظرفیت و قیمت بر اساس ستاره هتل
                if hotel.stars == 5:
                    capacity = random.choice([2, 3, 4])
                    price = decimal.Decimal(random.uniform(800000, 2000000))
                elif hotel.stars == 4:
                    capacity = random.choice([2, 3])
                    price = decimal.Decimal(random.uniform(500000, 1200000))
                else:  # 3 ستاره
                    capacity = random.choice([1, 2, 3])
                    price = decimal.Decimal(random.uniform(300000, 800000))
                
                room = Room.objects.create(
                    hotel=hotel,
                    room_number=f"{random.randint(100, 500)}",
                    capacity=capacity,
                    price_per_night=price,
                    status=random.choice(['available', 'available', 'available', 'maintenance'])
                )
                rooms.append(room)
            
            self.stdout.write(f'  ✓ {rooms_per_hotel} اتاق برای هتل "{hotel.name}" ایجاد شد.')
        
        self.stdout.write(self.style.SUCCESS(f'\nتولید {reservations_count} رزرو...'))
        
        # ایجاد رزروها
        reserved_rooms = []  # لیست اتاق‌های رزرو شده
        
        for i in range(reservations_count):
            # انتخاب یک اتاق قابل دسترس
            available_rooms = [room for room in rooms if room.status == 'available' and room not in reserved_rooms]
            
            if not available_rooms:
                self.stdout.write(self.style.WARNING(f'  ✗ اتاق قابل دسترس برای رزرو {i+1} وجود ندارد. متوقف کردن...'))
                break
            
            room = random.choice(available_rooms)
            reserved_rooms.append(room)
            
            # تاریخ‌های رزرو (از امروز تا ۶۰ روز آینده)
            days_from_now = random.randint(1, 60)
            check_in = timezone.now().date() + timezone.timedelta(days=days_from_now)
            stay_duration = random.randint(1, 7)  # اقامت ۱ تا ۷ روز
            check_out = check_in + timezone.timedelta(days=stay_duration)
            
            reservation = Reservation.objects.create(
                customer_name=fake.name(),
                phone_number=fake.phone_number()[:15],
                check_in_date=check_in,
                check_out_date=check_out,
                room=room
            )
            
            self.stdout.write(f'  ✓ رزرو {i+1}: {reservation.customer_name} - اتاق {room.room_number} - {check_in} تا {check_out}')
        
        # نمایش آمار نهایی
        self.stdout.write(self.style.SUCCESS('\n' + '='*50))
        self.stdout.write(self.style.SUCCESS('آمار نهایی تولید داده‌ها:'))
        self.stdout.write(self.style.SUCCESS(f'تعداد هتل‌ها: {Hotel.objects.count()}'))
        self.stdout.write(self.style.SUCCESS(f'تعداد اتاق‌ها: {Room.objects.count()}'))
        self.stdout.write(self.style.SUCCESS(f'تعداد رزروها: {Reservation.objects.count()}'))
        
        # آمار وضعیت اتاق‌ها
        available_rooms = Room.objects.filter(status='available').count()
        reserved_rooms = Room.objects.filter(status='reserved').count()
        maintenance_rooms = Room.objects.filter(status='maintenance').count()
        
        self.stdout.write(self.style.SUCCESS(f'\nوضعیت اتاق‌ها:'))
        self.stdout.write(self.style.SUCCESS(f'  - قابل رزرو: {available_rooms}'))
        self.stdout.write(self.style.SUCCESS(f'  - رزرو شده: {reserved_rooms}'))
        self.stdout.write(self.style.SUCCESS(f'  - در تعمیر: {maintenance_rooms}'))
        
        self.stdout.write(self.style.SUCCESS('\n✓ تولید داده‌ها با موفقیت انجام شد!'))