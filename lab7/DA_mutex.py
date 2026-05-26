import threading
import queue
import time
import random

class DistributedNode:
    def __init__(self, node_id, total_nodes):
        self.id = node_id
        self.total_nodes = total_nodes
        self.clock = 0
        self.state = 'RELEASED'
        self.inbox = queue.Queue()
        self.deferred_requests = []
        self.ok_count = 0
        self.peers = []
        self.lock = threading.Lock()

    def start(self):
        threading.Thread(target=self._listener, daemon=True).start()

    def _listener(self):
        while True:
            msg_type, msg_clock, sender_id = self.inbox.get()
            with self.lock:
                self.clock = max(self.clock, msg_clock) + 1
                
                if msg_type == 'REQUEST':
                    if self.state == 'RELEASED' or \
                       (self.state == 'WANTED' and (msg_clock < self.clock or (msg_clock == self.clock and sender_id < self.id))):
                        print(f"  [Узел {self.id}] Отправляет OK узлу {sender_id}")
                        self.peers[sender_id].inbox.put(('OK', self.clock, self.id))
                    else:
                        print(f"  [Узел {self.id}] Откладывает запрос от {sender_id}")
                        self.deferred_requests.append(sender_id)
                
                elif msg_type == 'OK':
                    self.ok_count += 1

    def request_cs(self):
        time.sleep(random.uniform(0.1, 1.0))
        with self.lock:
            self.state = 'WANTED'
            self.clock += 1
            request_clock = self.clock
            self.ok_count = 0
            
        print(f"[Узел {self.id}] Хочет в КС. Рассылка запросов с меткой {request_clock}")
        for peer in self.peers:
            if peer.id != self.id:
                peer.inbox.put(('REQUEST', request_clock, self.id))

        while True:
            with self.lock:
                if self.ok_count == self.total_nodes - 1:
                    self.state = 'HELD'
                    break
            time.sleep(0.05)

        print(f" ---> [Узел {self.id}] ВОШЕЛ в критическую секцию")
        time.sleep(1)
        print(f" <--- [Узел {self.id}] ВЫШЕЛ из критической секции")

        with self.lock:
            self.state = 'RELEASED'
            for peer_id in self.deferred_requests:
                print(f"  [Узел {self.id}] Отправляет отложенный OK узлу {peer_id}")
                self.peers[peer_id].inbox.put(('OK', self.clock, self.id))
            self.deferred_requests = []

if __name__ == "__main__":
    print("=== Распределенный алгоритм ===")
    NUM_NODES = 3
    nodes = [DistributedNode(i, NUM_NODES) for i in range(NUM_NODES)]

    for n in nodes:
        n.peers = nodes
        n.start()

    threads = []
    for n in nodes:
        t = threading.Thread(target=n.request_cs)
        threads.append(t)
        t.start()

    for t in threads:
        t.join()
