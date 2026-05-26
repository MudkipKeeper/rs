import threading
import queue
import time

class Process(threading.Thread):
    def __init__(self, process_id, all_processes):
        super().__init__()
        self.id = process_id
        self.all_processes = all_processes
        self.inbox = queue.Queue()
        self.active = True
        self.coordinator_id = None
        self.in_election = False

    def send_message(self, target_id, msg_type, sender_id):
        if self.all_processes[target_id].active:
            self.all_processes[target_id].inbox.put((msg_type, sender_id))

    def start_election(self):
        print(f"[Процесс {self.id}] Замечает сбой и НАЧИНАЕТ ВЫБОРЫ!")
        self.in_election = True
        higher_processes = [p_id for p_id in self.all_processes if p_id > self.id]
        
        if not higher_processes:
            self.declare_victory()
            return

        for p_id in higher_processes:
            print(f"  -> [Процесс {self.id}] отправляет ВЫБОР процессу {p_id}")
            self.send_message(p_id, 'ELECTION', self.id)

        time.sleep(1)

        if self.in_election:
            print(f"[Процесс {self.id}] Никто не ответил. Я самый старший!")
            self.declare_victory()

    def declare_victory(self):
        self.coordinator_id = self.id
        self.in_election = False
        print(f"\n*** [Процесс {self.id}] ПОБЕДИЛ! Объявляет себя КООРДИНАТОРОМ ***")
        for p_id in self.all_processes:
            if p_id != self.id:
                self.send_message(p_id, 'COORDINATOR', self.id)

    def run(self):
        while True:
            if not self.active:
                time.sleep(0.5)
                continue

            try:
                msg_type, sender_id = self.inbox.get(timeout=0.5)
                
                if msg_type == 'ELECTION':
                    print(f"  <- [Процесс {self.id}] получил ВЫБОР от {sender_id}. Отвечает OK.")
                    self.send_message(sender_id, 'OK', self.id)
                    if not self.in_election:
                        threading.Thread(target=self.start_election).start()

                elif msg_type == 'OK':
                    print(f"  <- [Процесс {self.id}] получил OK от {sender_id}. Уступает.")
                    self.in_election = False

                elif msg_type == 'COORDINATOR':
                    self.coordinator_id = sender_id
                    self.in_election = False
                    print(f"[Процесс {self.id}] признает нового координатора: {sender_id}")

            except queue.Empty:
                pass


if __name__ == "__main__":
    print("=== ДЕМОНСТРАЦИЯ АЛГОРИТМА ХУЛИГАНА ===\n")

    processes = {}
    for i in range(8):
        processes[i] = Process(i, processes)
        processes[i].daemon = True
        processes[i].start()
        processes[i].coordinator_id = 7

    time.sleep(1)
    
    print("\n--- Имитация сбоя координатора (Процесс 7) ---")
    processes[7].active = False
    
    time.sleep(1)

    processes[4].start_election()
    
    time.sleep(5)
    print("\n--- Имитация восстановления Процесса 7 ---")
    processes[7].active = True
    processes[7].start_election()
    
    time.sleep(3)
    print("\nЗавершение симуляции.")
