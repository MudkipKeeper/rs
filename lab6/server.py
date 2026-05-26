import socket
import threading
import queue
import tkinter as tk
from tkinter import scrolledtext

class MessageQueueServer:
    def __init__(self, host='0.0.0.0', port=5050):
        self.host = host
        self.port = port

        self.msg_queue = queue.Queue()
        self.clients = [] # Список для рассылки (Задание 6)
        self._continue = True

        self.root = tk.Tk()
        local_ip = socket.gethostbyname(socket.gethostname())
        self.root.title(f"Сервер очередей | IP: {local_ip}")
        self.root.geometry("450x300")

        self.chat_area = scrolledtext.ScrolledText(self.root, state='disabled', wrap=tk.WORD)
        self.chat_area.pack(padx=10, pady=10, fill=tk.BOTH, expand=True)

        self.server_sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        self.server_sock.bind((self.host, self.port))
        self.server_sock.listen()

        self.log("Очередь сообщений создана. Ожидание клиентов...")

        threading.Thread(target=self.accept_clients, daemon=True).start()

        threading.Thread(target=self.process_queue, daemon=True).start()

        self.root.protocol("WM_DELETE_WINDOW", self.on_closing)
        self.root.mainloop()

    def log(self, message):
        self.root.after(0, self._append_text, message)

    def _append_text(self, message):
        self.chat_area.config(state='normal')
        self.chat_area.insert(tk.END, message + '\n')
        self.chat_area.yview(tk.END)
        self.chat_area.config(state='disabled')

    def accept_clients(self):
        while self._continue:
            try:
                client_sock, addr = self.server_sock.accept()
                self.clients.append(client_sock)
                threading.Thread(target=self.listen_client, args=(client_sock,), daemon=True).start()
            except:
                break

    def listen_client(self, client_sock):
        while self._continue:
            try:
                data = client_sock.recv(1024)
                if not data:
                    break
                self.msg_queue.put((data, client_sock))
            except:
                break
        if client_sock in self.clients:
            self.clients.remove(client_sock)
        client_sock.close()

    def process_queue(self):
        while self._continue:
            try:
                data, sender_sock = self.msg_queue.get(timeout=1.0)
                
                message_str = data.decode('utf-8')

                if "||" in message_str:
                    label, body = message_str.split("||", 1)
                    display_msg = f">> {label} : {body}"
                else:
                    display_msg = f">> {message_str}"

                self.log(display_msg)

                self.broadcast(display_msg.encode('utf-8'))
                
                self.msg_queue.task_done()
            except queue.Empty:
                continue
            except Exception as e:
                print(f"Ошибка очереди: {e}")


    def broadcast(self, data):
        for client in self.clients:
            try:
                client.send(data)
            except:
                pass

    def on_closing(self):
        self._continue = False
        self.server_sock.close()
        self.root.destroy()

if __name__ == "__main__":
    app = MessageQueueServer()
