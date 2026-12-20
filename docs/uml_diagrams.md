# Sơ đồ Thiết kế Hướng đối tượng (UML Diagrams)

# 1. UML Class Diagram

```mermaid
classDiagram
    class Person {
        <<abstract>>
        -str id
        -str name
        -str phone
        -str email
        +get_role()* str
    }
    class Tourist {
        -str id_number
        -str nationality
        +get_role() str
        +to_dict() dict
        +from_dict(data) Tourist
    }
    class TourGuide {
        -list languages
        -int experience_years
        -list schedule
        +get_role() str
        +is_available(start, end) bool
        +add_assignment(tour_id, start, end)
        +remove_assignment(tour_id)
    }
    Person <|-- Tourist
    Person <|-- TourGuide

    class BasePartner {
        <<abstract>>
        -str id
        -str name
        -int price
        -bool is_available
        +calculate_cost(num_people, nights)* int
    }
    class Hotel {
        -int stars
        -int rooms
        +calculate_cost(num_people, nights) int
    }
    class Transport {
        -str vehicle_type
        -int capacity
        +calculate_cost(num_people, nights) int
    }
    BasePartner <|-- Hotel
    BasePartner <|-- Transport

    class DayPlan {
        +int day_number
        +str title
        -list~str~ activities
        +add_activity(activity)
        +to_dict() dict
        +from_dict(data) DayPlan
    }
    class Itinerary {
        -list~DayPlan~ days
        +add_day(day)
        +update_day(day_number, title, activities)
        +remove_day(day_number)
        +get_day(day_number) DayPlan
        +total_days() int
    }
    Itinerary *-- DayPlan

    class TourPackage {
        -str id
        -str name
        -str destination
        -date start_date
        -date end_date
        -int base_price
        -int max_capacity
        -Itinerary itinerary
        -str guide_id
        -list~str~ partner_ids
        +nights() int
        +available_seats(booked) int
        +get_status(booked, today) TourStatus
        +calculate_price(num_people, partners) int
        +assign_guide(guide_id)
        +add_partner(partner_id)
    }
    TourPackage *-- Itinerary
    TourPackage o-- BasePartner : partner_ids
    TourPackage --> TourGuide : guide_id

    class Payment {
        +int amount
        +str method
        +datetime paid_at
        +to_dict() dict
        +from_dict(data) Payment
    }
    class Booking {
        -str id
        -str tourist_id
        -str tour_id
        -int num_people
        -int total_price
        -BookingStatus status
        -list~Payment~ payments
        -int refunded
        +paid_amount() int
        +payment_status() PaymentStatus
        +add_payment(payment)
        +cancel(refund_rate) int
    }
    Booking *-- Payment
    Booking --> Tourist : tourist_id
    Booking --> TourPackage : tour_id
```

# 2. Sequence Diagram: Luồng đặt tour 

```mermaid
sequenceDiagram
    actor Admin
    participant UI as BookingMenu
    participant BS as BookingService
    participant TR as TouristRepo
    participant TPR as TourRepo
    participant PS as PartnerService
    participant T as TourPackage
    participant BR as BookingRepo

    Admin->>UI: Nhập mã khách, mã tour, số người
    UI->>BS: create_booking(tourist_id, tour_id, num_people)
    BS->>TR: get(tourist_id)
    BS->>TPR: get(tour_id)
    BS->>BS: Kiểm tra ngày đi và booked_seats(tour_id)
    BS->>PS: get_by_ids(T.partner_ids)
    BS->>T: calculate_price(num_people, partners)
    T-->>BS: total_price
    BS->>BR: add(Booking PENDING)
    BS-->>UI: Booking
    UI-->>Admin: Hiển thị mã booking và tổng tiền
```

# 3. Sequence Diagram: Luồng hủy booking & hoàn tiền

```mermaid
sequenceDiagram
    actor Admin
    participant UI as BookingMenu
    participant BS as BookingService
    participant BR as BookingRepo
    participant TPR as TourRepo
    participant B as Booking

    Admin->>UI: Nhập mã booking cần hủy
    UI->>BS: cancel_booking(booking_id, today)
    BS->>BR: get(booking_id)
    BS->>TPR: get(B.tour_id)
    BS->>BS: Tính days_until_departure = start_date - today
    alt days_until_departure <= 0
        BS-->>UI: Ném ValidationError (Không cho hủy)
    else days_until_departure >= 7
        BS->>B: cancel(1.0)
    else 1 <= days_until_departure < 7
        BS->>B: cancel(0.5)
    end
    B-->>BS: refund_amount
    BS->>BR: update(B)
    BS-->>UI: (Booking CANCELLED, refund_amount)
    UI-->>Admin: Hiển thị số tiền hoàn trả
```

# 4. Sequence Diagram: Luồng phân công hướng dẫn viên vào tour

```mermaid
sequenceDiagram
    actor Admin
    participant UI as TourMenu
    participant TS as TourService
    participant TPR as TourRepo
    participant GS as GuideService
    participant GR as GuideRepo
    participant G as TourGuide
    participant T as TourPackage

    Admin->>UI: Nhập mã tour, mã HDV
    UI->>TS: assign_guide(tour_id, guide_id)
    TS->>TPR: get(tour_id)
    TS->>TS: Kiểm tra tour chưa khởi hành
    TS->>GS: is_available(guide_id, T.start_date, T.end_date)
    GS->>GR: get(guide_id)
    GS->>G: is_available(start, end)
    alt Bị trùng lịch
        TS-->>UI: Ném GuideConflictError
    else Hợp lệ
        TS->>GS: assign(guide_id, T.id, T.start_date, T.end_date)
        GS->>G: add_assignment(tour_id, start, end)
        GS->>GR: update(G)
        opt Đã có HDV cũ
            TS->>GS: release(old_guide_id, T.id)
            GS->>GR: update(old_guide)
        end
        TS->>T: assign_guide(guide_id)
        TS->>TPR: update(T)
        TS-->>UI: TourPackage
    end
```
