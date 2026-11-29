import json
import math
import queue
import select
import socket
import threading
import time
import tkinter as tk
from contextlib import closing


HOST = "127.0.0.1"
LIMIT = 15
QUESTION = "Which protocol sends data without first establishing a connection?"
OPTIONS = ["TCP", "UDP", "Both TCP and UDP"]
CORRECT = 1


def send_message(conn, value):
    # TCP에는 메시지 경계가 없으므로 JSON 한 줄을 메시지 하나로 사용한다.
    conn.sendall((json.dumps(value, ensure_ascii=False) + "\n").encode())


def receive_line(reader):
    line = reader.readline()
    if not line:
        raise EOFError("Connection closed.")
    return json.loads(line)


def serve(listener, duration=LIMIT):
    with listener, closing(listener.accept()[0]) as conn, conn.makefile("rb") as reader:
        with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as udp:
            port = receive_line(reader)["udp_port"]
            send_message(conn, {"question": QUESTION, "options": OPTIONS})
            deadline = time.monotonic() + duration
            choice = None
            previous = None
            while True:
                left = deadline - time.monotonic()
                if left <= 0:
                    break
                seconds = math.ceil(left)
                if seconds != previous:
                    udp.sendto(str(seconds).encode(), (HOST, port))
                    previous = seconds
                ready, _, _ = select.select([conn], [], [], left - (seconds - 1))
                if ready:
                    try:
                        answer = receive_line(reader)["answer"]
                    except (EOFError, ConnectionError):
                        return
                    if time.monotonic() < deadline:
                        choice = answer
                    break
            status = "Time expired." if choice is None else ("Correct!" if choice == CORRECT else "Incorrect.")
            send_message(conn, {"result": status, "correct": OPTIONS[CORRECT]})


def read_tcp(conn, messages):
    try:
        with conn.makefile("rb") as reader:
            messages.put(("question", receive_line(reader)))
            messages.put(("result", receive_line(reader)))
    except (OSError, EOFError, ValueError):
        messages.put(("error", "Lost connection to the server."))


class Quiz:
    def __init__(self, root):
        self.root = root
        root.title("Network Quiz")
        frame = tk.Frame(root, padx=28, pady=24)
        frame.pack(fill="both", expand=True)
        self.timer = tk.Label(frame, text="UDP · Time left: —", fg="#186856")
        self.timer.pack(anchor="e")
        self.prompt = tk.Label(frame, text="Network Quiz", font=("Segoe UI", 15, "bold"),
                               wraplength=420, justify="left")
        self.prompt.pack(anchor="w", pady=15)
        self.options = tk.Frame(frame)
        self.options.pack(fill="x")
        self.status = tk.Label(frame, text="You have 15 seconds to answer.", anchor="w")
        self.status.pack(fill="x", pady=8)
        self.start_button = tk.Button(frame, text="Start quiz", command=self.start)
        self.start_button.pack(fill="x")
        self.conn = self.udp = None
        root.protocol("WM_DELETE_WINDOW", self.close)

    def start(self):
        for widget in self.options.winfo_children():
            widget.destroy()
        self.start_button.pack_forget()
        self.timer.config(text="UDP · Time left: —")
        self.status.config(text="TCP · Waiting for question…")
        self.messages = queue.Queue()
        self.last_seconds = LIMIT + 1
        self.udp = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        self.udp.bind((HOST, 0))
        self.udp.setblocking(False)
        listener = socket.socket()
        listener.bind((HOST, 0))
        listener.listen(1)
        address = listener.getsockname()
        threading.Thread(target=serve, args=(listener,), daemon=True).start()
        self.conn = socket.create_connection(address)
        send_message(self.conn, {"udp_port": self.udp.getsockname()[1]})
        threading.Thread(target=read_tcp, args=(self.conn, self.messages), daemon=True).start()
        self.poll()

    def poll(self):
        while True:
            try:
                data, _ = self.udp.recvfrom(32)
            except BlockingIOError:
                break
            self.last_seconds = min(self.last_seconds, int(data))
            self.timer.config(text=f"UDP · Time left: {self.last_seconds} s")
        while not self.messages.empty():
            kind, value = self.messages.get_nowait()
            if kind == "question":
                self.prompt.config(text=value["question"])
                self.status.config(text="TCP · Question received. Choose an answer.")
                for index, label in enumerate(value["options"]):
                    tk.Button(self.options, text=label, command=lambda i=index: self.answer(i)
                              ).pack(fill="x", pady=2)
            else:
                result = value if kind == "error" else f'{value["result"]}   ·   Answer: {value["correct"]}'
                self.finish(result)
                return
        self.root.after(50, self.poll)

    def answer(self, index):
        self.disable_options()
        try:
            send_message(self.conn, {"answer": index})
        except ConnectionError:
            # 제한 시간이 막 끝났으면 TCP 수신 스레드가 최종 결과를 전달한다.
            return
        self.status.config(text="TCP · Answer sent.")

    def disable_options(self):
        for button in self.options.winfo_children():
            button.config(state="disabled")

    def finish(self, result):
        self.disable_options()
        self.status.config(text=f"TCP · {result}")
        self.timer.config(text="Quiz complete")
        self.conn.close()
        self.udp.close()
        self.start_button.config(text="Try again")
        self.start_button.pack(fill="x")

    def close(self):
        if self.conn is not None and self.conn.fileno() >= 0:
            self.conn.shutdown(socket.SHUT_RDWR)
            self.conn.close()
        if self.udp is not None:
            self.udp.close()
        self.root.destroy()


if __name__ == "__main__":
    window = tk.Tk()
    Quiz(window)
    window.mainloop()
