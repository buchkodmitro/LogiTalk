import socket
import threading
import customtkinter as ctk

ctk.set_appearance_mode("light")
ctk.set_default_color_theme("blue")


class Chat(ctk.CTk):
    def __init__(self):
        super().__init__()

        self.title("Реєстрація")
        self.geometry("407x445")
        self.resizable(False, False)
        self.configure(fg_color="#ebebeb")

        self.sock = None
        self.running = True

        # Вікно реєстрації
        self.register_frame = ctk.CTkFrame(
            self,
            fg_color="transparent"
        )
        self.register_frame.pack(fill="both", expand=True)

        # Заголовок
        ctk.CTkLabel(
            self.register_frame,
            text="Вхід в LogiTalk",
            font=("Arial", 25, "bold"),
            text_color="#222222"
        ).place(x=0, y=65, relwidth=1)

        # Ім'я
        self.name_entry = ctk.CTkEntry(
            self.register_frame,
            width=270,
            height=38,
            placeholder_text="Введіть ім'я",
            font=("Arial", 16),
            corner_radius=6,
            border_width=2,
            fg_color="white",
            border_color="#aaaaaa",
            text_color="#222222"
        )
        self.name_entry.place(x=68, y=133)

        # HOST
        self.host_entry = ctk.CTkEntry(
            self.register_frame,
            width=270,
            height=38,
            placeholder_text="Введіть ХОСТ сервера",
            font=("Arial", 16),
            corner_radius=6,
            border_width=2,
            fg_color="white",
            border_color="#aaaaaa",
            text_color="#222222"
        )
        self.host_entry.place(x=68, y=191)

        # PORT
        self.port_entry = ctk.CTkEntry(
            self.register_frame,
            width=270,
            height=38,
            placeholder_text="Введіть порт сервера",
            font=("Arial", 16),
            corner_radius=6,
            border_width=2,
            fg_color="white",
            border_color="#aaaaaa",
            text_color="#222222"
        )
        self.port_entry.place(x=68, y=249)

        # Кнопка реєстрації
        self.register_button = ctk.CTkButton(
            self.register_frame,
            text="Зареєструватися",
            width=190,
            height=39,
            font=("Arial", 16),
            corner_radius=7,
            fg_color="#398fca",
            hover_color="#287db8",
            command=self.connect
        )
        self.register_button.place(x=108, y=307)

        # Повідомлення про помилки
        self.error_label = ctk.CTkLabel(
            self.register_frame,
            text="",
            font=("Arial", 12),
            text_color="red"
        )
        self.error_label.place(x=0, y=355, relwidth=1)

    def connect(self):
        name = self.name_entry.get().strip()
        host = self.host_entry.get().strip()
        port_text = self.port_entry.get().strip()

        if not name or not host or not port_text:
            self.error_label.configure(
                text="Заповніть усі поля!"
            )
            return

        if "|" in name:
            self.error_label.configure(
                text="Ім'я не може містити символ '|'"
            )
            return

        try:
            port = int(port_text)

            if not 1 <= port <= 65535:
                raise ValueError

        except ValueError:
            self.error_label.configure(
                text="Неправильний порт сервера!"
            )
            return

        self.register_button.configure(state="disabled")
        self.error_label.configure(text="Підключення...")

        threading.Thread(
            target=self.connect_server,
            args=(name, host, port),
            daemon=True
        ).start()

    def connect_server(self, name, host, port):
        try:
            sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
            sock.settimeout(5)
            sock.connect((host, port))
            sock.sendall((name + "\n").encode("utf-8"))
            print("Ім'я відправлено!")
            sock.settimeout(None)

            if not self.running:
                sock.close()
                return

            self.sock = sock
            self.after(0, self.open_chat)

        except OSError:
            if self.running:
                self.after(0, self.connection_error)

    def connection_error(self):
        if self.running and self.register_button.winfo_exists():
            self.register_button.configure(state="normal")
            self.error_label.configure(
                text="Не вдалося підключитися до сервера!"
            )

    def open_chat(self):
        if not self.running:
            return

        self.register_frame.destroy()

        self.title("LogiTalk")
        self.geometry("600x450")
        self.resizable(True, True)
        self.configure(fg_color="#ebebeb")

        self.chat_window()

        # Запускаємо прийом повідомлень тільки ПІСЛЯ створення chat_box
        threading.Thread(
            target=self.receive,
            daemon=True
        ).start()

    def chat_window(self):
        self.chat_box = ctk.CTkTextbox(
            self,
            font=("Arial", 14),
            state="disabled"
        )
        self.chat_box.pack(
            fill="both",
            expand=True,
            padx=10,
            pady=10
        )

        bottom = ctk.CTkFrame(self)
        bottom.pack(
            fill="x",
            padx=10,
            pady=10
        )

        self.message_entry = ctk.CTkEntry(
            bottom,
            placeholder_text="Напишіть повідомлення..."
        )
        self.message_entry.pack(
            side="left",
            fill="x",
            expand=True,
            padx=5
        )

        self.message_entry.bind(
            "<Return>",
            lambda e: self.send()
        )

        ctk.CTkButton(
            bottom,
            text="Надіслати",
            width=100,
            command=self.send
        ).pack(side="right", padx=5)

    def receive(self):
        buffer = b""

        while self.running:
            try:
                data = self.sock.recv(4096)

                if not data:
                    break

                buffer += data

                while b"\n" in buffer:
                    raw_message, buffer = buffer.split(b"\n", 1)
                    message = raw_message.decode("utf-8", errors="replace")
                    parts = message.split("|", 2)

                    if parts[0] == "SYS" and len(parts) >= 2:
                        text = "* " + parts[1]

                    elif parts[0] == "MSG" and len(parts) >= 3:
                        text = parts[1] + ": " + parts[2]

                    else:
                        continue

                    if self.running:
                        self.after(0, self.show, text)

            except OSError:
                break

        if self.running:
            self.after(0, self.show, "З'єднання втрачено.")

    def show(self, text):
        if self.running and hasattr(self, "chat_box") and self.chat_box.winfo_exists():
            self.chat_box.configure(state="normal")
            self.chat_box.insert("end", text + "\n")
            self.chat_box.see("end")
            self.chat_box.configure(state="disabled")

    def send(self):
        message = self.message_entry.get().strip()

        if message and self.sock:
            try:
                self.sock.sendall(
                    (message + "\n").encode("utf-8")
                )
                self.message_entry.delete(0, "end")

            except OSError:
                self.show("Помилка відправки.")

    def on_close(self):
        self.running = False

        if self.sock:
            try:
                self.sock.close()
            except OSError:
                pass
            self.sock = None

        self.destroy()


app = Chat()
app.protocol("WM_DELETE_WINDOW", app.on_close)
app.mainloop()