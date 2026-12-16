import sqlite3
from pathlib import Path

def connect_db():
    connection = sqlite3.connect(Path(__file__).with_name("hotel.db"))
    connection.execute("PRAGMA foreign_keys = ON")
    return connection

def create_tables():
    connection = connect_db()
    cursor = connection.cursor()

    cursor.execute("""
                   CREATE TABLE IF NOT EXISTS rooms (
                   id INTEGER NOT NULL PRIMARY KEY AUTOINCREMENT,
                   room_number INTEGER NOT NULL,
                   room_type TEXT NOT NULL,
                   price REAL NOT NULL,
                   status TEXT DEFAULT 'Свободен'
                   )
                   """)

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS guests (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            full_name TEXT NOT NULL,
            phone TEXT NOT NULL
        )
    """)

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS bookings (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            room_id INTEGER NOT NULL,
            guest_id INTEGER NOT NULL,
            check_in TEXT NOT NULL,
            check_out TEXT NOT NULL,

            FOREIGN KEY (room_id) REFERENCES rooms(id),
            FOREIGN KEY (guest_id) REFERENCES guests(id)
        )
    """)
    connection.commit()
    connection.close()

def add_room(room_number, room_type, price):
    connection = connect_db()
    cursor = connection.cursor()

    cursor.execute("""
    INSERT INTO rooms (room_number, room_type, price)
    VALUES (?, ?, ?)
    """, (room_number, room_type, price))
    connection.commit()
    connection.close()

def get_rooms():
    connection = connect_db()
    cursor = connection.cursor()

    cursor.execute("SELECT * FROM rooms")

    rooms = cursor.fetchall()

    connection.close()

    return rooms

def update_room(room_id, room_number, room_type, price):
    connection = connect_db()
    cursor = connection.cursor()

    cursor.execute("""
        UPDATE rooms
        SET room_number = ?, room_type = ?, price = ?
        WHERE id = ?
    """, (room_number, room_type, price, room_id))

    connection.commit()
    connection.close()

def delete_room(room_id):
    connection = connect_db()
    cursor = connection.cursor()

    cursor.execute("""
    DELETE FROM rooms
    WHERE id = ?
    """, (room_id,))
    connection.commit()
    connection.close()

def add_guest(full_name, phone):
    connection = connect_db()
    cursor = connection.cursor()

    cursor.execute("""
    INSERT INTO guests (full_name, phone)
    VALUES (?, ?)
    """, (full_name, phone))
    connection.commit()
    connection.close()

def get_guests():
    connection = connect_db()
    cursor = connection.cursor()

    cursor.execute("SELECT * FROM guests")

    guests = cursor.fetchall()

    connection.close()

    return guests

def get_guest_by_id(guest_id):
    connection = connect_db()
    cursor = connection.cursor()

    cursor.execute("""
    SELECT * FROM guests 
    WHERE id = ?
    """, (guest_id,))

    guest = cursor.fetchone()

    connection.close()

    return guest

def room_exists(room_id):
    connection = connect_db()
    cursor = connection.cursor()

    cursor.execute(
        "SELECT id FROM rooms WHERE id = ?",
        (room_id,)
    )

    result = cursor.fetchone()

    connection.close()

    return result is not None

def guest_exists(guest_id):
    connection = connect_db()
    cursor = connection.cursor()

    cursor.execute(
        "SELECT id FROM guests WHERE id = ?",
        (guest_id,)
    )

    result = cursor.fetchone()

    connection.close()

    return result is not None

def check_room_availability(room_id, check_in, check_out):
    return check_room_availability_for_update(room_id, check_in, check_out, None)

def add_booking(room_id, guest_id, check_in, check_out):
    connection = connect_db()
    cursor = connection.cursor()

    cursor.execute("""
        INSERT INTO bookings (
            room_id,
            guest_id,
            check_in,
            check_out
        )
        VALUES (?, ?, ?, ?)
    """, (room_id, guest_id, check_in, check_out))

    connection.commit()
    connection.close()

def get_bookings():
    connection = connect_db()
    cursor = connection.cursor()

    cursor.execute("""
        SELECT
            bookings.id,
            rooms.room_number,
            guests.full_name,
            bookings.check_in,
            bookings.check_out
        FROM bookings
        JOIN rooms ON bookings.room_id = rooms.id
        JOIN guests ON bookings.guest_id = guests.id
        ORDER BY bookings.check_in
    """)


    bookings = cursor.fetchall()

    connection.close()

    return bookings

def delete_booking(booking_id):
    connection = connect_db()
    cursor = connection.cursor()

    cursor.execute("""
    DELETE FROM bookings
    WHERE id = ?
    """, (booking_id,))

    connection.commit()
    connection.close()

def update_guest(guest_id, full_name, phone):
    connection = connect_db()
    cursor = connection.cursor()

    cursor.execute("""
        UPDATE guests
        SET full_name = ?, phone = ?
        WHERE id = ?
    """, (full_name, phone, guest_id))

    connection.commit()
    connection.close()


def delete_guest(guest_id):
    connection = connect_db()
    cursor = connection.cursor()

    cursor.execute("""
        DELETE FROM guests
        WHERE id = ?
    """, (guest_id,))

    connection.commit()
    connection.close()

def check_room_availability_for_update(room_id, check_in, check_out, booking_id):
    connection = connect_db()
    result = connection.execute("""
        SELECT COUNT(*) FROM bookings
        WHERE room_id = ? AND check_in < ? AND check_out > ?
        AND (? IS NULL OR id != ?)
    """, (room_id, check_out, check_in, booking_id, booking_id)).fetchone()[0]
    connection.close()
    return result == 0


def update_booking(booking_id, room_id, guest_id, check_in, check_out):
    connection = connect_db()
    cursor = connection.cursor()

    cursor.execute("""
        UPDATE bookings
        SET room_id = ?,
            guest_id = ?,
            check_in = ?,
            check_out = ?
        WHERE id = ?
    """, (room_id, guest_id, check_in, check_out, booking_id))

    connection.commit()
    connection.close()

def get_statistics():
    connection = connect_db()
    cursor = connection.cursor()

    cursor.execute("SELECT COUNT(*) FROM rooms")
    total_rooms = cursor.fetchone()[0]

    cursor.execute("SELECT COUNT(*) FROM guests")
    total_guests = cursor.fetchone()[0]

    cursor.execute("SELECT COUNT(*) FROM bookings")
    total_bookings = cursor.fetchone()[0]

    cursor.execute("""
        SELECT COUNT(*)
        FROM bookings
        WHERE date(check_in) <= date('now', 'localtime')
        AND date(check_out) > date('now', 'localtime')
    """)
    active_bookings = cursor.fetchone()[0]

    cursor.execute("""
        SELECT COALESCE(
            SUM(
                (julianday(bookings.check_out) -
                 julianday(bookings.check_in)) * rooms.price
            ),
            0
        )
        FROM bookings
        JOIN rooms ON bookings.room_id = rooms.id
    """)
    total_revenue = cursor.fetchone()[0]

    connection.close()

    return {
        "total_rooms": total_rooms,
        "total_guests": total_guests,
        "total_bookings": total_bookings,
        "active_bookings": active_bookings,
        "total_revenue": total_revenue
    }

