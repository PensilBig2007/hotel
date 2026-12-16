import sqlite3
import tkinter as tk
from tkinter import messagebox, ttk

from database import add_room, delete_guest, delete_room, get_bookings, get_rooms, get_statistics, update_guest, update_room
from services import cancel_booking, create_booking, edit_booking, register_guest, show_guests


def create_window():
    root = tk.Tk()
    root.title('Система бронирования гостиницы')
    root.geometry('1000x700')
    tabs = ttk.Notebook(root)
    tabs.pack(fill='both', expand=True, padx=10, pady=10)
    pages = {}
    for name in ('Номера', 'Гости', 'Бронирования', 'Статистика'):
        pages[name] = ttk.Frame(tabs)
        tabs.add(pages[name], text=name)

    def buttons(parent, items):
        frame = ttk.Frame(parent)
        frame.pack(pady=8)
        for title, action in items:
            ttk.Button(frame, text=title, command=action).pack(side='left', padx=4)

    def table(parent, names, titles):
        view = ttk.Treeview(parent, columns=names, show='headings')
        for name, title in zip(names, titles):
            view.heading(name, text=title)
            view.column(name, anchor='center')
        view.pack(fill='both', expand=True, padx=10, pady=10)
        return view

    def fill(view, rows):
        view.delete(*view.get_children())
        for row in rows:
            view.insert('', 'end', values=row)

    def selected(view):
        items = view.selection()
        if items:
            return view.item(items[0], 'values')
        messagebox.showwarning('Внимание', 'Выберите запись')

    def run(action, refresh, popup=None):
        try:
            action()
            if popup:
                popup.destroy()
            refresh()
            refresh_stats()
        except (ValueError, sqlite3.Error) as error:
            messagebox.showerror('Ошибка', str(error))

    def form(title, labels, values, save):
        popup = tk.Toplevel(root)
        popup.title(title)
        entries = []
        for label, value in zip(labels, values):
            ttk.Label(popup, text=label).pack(padx=15, pady=5)
            entry = ttk.Entry(popup, width=35)
            entry.insert(0, value)
            entry.pack(padx=15)
            entries.append(entry)
        ttk.Button(popup, text='Сохранить', command=lambda: save(
            [entry.get().strip() for entry in entries], popup)).pack(pady=15)

    room_search = tk.StringVar()
    room_type = tk.StringVar(value='Все типы')
    room_sort = tk.StringVar(value='Без сортировки')
    filters = ttk.Frame(pages['Номера'])
    filters.pack(pady=8)
    ttk.Label(filters, text='Поиск').pack(side='left')
    ttk.Entry(filters, textvariable=room_search, width=18).pack(side='left', padx=5)
    types = ttk.Combobox(filters, textvariable=room_type, state='readonly', width=18)
    types.pack(side='left', padx=5)
    ttk.Combobox(filters, textvariable=room_sort, state='readonly', width=18,
                 values=('Без сортировки', 'Сначала дешевые', 'Сначала дорогие')).pack(side='left')
    rooms = table(pages['Номера'], ('id', 'number', 'type', 'price', 'status'),
                  ('ID', 'Номер комнаты', 'Тип номера', 'Цена', 'Статус'))

    def refresh_rooms():
        rows = get_rooms()
        types['values'] = ['Все типы'] + sorted({row[2] for row in rows})
        if room_type.get() not in types['values']:
            room_type.set('Все типы')
        query = room_search.get().lower().strip()
        rows = [r for r in rows if (not query or query in str(r[1]).lower() or
                query in r[2].lower()) and (room_type.get() == 'Все типы' or r[2] == room_type.get())]
        if room_sort.get() != 'Без сортировки':
            rows.sort(key=lambda r: r[3], reverse=room_sort.get() == 'Сначала дорогие')
        fill(rooms, rows)

    def room_form(edit=False):
        row = selected(rooms) if edit else None
        if edit and not row:
            return

        def save(values, popup):
            def action():
                number, kind, price = int(values[0]), values[1], float(values[2])
                if number <= 0 or price <= 0 or not kind:
                    raise ValueError('Укажите номер, тип и положительную цену')
                if edit:
                    update_room(int(row[0]), number, kind, price)
                else:
                    add_room(number, kind, price)
            run(action, refresh_rooms, popup)

        form('Редактировать номер' if edit else 'Добавить номер',
             ('Номер комнаты', 'Тип номера', 'Цена за ночь'), row[1:4] if row else ('', '', ''), save)

    def remove_room():
        row = selected(rooms)
        if row and messagebox.askyesno('Подтверждение', 'Удалить номер?'):
            run(lambda: delete_room(int(row[0])), refresh_rooms)

    def reset_rooms():
        room_search.set('')
        room_type.set('Все типы')
        room_sort.set('Без сортировки')
        refresh_rooms()

    buttons(filters, (('Применить', refresh_rooms), ('Сбросить', reset_rooms)))
    buttons(pages['Номера'], (('Обновить', refresh_rooms), ('Добавить', room_form),
            ('Редактировать', lambda: room_form(True)), ('Удалить', remove_room)))

    guests = table(pages['Гости'], ('id', 'name', 'phone'), ('ID', 'ФИО', 'Телефон'))

    def refresh_guests():
        fill(guests, show_guests())

    def guest_form(edit=False):
        row = selected(guests) if edit else None
        if edit and not row:
            return

        def save(values, popup):
            def action():
                if not all(values):
                    raise ValueError('Укажите имя и телефон')
                if edit:
                    update_guest(int(row[0]), *values)
                else:
                    register_guest(*values)
            run(action, refresh_guests, popup)

        form('Редактировать гостя' if edit else 'Добавить гостя',
             ('ФИО', 'Телефон'), row[1:3] if row else ('', ''), save)

    def remove_guest():
        row = selected(guests)
        if row and messagebox.askyesno('Подтверждение', 'Удалить гостя?'):
            run(lambda: delete_guest(int(row[0])), refresh_guests)

    buttons(pages['Гости'], (('Обновить', refresh_guests), ('Добавить', guest_form),
            ('Редактировать', lambda: guest_form(True)), ('Удалить', remove_guest)))

    booking_search = tk.StringVar()
    booking_date = tk.StringVar()
    booking_sort = tk.StringVar(value='Без сортировки')
    bar = ttk.Frame(pages['Бронирования'])
    bar.pack(pady=8)
    ttk.Label(bar, text='Поиск').pack(side='left')
    ttk.Entry(bar, textvariable=booking_search, width=18).pack(side='left', padx=5)
    ttk.Label(bar, text='Дата заезда').pack(side='left')
    ttk.Entry(bar, textvariable=booking_date, width=15).pack(side='left', padx=5)
    ttk.Combobox(bar, textvariable=booking_sort, state='readonly', width=18,
                 values=('Без сортировки', 'Сначала ранние', 'Сначала поздние')).pack(side='left')
    bookings = table(pages['Бронирования'], ('id', 'room', 'guest', 'start', 'end'),
                     ('ID', 'Номер', 'Гость', 'Заезд', 'Выезд'))

    def refresh_bookings():
        query = booking_search.get().lower().strip()
        date = booking_date.get().strip()
        rows = [r for r in get_bookings() if (not query or any(query in str(v).lower()
                for v in r)) and (not date or r[3] == date)]
        if booking_sort.get() != 'Без сортировки':
            rows.sort(key=lambda r: r[3], reverse=booking_sort.get() == 'Сначала поздние')
        fill(bookings, rows)

    def booking_form(edit=False):
        row = selected(bookings) if edit else None
        if edit and not row:
            return
        popup = tk.Toplevel(root)
        popup.title('Редактировать бронирование' if edit else 'Добавить бронирование')
        ttk.Label(popup, text='Номер').pack(pady=5)
        room_choice = ttk.Combobox(popup, state='readonly', width=35,
            values=[f'{r[0]} - Комната {r[1]} ({r[2]})' for r in get_rooms()])
        room_choice.pack()
        ttk.Label(popup, text='Гость').pack(pady=5)
        guest_choice = ttk.Combobox(popup, state='readonly', width=35,
            values=[f'{g[0]} - {g[1]}' for g in show_guests()])
        guest_choice.pack()
        if edit:
            for value in room_choice['values']:
                if f'Комната {row[1]} ' in value:
                    room_choice.set(value)
                    break
            for value in guest_choice['values']:
                if value.split(' - ', 1)[1] == row[2]:
                    guest_choice.set(value)
                    break
        dates = []
        for label, value in zip(('Дата заезда (ГГГГ-ММ-ДД)', 'Дата выезда (ГГГГ-ММ-ДД)'),
                                row[3:5] if row else ('', '')):
            ttk.Label(popup, text=label).pack(pady=5)
            entry = ttk.Entry(popup)
            entry.insert(0, value)
            entry.pack()
            dates.append(entry)

        def save():
            def action():
                if not room_choice.get() or not guest_choice.get():
                    raise ValueError('Выберите номер и гостя')
                values = (int(room_choice.get().split(' - ')[0]),
                          int(guest_choice.get().split(' - ')[0]),
                          dates[0].get().strip(), dates[1].get().strip())
                if edit:
                    edit_booking(int(row[0]), *values)
                else:
                    create_booking(*values)
            run(action, refresh_bookings, popup)

        ttk.Button(popup, text='Сохранить', command=save).pack(pady=15)

    def remove_booking():
        row = selected(bookings)
        if row and messagebox.askyesno('Подтверждение', 'Отменить бронирование?'):
            run(lambda: cancel_booking(int(row[0])), refresh_bookings)

    def reset_bookings():
        booking_search.set('')
        booking_date.set('')
        booking_sort.set('Без сортировки')
        refresh_bookings()

    buttons(bar, (('Применить', refresh_bookings), ('Сбросить', reset_bookings)))
    buttons(pages['Бронирования'], (('Обновить', refresh_bookings),
            ('Добавить', booking_form), ('Редактировать', lambda: booking_form(True)),
            ('Отменить', remove_booking)))

    labels = {}
    for key, title in (('total_rooms', 'Всего номеров'), ('total_guests', 'Всего гостей'),
                       ('total_bookings', 'Всего бронирований'),
                       ('active_bookings', 'Действующих бронирований'),
                       ('total_revenue', 'Общая стоимость бронирований')):
        label = ttk.Label(pages['Статистика'], font=('Arial', 13))
        label.pack(anchor='w', padx=40, pady=12)
        labels[key] = (label, title)

    def refresh_stats():
        try:
            for key, value in get_statistics().items():
                label, title = labels[key]
                label.config(text=f'{title}: {value:.2f} рублей' if key == 'total_revenue'
                             else f'{title}: {value}')
        except sqlite3.Error as error:
            messagebox.showerror('Ошибка', str(error))

    ttk.Button(pages['Статистика'], text='Обновить статистику', command=refresh_stats).pack()
    refresh_rooms()
    refresh_guests()
    refresh_bookings()
    refresh_stats()
    root.mainloop()
