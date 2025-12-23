from django.shortcuts import render, get_object_or_404
from django.views.generic import ListView, DetailView
from rest_framework import viewsets, status
from rest_framework.decorators import action
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticatedOrReadOnly
from django_filters.rest_framework import DjangoFilterBackend
from .models import Hotel, Room, Reservation
from .serializers import HotelSerializer, RoomSerializer, ReservationSerializer

class HotelListView(ListView):
    model = Hotel
    template_name = 'reservations/hotel_list.html'
    context_object_name = 'hotels'
    
    def get_queryset(self):
        city = self.request.GET.get('city')
        if city:
            return Hotel.objects.filter(city__icontains=city)
        return Hotel.objects.all()
    
    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['cities'] = Hotel.objects.values_list('city', flat=True).distinct()
        return context

class RoomDetailView(DetailView):
    model = Room
    template_name = 'reservations/room_detail.html'
    context_object_name = 'room'
    
    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        room = self.get_object()
        context['similar_rooms'] = Room.objects.filter(
            hotel=room.hotel
        ).exclude(id=room.id)[:4]
        return context

def hotel_rooms_view(request, hotel_id):
    hotel = get_object_or_404(Hotel, id=hotel_id)
    rooms = Room.objects.filter(hotel=hotel)
    
    status = request.GET.get('status')
    if status:
        rooms = rooms.filter(status=status)
    
    capacity = request.GET.get('capacity')
    if capacity:
        rooms = rooms.filter(capacity__gte=int(capacity))
    
    context = {
        'hotel': hotel,
        'rooms': rooms,
        'room_status_choices': Room.STATUS_CHOICES,
    }
    return render(request, 'reservations/hotel_rooms.html', context)

class HotelViewSet(viewsets.ModelViewSet):
    queryset = Hotel.objects.all()
    serializer_class = HotelSerializer
    permission_classes = [IsAuthenticatedOrReadOnly]
    filter_backends = [DjangoFilterBackend]
    filterset_fields = ['city', 'stars']
    
    @action(detail=True, methods=['get'])
    def rooms(self, request, pk=None):
        hotel = self.get_object()
        rooms = hotel.rooms.all()
        serializer = RoomSerializer(rooms, many=True)
        return Response(serializer.data)

class RoomViewSet(viewsets.ModelViewSet):
    queryset = Room.objects.all()
    serializer_class = RoomSerializer
    permission_classes = [IsAuthenticatedOrReadOnly]
    filter_backends = [DjangoFilterBackend]
    filterset_fields = ['hotel', 'status', 'capacity']
    
    def get_queryset(self):
        queryset = Room.objects.all()
        hotel_id = self.request.query_params.get('hotel_id')
        status = self.request.query_params.get('status')
        
        if hotel_id:
            queryset = queryset.filter(hotel_id=hotel_id)
        
        if status:
            queryset = queryset.filter(status=status)
        
        return queryset
    
    @action(detail=True, methods=['get'])
    def availability(self, request, pk=None):
        room = self.get_object()
        check_in = request.query_params.get('check_in')
        check_out = request.query_params.get('check_out')
        
        if not check_in or not check_out:
            return Response({
                "error": "هر دو پارامتر check_in و check_out ضروری هستند."
            }, status=status.HTTP_400_BAD_REQUEST)
        
        from django.utils.dateparse import parse_date
        check_in_date = parse_date(check_in)
        check_out_date = parse_date(check_out)
        
        if not check_in_date or not check_out_date:
            return Response({
                "error": "فرمت تاریخ نامعتبر است. فرمت صحیح: YYYY-MM-DD"
            }, status=status.HTTP_400_BAD_REQUEST)
        
        is_available = room.is_available_between(check_in_date, check_out_date)
        
        return Response({
            "room_id": room.id,
            "room_number": room.room_number,
            "hotel": room.hotel.name,
            "check_in": check_in_date,
            "check_out": check_out_date,
            "is_available": is_available,
            "price_per_night": room.price_per_night,
            "total_price": (check_out_date - check_in_date).days * room.price_per_night if is_available else None
        })

class ReservationViewSet(viewsets.ModelViewSet):
    queryset = Reservation.objects.all()
    serializer_class = ReservationSerializer
    permission_classes = [IsAuthenticatedOrReadOnly]
    filter_backends = [DjangoFilterBackend]
    filterset_fields = ['room', 'check_in_date', 'check_out_date']
    
    def get_queryset(self):
        queryset = Reservation.objects.all()
        customer_name = self.request.query_params.get('customer_name')
        room_id = self.request.query_params.get('room_id')
        
        if customer_name:
            queryset = queryset.filter(customer_name__icontains=customer_name)
        
        if room_id:
            queryset = queryset.filter(room_id=room_id)
        
        return queryset
    
    def destroy(self, request, *args, **kwargs):
        instance = self.get_object()
        room = instance.room
        self.perform_destroy(instance)
        
        if not Reservation.objects.filter(room=room).exists():
            room.status = 'available'
            room.save()
        
        return Response(status=status.HTTP_204_NO_CONTENT)