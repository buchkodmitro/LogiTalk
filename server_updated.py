import socket
import threading

HOST = "0.0.0.0"
PORT = 5050

clients = []
lock = threading.Lock()


def broadcast(message):
    data = (message + "\n").encode("utf-8")

    with lock:
        for client in clients[:]:
            try:
                client.sendall(data)
            except OSError:
                clients.remove(client)
                try:
                    client.close()
                except OSError:
                    pass


def handle_client(client):
    name = "Невідомий"
    buffer = b""
    joined = False

    try:
        # Отримання імені
        while b"\n" not in buffer:
            data = client.recv(4096)

            if not data:
                return

            buffer += data

        raw_name, buffer = buffer.split(b"\n", 1)
        name = raw_name.decode("utf-8", errors="replace").strip().replace("|", "")

        if not name:
            return

        with lock:
            clients.append(client)
            joined = True

        print("Отримано ім'я:", name)
        broadcast(f"SYS|{name} приєднався до чату")

        # Отримання повідомлень
        while True:
            while b"\n" in buffer:
                raw_message, buffer = buffer.split(b"\n", 1)
                message = raw_message.decode("utf-8", errors="replace").strip()

                if message:
                    print(name + ": " + message)
                    broadcast(f"MSG|{name}|{message}")

            data = client.recv(4096)

            if not data:
                break

            buffer += data

    except OSError:
        pass

    finally:
        with lock:
            if client in clients:
                clients.remove(client)

        try:
            client.close()
        except OSError:
            pass

        if joined:
            print(name, "відключився")
            broadcast(f"SYS|{name} покинув чат")


def main():
    server = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    server.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)

    server.bind((HOST, PORT))
    server.listen()

    print("LogiTalk запущено!")
    print(f"Сервер працює на порту {PORT}")

    try:
        while True:
            client, address = server.accept()
            print("Нове підключення:", address)

            threading.Thread(
                target=handle_client,
                args=(client,),
                daemon=True
            ).start()

    except KeyboardInterrupt:
        print("\nЗупинка сервера...")

    finally:
        server.close()


if __name__ == "__main__":
    main()