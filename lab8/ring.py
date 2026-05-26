import threading
import queue
import time

class RingProcess(threading.Thread):
    def __init__(self, process_id, ring_list):
        super().__init__()
        self.id = process_id
        self.ring_list = ring_list
        self.inbox = queue.Queue()
        self.active = True
        self.coordinator_id = None

    def get_next_active_neighbor(self):
        idx = self.ring_list.index(self)
        for i in range(1, len(self.ring_list)):
            next_idx = (idx + i) % len(self.ring_list)
            if self.ring_list[next_idx].active:
                return self.ring_list[next_idx]
        return self

    def send_to_next(self, msg_type, data):
        neighbor = self.get_next_active_neighbor()
        print(f"  -> [Процесс {self.id}] передает {msg_type}{data} процессу {neighbor.id}")
        neighbor.inbox.put((msg_type, data))

    def start_election(self):
        print(f"\n[Процесс {self.id}] замечает сбой координатора. Инициализирует ВЫБОРЫ.")
        election_list = [self.id]
        self.send_to_next('ELECTION', election_list)

    def run(self):
        while True:
            if not self.active:
                time.sleep(0.5)
                continue

            try:
                msg_type, data = self.inbox.get(timeout=0.5)

                if msg_type == 'ELECTION':
                    election_list = data
                    time.sleep(0.5)
                    
                    if self.id in election_list:
                        new_coordinator = max(election_list)
                        print(f"\n*** [Процесс {self.id}] круг замкнулся! Список: {election_list}. Победитель: {new_coordinator} ***")
                        self.coordinator_id = new_coordinator
                        self.send_to_next('COORDINATOR', new_coordinator)
                    else:
                        election_list.append(self.id)
                        self.send_to_next('ELECTION', election_list)

                elif msg_type == 'COORDINATOR':
                    new_coordinator = data
                    if self.coordinator_id == new_coordinator:
                        print(f"     [Процесс {self.id}] знает победителя {new_coordinator}. Круг оповещения завершен.")
                    else:
                        self.coordinator_id = new_coordinator
                        print(f"  <- [Процесс {self.id}] признает нового координатора: {new_coordinator}")
                        time.sleep(0.5)
                        self.send_to_next('COORDINATOR', new_coordinator)

            except queue.Empty:
                pass

if __name__ == "__main__":
    print("=== ДЕМОНСТРАЦИЯ КОЛЬЦЕВОГО АЛГОРИТМА ===\n")

    ring = []
    for i in range(7):
        p = RingProcess(i, ring)
        p.daemon = True
        ring.append(p)
        
    for p in ring:
        p.coordinator_id = 6
        p.start()

    time.sleep(1)
    
    print("--- Координатор (Процесс 6) выходит из строя ---")
    ring[6].active = False
    time.sleep(1)

    ring[2].start_election()
    
    time.sleep(6)
    print("\nЗавершение симуляции.")
