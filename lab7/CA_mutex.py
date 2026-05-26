import threading
import queue
import time
import random

class CentralizedCoordinator:
    def __init__(self, num_processes):
        self.request_queue = queue.Queue()
        self.reply_queues = {i: queue.Queue() for i in range(num_processes)}
        self.resource_in_use = False
        self.deferred_requests = []

    def start(self):
        threading.Thread(target=self._run, daemon=True).start()

    def _run(self):
        print("[Координатор] Запущен")
        while True:
            msg_type, proc_id = self.request_queue.get()
            
            if msg_type == 'REQUEST':
                if not self.resource_in_use:
                    self.resource_in_use = True
                    print(f"[Координатор] Ресурс свободен. Разрешение процессу {proc_id}")
                    self.reply_queues[proc_id].put('GRANT')
                else:
                    print(f"[Координатор] Ресурс занят. Процесс {proc_id} поставлен в очередь")
                    self.deferred_requests.append(proc_id)
            
            elif msg_type == 'RELEASE':
                print(f"[Координатор] Процесс {proc_id} освободил ресурс")
                self.resource_in_use = False
                if self.deferred_requests:
                    next_proc = self.deferred_requests.pop(0)
                    self.resource_in_use = True
                    print(f"[Координатор] Разрешение процессу {next_proc} из очереди")
                    self.reply_queues[next_proc].put('GRANT')

def process_node(proc_id, coordinator):
    time.sleep(random.uniform(0.1, 1.0))
    
    print(f"[Процесс {proc_id}] Запрашивает доступ к ресурсу...")
    coordinator.request_queue.put(('REQUEST', proc_id))

    coordinator.reply_queues[proc_id].get()

    print(f" ---> [Процесс {proc_id}] ВОШЕЛ в критическую секцию")
    time.sleep(1)
    print(f" <--- [Процесс {proc_id}] ВЫШЕЛ из критической секции")

    coordinator.request_queue.put(('RELEASE', proc_id))

if __name__ == "__main__":
    print("=== Централизованный алгоритм ===")
    NUM_PROCESSES = 3
    coord = CentralizedCoordinator(NUM_PROCESSES)
    coord.start()

    threads = []
    for i in range(NUM_PROCESSES):
        t = threading.Thread(target=process_node, args=(i, coord))
        threads.append(t)
        t.start()

    for t in threads:
        t.join()
    time.sleep(0.5)
