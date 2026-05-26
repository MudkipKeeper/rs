import socket
import threading
import struct
import tkinter as tk
from tkinter import scrolledtext, messagebox
from datetime import datetime

MCAST_GRP = '235.5.5.1'
MCAST_PORT = 8001

class UdpChatApp:
    def __init__(self):
        self.root = tk.Tk()
        self.root.title("UDP Чат (Multicast)")
        self.root.geometry("450x450")
        
        self.sock = None
        self.alive = False
        self.username = ""

        top_frame = tk.Frame(self.root)
        top_frame.pack(pady=5, fill=tk.X, padx=10)

        tk.Label(top_frame, text="Имя в чате:").grid(row=0, column=0, padx=5)
        self.userNameTextBox = tk.Entry(top_frame, width=15)
        self.userNameTextBox.insert(0, "User1")
        self.userNameTextBox.grid(row=0, column=1, padx=5)

        self.loginButton = tk.Button(top_frame, text="Вход", command=self.login)
        self.loginButton.grid(row=0, column=2, padx=5)

        self.logoutButton = tk.Button(top_frame, text="Выход", command=self.logout, state=tk.DISABLED)
        self.logoutButton.grid(row=0, column=3, padx=5)

        self.chatTextBox = scrolledtext.ScrolledText(self.root, state='disabled', wrap=tk.WORD, height=15)
        self.chatTextBox.pack(padx=10, pady=5, fill=tk.BOTH, expand=True)

        bottom_frame = tk.Frame(self.root)
        bottom_frame.pack(pady=5, fill=tk.X, padx=10)

        tk.Label(bottom_frame, text="Кому (пусто = всем):").grid(row=0, column=0, sticky='w')
        self.targetUserTextBox = tk.Entry(bottom_frame, width=15, state=tk.DISABLED)
        self.targetUserTextBox.grid(row=0, column=1, padx=5, sticky='w')

        self.messageTextBox = tk.Text(bottom_frame, height=3, width=30, state=tk.DISABLED)
        self.messageTextBox.grid(row=1, column=0, columnspan=2, pady=5, sticky='we')

        self.sendButton = tk.Button(bottom_frame, text="Отправить", command=self.send_message, state=tk.DISABLED, height=2)
        self.sendButton.grid(row=1, column=2, padx=5)

        self.root.protocol("WM_DELETE_WINDOW", self.on_closing)
        self.root.mainloop()

    def login(self):
        self.username = self.userNameTextBox.get().strip()
        if not self.username:
            messagebox.showwarning("Ошибка", "Введите имя!")
            return

        try:
            self.sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM, socket.IPPROTO_UDP)

            self.sock.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
            self.sock.bind(('', MCAST_PORT))

            mreq = struct.pack("4sl", socket.inet_aton(MCAST_GRP), socket.INADDR_ANY)
            self.sock.setsockopt(socket.IPPROTO_IP, socket.IP_ADD_MEMBERSHIP, mreq)

            self.alive = True

            threading.Thread(target=self.receive_messages, daemon=True).start()

            self._send_raw(f"SYS|:|{self.username}|:|вошел в чат")

            self.loginButton.config(state=tk.DISABLED)
            self.userNameTextBox.config(state=tk.DISABLED)
            self.logoutButton.config(state=tk.NORMAL)
            self.messageTextBox.config(state=tk.NORMAL)
            self.targetUserTextBox.config(state=tk.NORMAL)
            self.sendButton.config(state=tk.NORMAL)

        except Exception as e:
            messagebox.showerror("Ошибка", f"Не удалось подключиться: {e}")

    def logout(self):
        if self.alive:
            self._send_raw(f"SYS|:|{self.username}|:|покидает чат")
            self.alive = False
            try:
                self.sock.setsockopt(socket.IPPROTO_IP, socket.IP_DROP_MEMBERSHIP, 
                                     struct.pack("4sl", socket.inet_aton(MCAST_GRP), socket.INADDR_ANY))
                self.sock.close()
            except:
                pass

        self.loginButton.config(state=tk.NORMAL)
        self.userNameTextBox.config(state=tk.NORMAL)
        self.logoutButton.config(state=tk.DISABLED)
        self.messageTextBox.config(state=tk.DISABLED)
        self.targetUserTextBox.config(state=tk.DISABLED)
        self.sendButton.config(state=tk.DISABLED)

    def receive_messages(self):
        while self.alive:
            try:
                data, addr = self.sock.recvfrom(1024)
                message = data.decode('utf-8')

                parts = message.split("|:|")
                msg_type = parts[0]
                sender = parts[1]
                ip_address = addr[0]
                
                time_str = datetime.now().strftime("%H:%M")
                display_text = ""

                if msg_type == "SYS":
                    display_text = f"[{time_str}] *** {sender} {parts[2]} ***"
                
                elif msg_type == "ALL":
                    text = parts[2]
                    display_text = f"[{time_str}] [{ip_address}] {sender}: {text}"
                
                elif msg_type == "PRIV":
                    target = parts[2]
                    text = parts[3]
                    if self.username == target:
                        display_text = f"[{time_str}] [ЛИЧНО ОТ {sender}]: {text}"
                    elif self.username == sender:
                        display_text = f"[{time_str}] [Вы для {target}]: {text}"

                if display_text:
                    self.root.after(0, self.update_chat_window, display_text)

            except OSError:
                break
            except Exception as e:
                print(f"Ошибка приема: {e}")

    def send_message(self):
        text = self.messageTextBox.get("1.0", tk.END).strip()
        target_user = self.targetUserTextBox.get().strip()

        if text:
            if target_user:
                self._send_raw(f"PRIV|:|{self.username}|:|{target_user}|:|{text}")
            else:
                self._send_raw(f"ALL|:|{self.username}|:|{text}")

            self.messageTextBox.delete("1.0", tk.END)

    def _send_raw(self, string_data):
        if self.sock:
            try:
                data = string_data.encode('utf-8')
                self.sock.sendto(data, (MCAST_GRP, MCAST_PORT))
            except Exception as e:
                messagebox.showerror("Ошибка", f"Ошибка отправки: {e}")

    def update_chat_window(self, message):
        self.chatTextBox.config(state='normal')
        self.chatTextBox.insert(tk.END, message + "\n")
        self.chatTextBox.yview(tk.END)
        self.chatTextBox.config(state='disabled')

    def on_closing(self):
        self.logout()
        self.root.destroy()

if __name__ == "__main__":
    app = UdpChatApp()