import socket
import threading
import tkinter as tk
from tkinter import scrolledtext, messagebox

class QueueClient:
    def __init__(self):
        self.root = tk.Tk()
        self.root.title("Клиент Очереди (Чат)")
        self.root.geometry("400x350")
        
        self.sock = None

        top_frame = tk.Frame(self.root)
        top_frame.pack(pady=5, fill=tk.X, padx=10)

        tk.Label(top_frame, text="IP сервера:").grid(row=0, column=0, sticky='w')
        self.ip_entry = tk.Entry(top_frame, width=15)
        self.ip_entry.insert(0, "127.0.0.1")
        self.ip_entry.grid(row=0, column=1, padx=5)

        tk.Label(top_frame, text="Ваш Ник:").grid(row=1, column=0, sticky='w')
        self.nick_entry = tk.Entry(top_frame, width=15)
        self.nick_entry.insert(0, "User")
        self.nick_entry.grid(row=1, column=1, padx=5, pady=5)

        self.btn_connect = tk.Button(top_frame, text="Подключиться", command=self.connect_to_queue)
        self.btn_connect.grid(row=0, column=2, rowspan=2, padx=10)

        self.chat_area = scrolledtext.ScrolledText(self.root, state='disabled', wrap=tk.WORD, height=10)
        self.chat_area.pack(padx=10, pady=5, fill=tk.BOTH, expand=True)

        bot_frame = tk.Frame(self.root)
        bot_frame.pack(pady=5, fill=tk.X, padx=10)

        self.msg_entry = tk.Entry(bot_frame, state=tk.DISABLED)
        self.msg_entry.pack(side=tk.LEFT, fill=tk.X, expand=True, padx=(0, 5))
        self.msg_entry.bind("<Return>", lambda e: self.send_message())

        self.btn_send = tk.Button(bot_frame, text="Отправить", command=self.send_message, state=tk.DISABLED)
        self.btn_send.pack(side=tk.RIGHT)

        self.root.protocol("WM_DELETE_WINDOW", self.on_closing)
        self.root.mainloop()

    def connect_to_queue(self):
        ip = self.ip_entry.get().strip()
        self.nickname = self.nick_entry.get().strip()

        if not self.nickname:
            messagebox.showwarning("Внимание", "Введите никнейм!")
            return

        try:
            self.sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
            self.sock.connect((ip, 5050))

            self.ip_entry.config(state=tk.DISABLED)
            self.nick_entry.config(state=tk.DISABLED)
            self.btn_connect.config(state=tk.DISABLED)
            self.msg_entry.config(state=tk.NORMAL)
            self.btn_send.config(state=tk.NORMAL)
            self.msg_entry.focus()

            threading.Thread(target=self.receive_messages, daemon=True).start()

            self.send_raw(f"{self.nickname}||вошел в чат")
        except Exception as e:
            messagebox.showerror("Ошибка", f"Не удалось подключиться: {e}")

    def send_message(self):
        text = self.msg_entry.get().strip()
        if text and self.sock:
            self.send_raw(f"{self.nickname}||{text}")
            self.msg_entry.delete(0, tk.END)

    def send_raw(self, string_data):
        try:
            self.sock.send(string_data.encode('utf-8'))
        except:
            messagebox.showerror("Ошибка", "Связь с сервером потеряна.")

    def receive_messages(self):
        while True:
            try:
                data = self.sock.recv(1024)
                if not data:
                    break
                self.root.after(0, self._append_text, data.decode('utf-8'))
            except:
                break

    def _append_text(self, message):
        self.chat_area.config(state='normal')
        self.chat_area.insert(tk.END, message + '\n')
        self.chat_area.yview(tk.END)
        self.chat_area.config(state='disabled')


    def on_closing(self):
        if self.sock:
            try:
                self.send_raw(f"{self.nickname}||покинул чат")
                self.sock.close()
            except:
                pass
        self.root.destroy()

if __name__ == "__main__":
    app = QueueClient()
