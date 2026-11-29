# TCP/UDP Network Quiz

An English-language desktop quiz for Computer Networks Assignment No. 4. A single Python command starts the quiz server and the player window on the same computer. They communicate through TCP and UDP sockets on the loopback interface (127.0.0.1).

![Quiz in progress with three answer choices and 14 seconds remaining](screenshot.png)

## Run

Tested on Windows with Python 3.12 and Tk 8.6. The app uses the Python standard library and requires a graphical desktop with Tkinter available.

Download and extract the project, open a terminal in the folder containing `quiz.py`, and run

```sh
python quiz.py
```

## Protocol design

TCP carries newline-delimited JSON for timer-port registration, the question, the answer and the result. UDP carries a single remaining-time value per datagram. Each new value is sufficient to update the display, so missing an update does not require retransmission. The server uses its own monotonic clock to enforce the deadline. The operating system assigns the ports automatically.

Codex assisted with implementation and with checking correct answers, incorrect answers, timeouts, and replay through the Tkinter interface.
