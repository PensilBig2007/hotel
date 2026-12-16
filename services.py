from datetime import datetime

from database import (
    add_guest,
    get_guests,
    get_guest_by_id,
    room_exists,
    guest_exists,
    check_room_availability,
    add_booking,
    delete_booking,
    check_room_availability_for_update,
    update_booking as update_booking_db
)

def register_guest(full_name, phone):
    if not full_name.strip():
        raise ValueError("Введите ФИО гостя")

    if not phone.strip():
        raise ValueError("Введите номер телефона")

    add_guest(full_name, phone)

def show_guests():
    return get_guests()

def find_guest(guest_id):
    return get_guest_by_id(guest_id)

def create_booking(room_id, guest_id, check_in, check_out):

    if not room_exists(room_id):
        raise ValueError("Такого номера не существует")

    if not guest_exists(guest_id):
        raise ValueError("Такого гостя не существует")

    try:
        date_in = datetime.strptime(check_in, "%Y-%m-%d")
        date_out = datetime.strptime(check_out, "%Y-%m-%d")
    except ValueError:
        raise ValueError("Неверный формат даты. Используйте ГГГГ-ММ-ДД")

    if date_in >= date_out:
        raise ValueError("Дата выезда должна быть позже даты заселения")

    if not check_room_availability(room_id, check_in, check_out):
        raise ValueError("Этот номер уже забронирован на выбранные даты")

    add_booking(room_id, guest_id, check_in, check_out)

def cancel_booking(booking_id):
    if booking_id <= 0:
        raise ValueError("Неккоректный номер бронирования")

    delete_booking(booking_id)

def edit_booking(booking_id, room_id, guest_id, check_in, check_out):
    if booking_id <= 0:
        raise ValueError("Некорректный номер бронирования")

    if not room_exists(room_id):
        raise ValueError("Такого номера не существует")

    if not guest_exists(guest_id):
        raise ValueError("Такого гостя не существует")

    try:
        date_in = datetime.strptime(check_in, "%Y-%m-%d")
        date_out = datetime.strptime(check_out, "%Y-%m-%d")
    except ValueError:
        raise ValueError("Неверный формат даты. Используйте ГГГГ-ММ-ДД")

    if date_in >= date_out:
        raise ValueError("Дата выезда должна быть позже даты заселения")

    if not check_room_availability_for_update(
        room_id,
        check_in,
        check_out,
        booking_id
    ):
        raise ValueError("Этот номер уже забронирован на выбранные даты")

    update_booking_db(
        booking_id,
        room_id,
        guest_id,
        check_in,
        check_out
    )