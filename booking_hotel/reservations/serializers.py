from rest_framework import serializers
from .models import Hotel, Room, Reservation
from django.utils import timezone

class HotelSerializer(serializers.ModelSerializer):
    class Meta:
        model = Hotel
        fields = ['id', 'name', 'city', 'address', 'stars']
        read_only_fields = ['id']

class RoomSerializer(serializers.ModelSerializer):
    hotel_name = serializers.CharField(source='hotel.name', read_only=True)
    hotel_city = serializers.CharField(source='hotel.city', read_only=True)
    
    class Meta:
        model = Room
        fields = ['id', 'room_number', 'hotel', 'hotel_name', 'hotel_city', 
                 'capacity', 'price_per_night', 'status']
        read_only_fields = ['id']
    
    def validate_room_number(self, value):
        hotel_id = self.initial_data.get('hotel')
        if hotel_id and Room.objects.filter(hotel_id=hotel_id, room_number=value).exists():
            if not self.instance or self.instance.room_number != value:
                raise serializers.ValidationError("این شماره اتاق در هتل انتخاب شده قبلاً ثبت شده است.")
        return value

class ReservationSerializer(serializers.ModelSerializer):
    room_number = serializers.CharField(source='room.room_number', read_only=True)
    hotel_name = serializers.CharField(source='room.hotel.name', read_only=True)
    total_price = serializers.SerializerMethodField()
    
    class Meta:
        model = Reservation
        fields = ['id', 'customer_name', 'phone_number', 'check_in_date', 
                 'check_out_date', 'room', 'room_number', 'hotel_name', 
                 'created_at', 'total_price']
        read_only_fields = ['id', 'created_at', 'total_price']
    
    def get_total_price(self, obj):
        if obj.check_in_date and obj.check_out_date:
            days = (obj.check_out_date - obj.check_in_date).days
            return days * obj.room.price_per_night
        return 0
    
    def validate(self, data):
        if data['check_out_date'] <= data['check_in_date']:
            raise serializers.ValidationError({
                "check_out_date": "تاریخ خروج باید بعد از تاریخ ورود باشد."
            })
        
        if data['check_in_date'] < timezone.now().date():
            raise serializers.ValidationError({
                "check_in_date": "تاریخ ورود نمی‌تواند در گذشته باشد."
            })
        
        room = data['room']
        if room.status != 'available':
            raise serializers.ValidationError({
                "room": "این اتاق در حال حاضر قابل رزرو نیست."
            })
        
        conflicting_reservations = Reservation.objects.filter(
            room=room,
            check_in_date__lt=data['check_out_date'],
            check_out_date__gt=data['check_in_date']
        )
        
        if self.instance:
            conflicting_reservations = conflicting_reservations.exclude(pk=self.instance.pk)
        
        if conflicting_reservations.exists():
            raise serializers.ValidationError({
                "room": "این اتاق در بازه زمانی انتخابی رزرو شده است."
            })
        
        return data
    
    def create(self, validated_data):
        reservation = Reservation.objects.create(**validated_data)
        reservation.room.status = 'reserved'
        reservation.room.save()
        return reservation
    
    def update(self, instance, validated_data):
        old_room = instance.room
        new_room = validated_data.get('room', instance.room)
        
        instance = super().update(instance, validated_data)
        
        if old_room != new_room:
            old_room.status = 'available'
            old_room.save()
            new_room.status = 'reserved'
            new_room.save()
        
        return instance