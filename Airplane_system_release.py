import customtkinter as ctk
import psycopg2
from PIL import Image
import os
from datetime import datetime
from tkinter import ttk
from tkinter import messagebox
import bcrypt

class DatabaseManager:
    def __init__(self):
        self.conn = None
        self.connect()
    
    def connect(self):
        try:
            self.conn = psycopg2.connect(
                dbname="Airline Reservation System",
                user="postgres",
                password="123123",
                host="localhost",
                port="5432"
            )
        except psycopg2.Error as e:
            messagebox.showerror("Database Error", f"Could not connect to database:\n{str(e)}")
            
    def execute_query(self, query, params=None):
        try:
            if self.conn is None or self.conn.closed:
                self.connect()
                
            with self.conn.cursor() as cur:
                cur.execute(query, params)
                if query.strip().upper().startswith('SELECT'):
                    return cur.fetchall()
                else:
                    self.conn.commit()
                    return None
                    
        except psycopg2.Error as e:
            messagebox.showerror("Database Error", f"Error executing query:\n{str(e)}")
            return None
    def ensure_exists(self, table, primary_key_column, primary_key_value, default_values):
        check_query = f"SELECT 1 FROM {table} WHERE {primary_key_column} = %s"
        result = self.execute_query(check_query, (primary_key_value,))
        if not result:
            
            columns = [primary_key_column] + list(default_values.keys())
            values = [primary_key_value] + list(default_values.values())
            placeholders = ", ".join(["%s"] * len(values))
            insert_query = f"""
                INSERT INTO {table} ({", ".join(columns)}) 
                VALUES ({placeholders})
            """
            self.execute_query(insert_query, values)

class BaseFrame(ctk.CTkFrame):
    def __init__(self, parent):
        super().__init__(parent)
        self.grid_columnconfigure(0, weight=1)
        self.create_widgets()

    def create_widgets(self):
        """Override this method in child classes"""
        pass

    def setup_dialog(self, dialog):
        dialog.transient(self)  
        dialog.grab_set()       
        self.wait_window(dialog)  

    def __init__(self, parent):
        super().__init__(parent)
        self.grid_columnconfigure(0, weight=1)
        self.create_widgets()
        
    def create_widgets(self):
        """Override this method in child classes"""
        pass

class FlightsFrame(BaseFrame):
    def __init__(self, parent):
        self.db = DatabaseManager()
        super().__init__(parent)

    def create_widgets(self):
        self.grid_rowconfigure(1, weight=1)
        self.grid_columnconfigure(0, weight=1)
        
        search_frame = ctk.CTkFrame(self)
        search_frame.grid(row=0, column=0, padx=20, pady=10, sticky="ew")
        
        search_frame.grid_columnconfigure((1,3,5), weight=1)
        
        
        ctk.CTkLabel(search_frame, text="Flight No:").grid(row=0, column=0, padx=5, pady=10)
        self.flight_entry = ctk.CTkEntry(search_frame, placeholder_text="Flight Number")
        self.flight_entry.grid(row=0, column=1, padx=5, sticky="ew")
        
        ctk.CTkLabel(search_frame, text="Date:").grid(row=0, column=2, padx=5)
        self.date_entry = ctk.CTkEntry(search_frame, placeholder_text="YYYY-MM-DD")
        self.date_entry.grid(row=0, column=3, padx=5, sticky="ew")
        
        ctk.CTkLabel(search_frame, text="Destination:").grid(row=0, column=4, padx=5)
        self.dest_entry = ctk.CTkEntry(search_frame, placeholder_text="Airport Code")
        self.dest_entry.grid(row=0, column=5, padx=5, sticky="ew")
        
        ctk.CTkButton(search_frame, text="Search", command=self.search_flights).grid(row=0, column=6, padx=10)
        ctk.CTkButton(search_frame, text="Clear", command=self.clear_search).grid(row=0, column=7, padx=5)
        
        
        table_frame = ctk.CTkFrame(self)
        table_frame.grid(row=1, column=0, padx=20, pady=10, sticky="nsew")
        table_frame.grid_rowconfigure(0, weight=1)
        table_frame.grid_columnconfigure(0, weight=1)
        
        
        columns = ("Flight ID", "Departure", "Arrival", "Date", "Time", "Status", "Available Seats")
        self.tree = ttk.Treeview(table_frame, columns=columns, show="headings")
        
        
        for col in columns:
            self.tree.heading(col, text=col, command=lambda c=col: self.sort_treeview(c))
            self.tree.column(col, width=100)  
            
        self.tree.grid(row=0, column=0, sticky="nsew")
        
        
        y_scrollbar = ttk.Scrollbar(table_frame, orient="vertical", command=self.tree.yview)
        y_scrollbar.grid(row=0, column=1, sticky="ns")
        x_scrollbar = ttk.Scrollbar(table_frame, orient="horizontal", command=self.tree.xview)
        x_scrollbar.grid(row=1, column=0, sticky="ew")
        
        self.tree.configure(yscrollcommand=y_scrollbar.set, xscrollcommand=x_scrollbar.set)
        
        
        crud_frame = ctk.CTkFrame(self)
        crud_frame.grid(row=2, column=0, padx=20, pady=10, sticky="ew")
        
        
        ctk.CTkButton(crud_frame, text="Add Flight", command=self.add_flight).grid(row=0, column=0, padx=5, pady=10)
        ctk.CTkButton(crud_frame, text="Edit Flight", command=self.edit_flight).grid(row=0, column=1, padx=5, pady=10)
        ctk.CTkButton(crud_frame, text="Delete Flight", command=self.delete_flight).grid(row=0, column=2, padx=5, pady=10)
        ctk.CTkButton(crud_frame, text="Refresh", command=self.refresh_data).grid(row=0, column=3, padx=5, pady=10)
        
        
        self.refresh_data()

    def search_flights(self):
        
        flight_no = self.flight_entry.get().strip()
        date = self.date_entry.get().strip()
        destination = self.dest_entry.get().strip()
        
        
        query = """
        SELECT 
            f.flight_id,
            dep.airport_code as departure,
            arr.airport_code as arrival,
            f.departure_time::date as flight_date,
            to_char(f.departure_time, 'HH24:MI') as flight_time,
            f.status,
            (a.capacity - COUNT(t.ticket_id)) as available_seats
        FROM 
            flights f
            LEFT JOIN airports dep ON f.departure_airport = dep.airport_code
            LEFT JOIN airports arr ON f.arrival_airport = arr.airport_code
            LEFT JOIN airplanes a ON f.airplane_id = a.airplane_id
            LEFT JOIN booking b ON f.flight_id = b.flight_id
            LEFT JOIN tickets t ON b.booked_id = t.booking_id
        WHERE 1=1
        """
        
        params = []
        
        
        if flight_no:
            query += " AND CAST(f.flight_id AS TEXT) ILIKE %s"
            params.append(f"%{flight_no}%")

            
        if date:
            query += " AND f.departure_time::date = %s"
            params.append(date)
            
        if destination:
            query += " AND arr.airport_code ILIKE %s"
            params.append(f"%{destination}%")
            
        query += """
        GROUP BY 
            f.flight_id, 
            dep.airport_code,
            arr.airport_code,
            f.departure_time,
            f.status,
            a.capacity
        ORDER BY 
            f.departure_time
        """
        
        
        results = self.db.execute_query(query, params)
        
        
        for item in self.tree.get_children():
            self.tree.delete(item)
            
        
        if results:
            for row in results:
                self.tree.insert("", "end", values=row)
        else:
            messagebox.showinfo("Search Results", "No flights found matching your criteria.")

    def refresh_data(self):
        self.search_flights()  
        
    def clear_search(self):
        self.flight_entry.delete(0, 'end')
        self.date_entry.delete(0, 'end')
        self.dest_entry.delete(0, 'end')
        self.refresh_data()

    def sort_treeview(self, col):
        
        data = [(self.tree.set(item, col), item) for item in self.tree.get_children("")]
        
        
        data.sort()
        
        
        for index, (val, item) in enumerate(data):
            self.tree.move(item, "", index)

    def add_flight(self):
        self.open_flight_dialog()
        
    def edit_flight(self):
        selected_item = self.tree.selection()
        if not selected_item:
            messagebox.showwarning("Warning", "Please select a flight to edit")
            return
        self.open_flight_dialog(self.tree.item(selected_item)['values'])
        
    def delete_flight(self):
        selected_item = self.tree.selection()
        if not selected_item:
            messagebox.showwarning("Warning", "Please select a flight to delete")
            return

        flight_id = self.tree.item(selected_item)['values'][0]
        if messagebox.askyesno("Confirm", f"Are you sure you want to delete flight {flight_id}?"):
            query = "DELETE FROM Flights WHERE flight_id = %s"
            self.db.execute_query(query, (flight_id,))
            messagebox.showinfo("Success", f"Flight {flight_id} deleted successfully!")
            self.refresh_data()


    def open_flight_dialog(self, flight_data=None):
        dialog = ctk.CTkToplevel(self)
        dialog.title("Add Flight" if flight_data is None else "Edit Flight")
        dialog.geometry("400x600")

        
        ctk.CTkLabel(dialog, text="Flight ID:").pack(pady=5)
        flight_id_entry = ctk.CTkEntry(dialog)
        flight_id_entry.pack(pady=5)

        ctk.CTkLabel(dialog, text="Departure Airport:").pack(pady=5)
        departure_entry = ctk.CTkEntry(dialog)
        departure_entry.pack(pady=5)

        ctk.CTkLabel(dialog, text="Arrival Airport:").pack(pady=5)
        arrival_entry = ctk.CTkEntry(dialog)
        arrival_entry.pack(pady=5)

        ctk.CTkLabel(dialog, text="Departure Time (YYYY-MM-DD HH:MM:SS):").pack(pady=5)
        departure_time_entry = ctk.CTkEntry(dialog)
        departure_time_entry.pack(pady=5)

        ctk.CTkLabel(dialog, text="Arrival Time (YYYY-MM-DD HH:MM:SS):").pack(pady=5)
        arrival_time_entry = ctk.CTkEntry(dialog)
        arrival_time_entry.pack(pady=5)

        ctk.CTkLabel(dialog, text="Airplane ID:").pack(pady=5)
        airplane_id_entry = ctk.CTkEntry(dialog)
        airplane_id_entry.pack(pady=5)

        ctk.CTkLabel(dialog, text="Status:").pack(pady=5)
        status_entry = ctk.CTkEntry(dialog, placeholder_text="Scheduled/Delayed/Canceled")
        status_entry.pack(pady=5)

        
        if flight_data:
            flight_id_entry.insert(0, flight_data[0])
            flight_id_entry.configure(state="disabled")  
            departure_entry.insert(0, flight_data[1])
            arrival_entry.insert(0, flight_data[2])
            departure_time_entry.insert(0, flight_data[3])
            arrival_time_entry.insert(0, flight_data[4])
            airplane_id_entry.insert(0, flight_data[5])
            status_entry.insert(0, flight_data[6])
        

        def save_flight():
            flight_id = flight_id_entry.get()
            departure_airport = departure_entry.get()
            arrival_airport = arrival_entry.get()
            departure_time = departure_time_entry.get()
            arrival_time = arrival_time_entry.get()
            airplane_id = airplane_id_entry.get()
            status = status_entry.get()

            if not all([departure_airport, arrival_airport, departure_time, arrival_time, airplane_id, status]):
                messagebox.showwarning("Input Error", "All fields are required!")
                return

            
            self.db.ensure_exists("Airports", "airport_code", departure_airport, 
                                {"name": f"Unknown Airport ({departure_airport})", "city": "Unknown City", "country": "Unknown Country"})
            self.db.ensure_exists("Airports", "airport_code", arrival_airport, 
                                {"name": f"Unknown Airport ({arrival_airport})", "city": "Unknown City", "country": "Unknown Country"})
            self.db.ensure_exists("Airplanes", "airplane_id", airplane_id, 
                                {"model": "Unknown Model", "capacity": 200})

            
            if flight_data:  
                query = """
                    UPDATE Flights 
                    SET departure_airport=%s, arrival_airport=%s, 
                        departure_time=%s, arrival_time=%s, airplane_id=%s, status=%s
                    WHERE flight_id=%s
                """
                params = (departure_airport, arrival_airport, departure_time, arrival_time, airplane_id, status, flight_data[0])
            else:  
                query = """
                    INSERT INTO Flights (flight_id, departure_airport, arrival_airport, 
                                        departure_time, arrival_time, airplane_id, status)
                    VALUES (%s, %s, %s, %s, %s, %s, %s)
                """
                params = (flight_id, departure_airport, arrival_airport, departure_time, arrival_time, airplane_id, status)

            self.db.execute_query(query, params)
            dialog.destroy()
            self.refresh_data()

        ctk.CTkButton(dialog, text="Save", command=save_flight).pack(pady=20)
        self.setup_dialog(dialog)

class PassengersFrame(BaseFrame):
    def __init__(self, parent):
        self.db = DatabaseManager()
        super().__init__(parent)

    def create_widgets(self):
        
        search_frame = ctk.CTkFrame(self)
        search_frame.pack(fill="x", padx=20, pady=10)

        ctk.CTkLabel(search_frame, text="Name:").pack(side="left", padx=5)
        self.name_entry = ctk.CTkEntry(search_frame, placeholder_text="Passenger Name")
        self.name_entry.pack(side="left", padx=5)

        ctk.CTkButton(search_frame, text="Search", command=self.search_passengers).pack(side="left", padx=5)

        
        columns = ("ID", "Name", "Email", "Phone", "Passport", "Nationality")
        self.tree = ttk.Treeview(self, columns=columns, show="headings")
        for col in columns:
            self.tree.heading(col, text=col)
        self.tree.pack(fill="both", expand=True, padx=20, pady=10)

        
        button_frame = ctk.CTkFrame(self)
        button_frame.pack(fill="x", padx=20, pady=10)
        ctk.CTkButton(button_frame, text="Add Passenger", command=self.add_passenger).pack(side="left", padx=5)
        ctk.CTkButton(button_frame, text="Edit Passenger", command=self.edit_passenger).pack(side="left", padx=5)
        ctk.CTkButton(button_frame, text="Delete Passenger", command=self.delete_passenger).pack(side="left", padx=5)

        self.refresh_data()

    def search_passengers(self):
        query = "SELECT * FROM Passengers WHERE name ILIKE %s"
        params = [f"%{self.name_entry.get()}%"]
        rows = self.db.execute_query(query, params)
        self.update_tree(rows)

    def refresh_data(self):
        rows = self.db.execute_query("SELECT * FROM Passengers")
        self.update_tree(rows)

    def update_tree(self, rows):
        for item in self.tree.get_children():
            self.tree.delete(item)
        for row in rows:
            self.tree.insert("", "end", values=row)

    def add_passenger(self):
        self.open_passenger_dialog()

    def edit_passenger(self):
        selected_item = self.tree.selection()
        if not selected_item:
            messagebox.showwarning("Warning", "Please select a passenger to edit")
            return
        passenger_data = self.tree.item(selected_item)['values']
        self.open_passenger_dialog(passenger_data)

    def delete_passenger(self):
        selected_item = self.tree.selection()
        if not selected_item:
            messagebox.showwarning("Warning", "Please select a passenger to delete")
            return
        passenger_id = self.tree.item(selected_item)['values'][0]
        query = "DELETE FROM Passengers WHERE passenger_id = %s"
        self.db.execute_query(query, (passenger_id,))
        messagebox.showinfo("Success", "Passenger deleted successfully!")
        self.refresh_data()

    def open_passenger_dialog(self, passenger_data=None):
        dialog = ctk.CTkToplevel(self)
        dialog.title("Add Passenger" if passenger_data is None else "Edit Passenger")
        dialog.geometry("400x500")

        ctk.CTkLabel(dialog, text="Name:").pack(pady=5)
        name_entry = ctk.CTkEntry(dialog)
        name_entry.pack(pady=5)

        ctk.CTkLabel(dialog, text="Email:").pack(pady=5)
        email_entry = ctk.CTkEntry(dialog)
        email_entry.pack(pady=5)

        ctk.CTkLabel(dialog, text="Phone:").pack(pady=5)
        phone_entry = ctk.CTkEntry(dialog)
        phone_entry.pack(pady=5)

        ctk.CTkLabel(dialog, text="Passport Number:").pack(pady=5)
        passport_entry = ctk.CTkEntry(dialog)
        passport_entry.pack(pady=5)

        ctk.CTkLabel(dialog, text="Nationality:").pack(pady=5)
        nationality_entry = ctk.CTkEntry(dialog)
        nationality_entry.pack(pady=5)

        if passenger_data:
            name_entry.insert(0, passenger_data[1])
            email_entry.insert(0, passenger_data[2])
            phone_entry.insert(0, passenger_data[3])
            passport_entry.insert(0, passenger_data[4])
            nationality_entry.insert(0, passenger_data[5])

        def save_passenger():
            name = name_entry.get()
            email = email_entry.get()
            phone = phone_entry.get()
            passport_number = passport_entry.get()
            nationality = nationality_entry.get()

            if not (name and email):
                messagebox.showwarning("Input Error", "Name and Email are required!")
                return

            if passenger_data:
                query = """
                    UPDATE Passengers 
                    SET name=%s, email=%s, phone=%s, passport_number=%s, nationality=%s 
                    WHERE passenger_id=%s
                """
                self.db.execute_query(query, (name, email, phone, passport_number, nationality, passenger_data[0]))
            else:
                query = """
                    INSERT INTO Passengers (name, email, phone, passport_number, nationality)
                    VALUES (%s, %s, %s, %s, %s)
                """
                self.db.execute_query(query, (name, email, phone, passport_number, nationality))

            dialog.destroy()
            self.refresh_data()

        ctk.CTkButton(dialog, text="Save", command=save_passenger).pack(pady=15)
        self.setup_dialog(dialog)


class PassengersFrame(BaseFrame):
    def __init__(self, parent):
        self.db = DatabaseManager()
        super().__init__(parent)

    def create_widgets(self):
        search_frame = ctk.CTkFrame(self)
        search_frame.pack(fill="x", padx=20, pady=10)

        ctk.CTkLabel(search_frame, text="Name:").pack(side="left", padx=5)
        self.name_entry = ctk.CTkEntry(search_frame, placeholder_text="Passenger Name")
        self.name_entry.pack(side="left", padx=5)

        ctk.CTkButton(search_frame, text="Search", command=self.search_passengers).pack(side="left", padx=5)
        
        columns = ("ID", "Name", "Email", "Phone", "Passport", "Nationality")
        self.tree = ttk.Treeview(self, columns=columns, show="headings")
        for col in columns:
            self.tree.heading(col, text=col)
        self.tree.pack(fill="both", expand=True, padx=20, pady=10)
        
        button_frame = ctk.CTkFrame(self)
        button_frame.pack(fill="x", padx=20, pady=10)
        ctk.CTkButton(button_frame, text="Add Passenger", command=self.add_passenger).pack(side="left", padx=5)
        ctk.CTkButton(button_frame, text="Edit Passenger", command=self.edit_passenger).pack(side="left", padx=5)
        ctk.CTkButton(button_frame, text="Delete Passenger", command=self.delete_passenger).pack(side="left", padx=5)

        self.refresh_data()

    def search_passengers(self):
        query = "SELECT * FROM Passengers WHERE name ILIKE %s"
        params = [f"%{self.name_entry.get()}%"]
        rows = self.db.execute_query(query, params)
        self.update_tree(rows)

    def refresh_data(self):
        rows = self.db.execute_query("SELECT * FROM Passengers")
        self.update_tree(rows)

    def update_tree(self, rows):
        for item in self.tree.get_children():
            self.tree.delete(item)
        for row in rows:
            self.tree.insert("", "end", values=row)

    def add_passenger(self):
        self.open_passenger_dialog()

    def edit_passenger(self):
        selected_item = self.tree.selection()
        if not selected_item:
            messagebox.showwarning("Warning", "Please select a passenger to edit")
            return
        passenger_data = self.tree.item(selected_item)['values']
        self.open_passenger_dialog(passenger_data)

    def delete_passenger(self):
        selected_item = self.tree.selection()
        if not selected_item:
            messagebox.showwarning("Warning", "Please select a passenger to delete")
            return
        passenger_id = self.tree.item(selected_item)['values'][0]
        query = "DELETE FROM Passengers WHERE passenger_id = %s"
        self.db.execute_query(query, (passenger_id,))
        messagebox.showinfo("Success", "Passenger deleted successfully!")
        self.refresh_data()

    def open_passenger_dialog(self, passenger_data=None):
        dialog = ctk.CTkToplevel(self)
        dialog.title("Add Passenger" if passenger_data is None else "Edit Passenger")
        dialog.geometry("400x500")
        
        ctk.CTkLabel(dialog, text="ID:").pack(pady=5)
        passenger_id_entry = ctk.CTkEntry(dialog)
        passenger_id_entry.pack(pady=5)

        ctk.CTkLabel(dialog, text="Name:").pack(pady=5)
        name_entry = ctk.CTkEntry(dialog)
        name_entry.pack(pady=5)

        ctk.CTkLabel(dialog, text="Email:").pack(pady=5)
        email_entry = ctk.CTkEntry(dialog)
        email_entry.pack(pady=5)

        ctk.CTkLabel(dialog, text="Phone:").pack(pady=5)
        phone_entry = ctk.CTkEntry(dialog)
        phone_entry.pack(pady=5)

        ctk.CTkLabel(dialog, text="Passport Number:").pack(pady=5)
        passport_entry = ctk.CTkEntry(dialog)
        passport_entry.pack(pady=5)

        ctk.CTkLabel(dialog, text="Nationality:").pack(pady=5)
        nationality_entry = ctk.CTkEntry(dialog)
        nationality_entry.pack(pady=5)

        if passenger_data:
            passenger_id_entry.insert(0, passenger_data[0])
            passenger_id_entry.configure(state="disabled")
            name_entry.insert(0, passenger_data[1])
            email_entry.insert(0, passenger_data[2])
            phone_entry.insert(0, passenger_data[3])
            passport_entry.insert(0, passenger_data[4])
            nationality_entry.insert(0, passenger_data[5])

        def save_passenger():
            passenger_id = passenger_id_entry.get()
            name = name_entry.get()
            email = email_entry.get()
            phone = phone_entry.get()
            passport_number = passport_entry.get()
            nationality = nationality_entry.get()

            if not all([name, email]):
                messagebox.showwarning("Input Error", "Name and Email are required!")
                return

            if passenger_data:
                query = """
                    UPDATE Passengers 
                    SET name=%s, email=%s, phone=%s, passport_number=%s, nationality=%s 
                    WHERE passenger_id=%s
                """
                self.db.execute_query(query, (name, email, phone, passport_number, nationality, passenger_id))
            else:
                query = """
                    INSERT INTO Passengers (passenger_id, name, email, phone, passport_number, nationality)
                    VALUES (%s, %s, %s, %s, %s, %s)
                """
                self.db.execute_query(query, (passenger_id, name, email, phone, passport_number, nationality))

            dialog.destroy()
            self.refresh_data()

        ctk.CTkButton(dialog, text="Save", command=save_passenger).pack(pady=15)

class BookingsFrame(BaseFrame):
    def __init__(self, parent):
        self.db = DatabaseManager()
        super().__init__(parent)

    def create_widgets(self):
        
        search_frame = ctk.CTkFrame(self)
        search_frame.pack(fill="x", padx=20, pady=10)

        ctk.CTkLabel(search_frame, text="Booking ID:").pack(side="left", padx=5)
        self.booking_id_entry = ctk.CTkEntry(search_frame, placeholder_text="Booking ID")
        self.booking_id_entry.pack(side="left", padx=5)

        ctk.CTkButton(search_frame, text="Search", command=self.search_bookings).pack(side="left", padx=5)

        
        columns = ("ID", "Passenger ID", "Flight ID", "Booking Date", "Status")
        self.tree = ttk.Treeview(self, columns=columns, show="headings")
        for col in columns:
            self.tree.heading(col, text=col)
        self.tree.pack(fill="both", expand=True, padx=20, pady=10)

        
        button_frame = ctk.CTkFrame(self)
        button_frame.pack(fill="x", padx=20, pady=10)
        ctk.CTkButton(button_frame, text="Add Booking", command=self.add_booking).pack(side="left", padx=5)
        ctk.CTkButton(button_frame, text="Edit Booking", command=self.edit_booking).pack(side="left", padx=5)
        ctk.CTkButton(button_frame, text="Delete Booking", command=self.delete_booking).pack(side="left", padx=5)

        self.refresh_data()

    def search_bookings(self):
        query = "SELECT * FROM Booking WHERE booked_id = %s"
        params = (self.booking_id_entry.get(),)
        rows = self.db.execute_query(query, params)
        self.update_tree(rows)

    def refresh_data(self):
        rows = self.db.execute_query("SELECT * FROM Booking")
        self.update_tree(rows)

    def update_tree(self, rows):
        for item in self.tree.get_children():
            self.tree.delete(item)
        for row in rows:
            self.tree.insert("", "end", values=row)

    def add_booking(self):
        self.open_booking_dialog()

    def edit_booking(self):
        selected_item = self.tree.selection()
        if not selected_item:
            messagebox.showwarning("Warning", "Please select a booking to edit")
            return
        booking_data = self.tree.item(selected_item)['values']
        self.open_booking_dialog(booking_data)

    def delete_booking(self):
        selected_item = self.tree.selection()
        if not selected_item:
            messagebox.showwarning("Warning", "Please select a booking to delete")
            return
        booking_id = self.tree.item(selected_item)['values'][0]
        if messagebox.askyesno("Confirm", f"Are you sure you want to delete booking {booking_id}?"):
            query = "DELETE FROM Booking WHERE booked_id = %s"
            self.db.execute_query(query, (booking_id,))
            messagebox.showinfo("Success", f"Booking {booking_id} deleted successfully!")
            self.refresh_data()

    def open_booking_dialog(self, booking_data=None):
        dialog = ctk.CTkToplevel(self)
        dialog.title("Add Booking" if booking_data is None else "Edit Booking")
        dialog.geometry("400x400")

        
        ctk.CTkLabel(dialog, text="Passenger ID:").pack(pady=5)
        passenger_entry = ctk.CTkEntry(dialog)
        passenger_entry.pack(pady=5)

        ctk.CTkLabel(dialog, text="Flight ID:").pack(pady=5)
        flight_entry = ctk.CTkEntry(dialog)
        flight_entry.pack(pady=5)

        ctk.CTkLabel(dialog, text="Booking Date (YYYY-MM-DD):").pack(pady=5)
        date_entry = ctk.CTkEntry(dialog)
        date_entry.pack(pady=5)

        ctk.CTkLabel(dialog, text="Status:").pack(pady=5)
        status_entry = ctk.CTkEntry(dialog, placeholder_text="Confirmed/Pending/Canceled")
        status_entry.pack(pady=5)

        
        if booking_data:
            passenger_entry.insert(0, booking_data[1])
            flight_entry.insert(0, booking_data[2])
            date_entry.insert(0, booking_data[3])
            status_entry.insert(0, booking_data[4])
            
        
        def save_booking():
            passenger_id = passenger_entry.get()
            flight_id = flight_entry.get()
            booking_date = date_entry.get()
            status = status_entry.get()

            if not all([passenger_id, flight_id, booking_date, status]):
                messagebox.showwarning("Input Error", "All fields are required!")
                return

            if booking_data:  
                query = """
                    UPDATE Booking
                    SET passenger_id=%s, flight_id=%s, booking_date=%s, status=%s 
                    WHERE booked_id=%s
                """
                params = (passenger_id, flight_id, booking_date, status, booking_data[0])
            else:  
                query = """
                    INSERT INTO Booking (passenger_id, flight_id, booking_date, status)
                    VALUES (%s, %s, %s, %s)
                """
                params = (passenger_id, flight_id, booking_date, status)

            self.db.execute_query(query, params)
            dialog.destroy()
            self.refresh_data()

        ctk.CTkButton(dialog, text="Save", command=save_booking).pack(pady=20)
        self.setup_dialog(dialog)

class TicketsFrame(BaseFrame):
    def __init__(self, parent):
        self.db = DatabaseManager()
        super().__init__(parent)

    def create_widgets(self):
        
        search_frame = ctk.CTkFrame(self)
        search_frame.pack(fill="x", padx=20, pady=10)

        ctk.CTkLabel(search_frame, text="Ticket ID:").pack(side="left", padx=5)
        self.ticket_id_entry = ctk.CTkEntry(search_frame, placeholder_text="Ticket ID")
        self.ticket_id_entry.pack(side="left", padx=5)

        ctk.CTkButton(search_frame, text="Search", command=self.search_tickets).pack(side="left", padx=5)

        columns = ("ID", "Booking ID", "Price", "Seat Number", "Class")
        self.tree = ttk.Treeview(self, columns=columns, show="headings")
        self.tree.heading("ID", text="ID")
        self.tree.heading("Booking ID", text="Booking ID")
        self.tree.heading("Price", text="Price")
        self.tree.heading("Seat Number", text="Seat Number")
        self.tree.heading("Class", text="Class")
        self.tree.pack(fill="both", expand=True, padx=20, pady=10)

        button_frame = ctk.CTkFrame(self)
        button_frame.pack(fill="x", padx=20, pady=10)
        ctk.CTkButton(button_frame, text="Add Ticket", command=self.add_ticket).pack(side="left", padx=5)
        ctk.CTkButton(button_frame, text="Edit Ticket", command=self.edit_ticket).pack(side="left", padx=5)
        ctk.CTkButton(button_frame, text="Delete Ticket", command=self.delete_ticket).pack(side="left", padx=5)

        self.refresh_data()

    def search_tickets(self):
        query = "SELECT * FROM Tickets WHERE ticket_id = %s"
        params = (self.ticket_id_entry.get(),)
        rows = self.db.execute_query(query, params)
        self.update_tree(rows)

    def refresh_data(self):
        rows = self.db.execute_query("SELECT * FROM Tickets")
        self.update_tree(rows)

    def update_tree(self, rows):
        """
        清空 TreeView 并确保数据顺序正确地插入到每一列。
        """
        
        for item in self.tree.get_children():
            self.tree.delete(item)
        
        
        for row in rows:
            correct_order = (
                row[0],  
                row[1],  
                row[2],  
                row[3],  
                row[4]   
            )
            self.tree.insert("", "end", values=correct_order)




    def add_ticket(self):
        self.open_ticket_dialog()

    def edit_ticket(self):
        selected_item = self.tree.selection()
        if not selected_item:
            messagebox.showwarning("Warning", "Please select a ticket to edit")
            return
        ticket_data = self.tree.item(selected_item)['values']
        self.open_ticket_dialog(ticket_data)

    def delete_ticket(self):
        selected_item = self.tree.selection()
        if not selected_item:
            messagebox.showwarning("Warning", "Please select a ticket to delete")
            return
        ticket_id = self.tree.item(selected_item)['values'][0]
        if messagebox.askyesno("Confirm", f"Are you sure you want to delete ticket {ticket_id}?"):
            query = "DELETE FROM Tickets WHERE ticket_id = %s"
            self.db.execute_query(query, (ticket_id,))
            messagebox.showinfo("Success", f"Ticket {ticket_id} deleted successfully!")
            self.refresh_data()

    def open_ticket_dialog(self, ticket_data=None):
        dialog = ctk.CTkToplevel(self)
        dialog.title("Add Ticket" if ticket_data is None else "Edit Ticket")
        dialog.geometry("400x400")

        
        ctk.CTkLabel(dialog, text="Booking ID:").pack(pady=5)
        booking_entry = ctk.CTkEntry(dialog)
        booking_entry.pack(pady=5)

        ctk.CTkLabel(dialog, text="Price:").pack(pady=5)
        price_entry = ctk.CTkEntry(dialog)
        price_entry.pack(pady=5)

        ctk.CTkLabel(dialog, text="Seat Number:").pack(pady=5)
        seat_entry = ctk.CTkEntry(dialog)
        seat_entry.pack(pady=5)

        ctk.CTkLabel(dialog, text="Class:").pack(pady=5)
        class_entry = ctk.CTkEntry(dialog, placeholder_text="Economy/Business/First Class")
        class_entry.pack(pady=5)
        
        
        if ticket_data:
            booking_entry.insert(0, ticket_data[1])
            price_entry.insert(0, ticket_data[2])
            seat_entry.insert(0, ticket_data[3])
            class_entry.insert(0, ticket_data[4])
        
        def save_ticket():
            booking_id = booking_entry.get()
            price = price_entry.get()
            seat_number = seat_entry.get()
            travel_class = class_entry.get()

            if not all([booking_id, price, seat_number, travel_class]):
                messagebox.showwarning("Input Error", "All fields are required!")
                return

            if ticket_data:  
                query = """
                    UPDATE Tickets 
                    SET booking_id=%s, price=%s, seat_number=%s, class=%s 
                    WHERE ticket_id=%s
                """
                params = (booking_id, price, seat_number, travel_class, ticket_data[0])
            else:  
                query = """
                    INSERT INTO Tickets (booking_id, price, seat_number, class)
                    VALUES (%s, %s, %s, %s)
                """
                params = (booking_id, price, seat_number, travel_class)

            self.db.execute_query(query, params)
            dialog.destroy()
            self.refresh_data()

        ctk.CTkButton(dialog, text="Save", command=save_ticket).pack(pady=20)
        self.setup_dialog(dialog)

class RoutesFrame(BaseFrame):
    def __init__(self, parent):
        self.db = DatabaseManager()
        super().__init__(parent)

    def create_widgets(self):
        
        search_frame = ctk.CTkFrame(self)
        search_frame.pack(fill="x", padx=20, pady=10)

        ctk.CTkLabel(search_frame, text="Departure Airport:").pack(side="left", padx=5)
        self.departure_entry = ctk.CTkEntry(search_frame, placeholder_text="Departure Airport Code")
        self.departure_entry.pack(side="left", padx=5)

        ctk.CTkLabel(search_frame, text="Arrival Airport:").pack(side="left", padx=5)
        self.arrival_entry = ctk.CTkEntry(search_frame, placeholder_text="Arrival Airport Code")
        self.arrival_entry.pack(side="left", padx=5)

        ctk.CTkButton(search_frame, text="Search", command=self.search_routes).pack(side="left", padx=5)

        
        columns = ("Route ID", "Departure", "Arrival", "Distance", "Estimated Time")
        self.tree = ttk.Treeview(self, columns=columns, show="headings")
        for col in columns:
            self.tree.heading(col, text=col)
        self.tree.pack(fill="both", expand=True, padx=20, pady=10)

        
        button_frame = ctk.CTkFrame(self)
        button_frame.pack(fill="x", padx=20, pady=10)
        ctk.CTkButton(button_frame, text="Add Route", command=self.add_route).pack(side="left", padx=5)
        ctk.CTkButton(button_frame, text="Edit Route", command=self.edit_route).pack(side="left", padx=5)
        ctk.CTkButton(button_frame, text="Delete Route", command=self.delete_route).pack(side="left", padx=5)

        self.refresh_data()

    def search_routes(self):
        departure = self.departure_entry.get()
        arrival = self.arrival_entry.get()

        query = "SELECT * FROM Routes WHERE 1=1"
        params = []

        if departure:
            query += " AND departure_airport ILIKE %s"
            params.append(f"%{departure}%")
        if arrival:
            query += " AND arrival_airport ILIKE %s"
            params.append(f"%{arrival}%")

        rows = self.db.execute_query(query, params)
        self.update_tree(rows)

    def refresh_data(self):
        rows = self.db.execute_query("SELECT * FROM Routes")
        self.update_tree(rows)

    def update_tree(self, rows):
        for item in self.tree.get_children():
            self.tree.delete(item)
        for row in rows:
            self.tree.insert("", "end", values=row)

    def add_route(self):
        self.open_route_dialog()

    def edit_route(self):
        selected_item = self.tree.selection()
        if not selected_item:
            messagebox.showwarning("Warning", "Please select a route to edit")
            return
        route_data = self.tree.item(selected_item)['values']
        self.open_route_dialog(route_data)

    def delete_route(self):
        selected_item = self.tree.selection()
        if not selected_item:
            messagebox.showwarning("Warning", "Please select a route to delete")
            return
        route_id = self.tree.item(selected_item)['values'][0]
        if messagebox.askyesno("Confirm", f"Are you sure you want to delete route {route_id}?"):
            query = "DELETE FROM Routes WHERE route_id = %s"
            self.db.execute_query(query, (route_id,))
            messagebox.showinfo("Success", f"Route {route_id} deleted successfully!")
            self.refresh_data()

    def open_route_dialog(self, route_data=None):
        dialog = ctk.CTkToplevel(self)
        dialog.title("Add Route" if route_data is None else "Edit Route")
        dialog.geometry("400x400")

        
        ctk.CTkLabel(dialog, text="Departure Airport:").pack(pady=5)
        departure_entry = ctk.CTkEntry(dialog)
        departure_entry.pack(pady=5)

        ctk.CTkLabel(dialog, text="Arrival Airport:").pack(pady=5)
        arrival_entry = ctk.CTkEntry(dialog)
        arrival_entry.pack(pady=5)

        ctk.CTkLabel(dialog, text="Distance:").pack(pady=5)
        distance_entry = ctk.CTkEntry(dialog)
        distance_entry.pack(pady=5)

        ctk.CTkLabel(dialog, text="Estimated Time:").pack(pady=5)
        time_entry = ctk.CTkEntry(dialog)
        time_entry.pack(pady=5)

        
        if route_data:
            departure_entry.insert(0, route_data[1])
            arrival_entry.insert(0, route_data[2])
            distance_entry.insert(0, route_data[3])
            time_entry.insert(0, route_data[4])

        def save_route():
            departure = departure_entry.get()
            arrival = arrival_entry.get()
            distance = distance_entry.get()
            estimated_time = time_entry.get()

            if not all([departure, arrival, distance, estimated_time]):
                messagebox.showwarning("Input Error", "All fields are required!")
                return

            if route_data:  
                query = """
                    UPDATE Routes 
                    SET departure_airport=%s, arrival_airport=%s, 
                        distance=%s, estimated_time=%s
                    WHERE route_id=%s
                """
                params = (departure, arrival, distance, estimated_time, route_data[0])
            else:  
                query = """
                    INSERT INTO Routes (departure_airport, arrival_airport, distance, estimated_time)
                    VALUES (%s, %s, %s, %s)
                """
                params = (departure, arrival, distance, estimated_time)

            self.db.execute_query(query, params)
            dialog.destroy()
            self.refresh_data()

        ctk.CTkButton(dialog, text="Save", command=save_route).pack(pady=20)

    def __init__(self, parent):
        self.db = DatabaseManager()
        super().__init__(parent)

    def create_widgets(self):
        
        search_frame = ctk.CTkFrame(self)
        search_frame.pack(fill="x", padx=20, pady=10)

        ctk.CTkLabel(search_frame, text="Route ID:").pack(side="left", padx=5)
        self.route_id_entry = ctk.CTkEntry(search_frame, placeholder_text="Route ID")
        self.route_id_entry.pack(side="left", padx=5)

        ctk.CTkButton(search_frame, text="Search", command=self.search_routes).pack(side="left", padx=5)

        
        columns = ("Route ID", "Departure Airport", "Arrival Airport", "Distance", "Estimated Time")
        self.tree = ttk.Treeview(self, columns=columns, show="headings")
        for col in columns:
            self.tree.heading(col, text=col)
        self.tree.pack(fill="both", expand=True, padx=20, pady=10)

        
        button_frame = ctk.CTkFrame(self)
        button_frame.pack(fill="x", padx=20, pady=10)
        ctk.CTkButton(button_frame, text="Add Route", command=self.add_route).pack(side="left", padx=5)
        ctk.CTkButton(button_frame, text="Edit Route", command=self.edit_route).pack(side="left", padx=5)
        ctk.CTkButton(button_frame, text="Delete Route", command=self.delete_route).pack(side="left", padx=5)

        self.refresh_data()

    def search_routes(self):
        query = "SELECT * FROM Routes WHERE route_id = %s"
        params = (self.route_id_entry.get(),)
        rows = self.db.execute_query(query, params)
        self.update_tree(rows)

    def refresh_data(self):
        rows = self.db.execute_query("SELECT * FROM Routes")
        self.update_tree(rows)

    def update_tree(self, rows):
        for item in self.tree.get_children():
            self.tree.delete(item)
        for row in rows:
            self.tree.insert("", "end", values=row)

    def add_route(self):
        self.open_route_dialog()

    def edit_route(self):
        selected_item = self.tree.selection()
        if not selected_item:
            messagebox.showwarning("Warning", "Please select a route to edit")
            return
        route_data = self.tree.item(selected_item)['values']
        self.open_route_dialog(route_data)

    def delete_route(self):
        selected_item = self.tree.selection()
        if not selected_item:
            messagebox.showwarning("Warning", "Please select a route to delete")
            return
        route_id = self.tree.item(selected_item)['values'][0]
        if messagebox.askyesno("Confirm", f"Are you sure you want to delete route {route_id}?"):
            query = "DELETE FROM Routes WHERE route_id = %s"
            self.db.execute_query(query, (route_id,))
            messagebox.showinfo("Success", f"Route {route_id} deleted successfully!")
            self.refresh_data()

    def open_route_dialog(self, route_data=None):
        dialog = ctk.CTkToplevel(self)
        dialog.title("Add Route" if route_data is None else "Edit Route")
        dialog.geometry("400x400")
        dialog.grid_rowconfigure((0, 1, 2, 3, 4, 5), weight=1)  
        dialog.grid_columnconfigure(0, weight=1)  

        
        ctk.CTkLabel(dialog, text="Route ID:").grid(row=0, column=0, padx=10, pady=5, sticky="w")
        route_id_entry = ctk.CTkEntry(dialog)
        route_id_entry.grid(row=0, column=1, padx=10, pady=5)

        ctk.CTkLabel(dialog, text="Departure Airport:").grid(row=1, column=0, padx=10, pady=5, sticky="w")
        departure_entry = ctk.CTkEntry(dialog)
        departure_entry.grid(row=1, column=1, padx=10, pady=5)

        ctk.CTkLabel(dialog, text="Arrival Airport:").grid(row=2, column=0, padx=10, pady=5, sticky="w")
        arrival_entry = ctk.CTkEntry(dialog)
        arrival_entry.grid(row=2, column=1, padx=10, pady=5)

        ctk.CTkLabel(dialog, text="Distance (km):").grid(row=3, column=0, padx=10, pady=5, sticky="w")
        distance_entry = ctk.CTkEntry(dialog)
        distance_entry.grid(row=3, column=1, padx=10, pady=5)

        ctk.CTkLabel(dialog, text="Estimated Time (hours):").grid(row=4, column=0, padx=10, pady=5, sticky="w")
        time_entry = ctk.CTkEntry(dialog)
        time_entry.grid(row=4, column=1, padx=10, pady=5)

        
        save_button = ctk.CTkButton(dialog, text="Save", command=lambda: save_route())
        save_button.grid(row=5, column=0, columnspan=2, pady=20)
        


        
        if route_data:
            route_id_entry.insert(0, route_data[0])
            route_id_entry.configure(state="disabled")
            departure_entry.insert(0, route_data[1])
            arrival_entry.insert(0, route_data[2])
            distance_entry.insert(0, route_data[3])
            time_entry.insert(0, route_data[4])
        
        
        def save_route():
            route_id = route_id_entry.get()
            departure_airport = departure_entry.get()
            arrival_airport = arrival_entry.get()
            distance = distance_entry.get()
            estimated_time = time_entry.get()

            if not all([route_id, departure_airport, arrival_airport, distance, estimated_time]):
                messagebox.showwarning("Input Error", "All fields are required!")
                return

            if route_data:  
                query = """
                    UPDATE Routes 
                    SET departure_airport=%s, arrival_airport=%s, distance=%s, estimated_time=%s 
                    WHERE route_id=%s
                """
                params = (departure_airport, arrival_airport, distance, estimated_time, route_data[0])
            else:  
                query = """
                    INSERT INTO Routes (route_id, departure_airport, arrival_airport, distance, estimated_time)
                    VALUES (%s, %s, %s, %s, %s)
                """
                params = (route_id, departure_airport, arrival_airport, distance, estimated_time)

            self.db.execute_query(query, params)
            dialog.destroy()
            self.refresh_data()

        ctk.CTkButton(dialog, text="Save", command=save_route).pack(pady=20)
        self.setup_dialog(dialog)

class LoginWindow(ctk.CTkToplevel):
    def __init__(self, parent, db):
        super().__init__(parent)
        self.db = db
        self.title("User Login")
        self.geometry("400x300")
        self.create_widgets()

    def create_widgets(self):
        ctk.CTkLabel(self, text="Username:").pack(pady=5)
        self.username_entry = ctk.CTkEntry(self)
        self.username_entry.pack(pady=5)

        ctk.CTkLabel(self, text="Password:").pack(pady=5)
        self.password_entry = ctk.CTkEntry(self, show="*")
        self.password_entry.pack(pady=5)

        self.login_button = ctk.CTkButton(self, text="Login", command=self.login)
        self.login_button.pack(pady=10)

        self.register_button = ctk.CTkButton(self, text="Register", command=self.open_register)
        self.register_button.pack(pady=5)

    def login(self):
        username = self.username_entry.get()
        password = self.password_entry.get()

        query = "SELECT password FROM Users WHERE username = %s"
        result = self.db.execute_query(query, (username,))
        if result:
            hashed_password = result[0][0]
            if bcrypt.checkpw(password.encode('utf-8'), hashed_password.encode('utf-8')):
                messagebox.showinfo("Success", "Login successful!")
                self.destroy()
            else:
                messagebox.showerror("Error", "Invalid password!")
        else:
            messagebox.showerror("Error", "User not found!")

    def open_register(self):
        RegisterWindow(self, self.db)

class RegisterWindow(ctk.CTkToplevel):
    def __init__(self, parent, db):
        super().__init__(parent)
        self.db = db
        self.title("User Registration")
        self.geometry("400x300")
        self.create_widgets()

    def create_widgets(self):
        ctk.CTkLabel(self, text="Username:").pack(pady=5)
        self.username_entry = ctk.CTkEntry(self)
        self.username_entry.pack(pady=5)

        ctk.CTkLabel(self, text="Password:").pack(pady=5)
        self.password_entry = ctk.CTkEntry(self, show="*")
        self.password_entry.pack(pady=5)

        self.register_button = ctk.CTkButton(self, text="Register", command=self.register)
        self.register_button.pack(pady=10)

    def register(self):
        username = self.username_entry.get()
        password = self.password_entry.get()
        hashed_password = bcrypt.hashpw(password.encode('utf-8'), bcrypt.gensalt())

        try:
            query = "INSERT INTO Users (username, password) VALUES (%s, %s)"
            self.db.execute_query(query, (username, hashed_password.decode('utf-8')))
            messagebox.showinfo("Success", "Registration successful!")
            self.destroy()
        except Exception as e:
            messagebox.showerror("Error", f"Registration failed:\n{e}")
            
class App(ctk.CTk):
    def __init__(self):
        super().__init__()
        
        
        self.title("Airline Reservation System")
        self.geometry("1200x700")
        
        
        self.grid_rowconfigure(0, weight=1)
        self.grid_columnconfigure(1, weight=1)

        
        self.navigation_frame = ctk.CTkFrame(self, corner_radius=0, width=200)
        self.navigation_frame.grid(row=0, column=0, sticky="nsew")
        self.navigation_frame.grid_propagate(False)  
        
        
        for i in range(10):  
            self.navigation_frame.grid_rowconfigure(i, weight=1)
        
        self.navigation_frame_label = ctk.CTkLabel(self.navigation_frame, text="Navigation",
                                                 compound="left", font=ctk.CTkFont(size=15, weight="bold"))
        self.navigation_frame_label.grid(row=0, column=0, padx=20, pady=(20,10))

        self.nav_buttons = {}
        button_positions = {
            "Flights": 2,
            "Passengers": 3,
            "Bookings": 4,
            "Tickets": 5,
            "Routes": 6
        }
        
        for name, row in button_positions.items():
            self.create_nav_button(name, row)

        
        self.main_frame = ctk.CTkFrame(self, corner_radius=0)
        self.main_frame.grid(row=0, column=1, sticky="nsew")

        
        self.frames = {}
        self.create_frames()
        
        
        self.show_frame("Flights")

    def create_nav_button(self, name, row):
        """Create a navigation button"""
        button = ctk.CTkButton(self.navigation_frame, corner_radius=0, height=40,
                             border_spacing=10, text=name,
                             fg_color="transparent", text_color=("gray10", "gray90"),
                             hover_color=("gray70", "gray30"),
                             anchor="w", command=lambda: self.show_frame(name))
        button.grid(row=row, column=0, sticky="ew", padx=15, pady=10)
        self.nav_buttons[name] = button

    def create_frames(self):
        self.frames["Flights"] = FlightsFrame(self.main_frame)
        self.frames["Passengers"] = PassengersFrame(self.main_frame)
        self.frames["Bookings"] = BookingsFrame(self.main_frame)
        self.frames["Tickets"] = TicketsFrame(self.main_frame)
        self.frames["Routes"] = RoutesFrame(self.main_frame)


    def show_frame(self, name):
        """Show the selected frame"""
        
        for frame in self.frames.values():
            frame.grid_remove()
        
        
        self.frames[name].grid(row=0, column=0, sticky="nsew")
        
        
        for button_name, button in self.nav_buttons.items():
            if button_name == name:
                button.configure(fg_color=("gray75", "gray25"))
            else:
                button.configure(fg_color="transparent")

if __name__ == "__main__":
    app = ctk.CTk()
    db = DatabaseManager()

    login_window = LoginWindow(app, db)
    app.wait_window(login_window)

    app = App()
    app.mainloop()