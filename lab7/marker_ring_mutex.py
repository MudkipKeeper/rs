import threading
import queue
import time
import random

class TokenRingNode:
    def __init__(self, node_id, total_nodes):
        self.id = node_id
        self.next_node = None
        self.inbox = queue.Queue()
        self.wants_resource = False

    def start(self):
        threading.Thread(target=self._run, daemon=True).start()

    def _run(self):
        while True:
            msg = self.inbox.get()
            if msg == 'TOKEN':
                print(f"[Узел {self.id}] Получил токен.")
                
                if self.wants_resource:
                    print(f" ---> [Узел {self.id}] ВОШЕЛ в критическую секцию")
                    time.sleep(1)
                    print(f" <--- [Узел {self.id}] ВЫШЕЛ из критической секции")
                    self.wants_resource = False
                
                time.sleep(0.2)
                print(f"[Узел {self.id}] Передает токен узлу {self.next_node.id}")
                self.next_node.inbox.put('TOKEN')

def node_worker(node):
    time.sleep(random.uniform(0.5, 2.0))
    print(f"*** Узел {node.id} захотел получить доступ к ресурсу ***")
    node.wants_resource = True

if __name__ == "__main__":
    print("=== Алгоритм кольца токенов ===")
    NUM_NODES = 4
    nodes = [TokenRingNode(i, NUM_NODES) for i in range(NUM_NODES)]

    for i in range(NUM_NODES):
        nodes[i].next_node = nodes[(i + 1) % NUM_NODES]
        nodes[i].start()

    threads = []
    for n in nodes:
        t = threading.Thread(target=node_worker, args=(n,))
        threads.append(t)
        t.start()

    nodes[0].inbox.put('TOKEN')

    for t in threads:
        t.join()
        
    time.sleep(3)
    print("Завершение симуляции.")
