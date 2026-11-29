# TCP/UDP Network Quiz

A English-language desktop quiz for Computer Networks Assignment No. 4. A single Python command starts the quiz server and the player window on the same computer. They communicate through TCP and UDP sockets on the loopback interface (127.0.0.1).

![Quiz in progress with three answer choices and 14 seconds remaining](screenshot.png)

## Run

Tested on Windows with Python 3.12 and Tk 8.6. The app uses the Python standard library and requires a graphical desktop with Tkinter available.

Download and extract the project, open a terminal in the folder containing `quiz.py`, and run

```sh
python quiz.py
```

## Try it

1. Click **Start quiz**. The server sends the question and choices over TCP. The timer in the upper right displays seconds received in UDP datagrams.
2. Choose **UDP**, the correct answer, within 15 seconds. The client sends the selected answer over TCP and displays the server's result. Choose another option to see the incorrect-answer result.
3. Click **Try again** and let the timer expire to see **Time expired.**.

## Protocol design

TCP carries newline-delimited JSON for timer-port registration, the question, the answer and the result. UDP carries a single remaining-time value per datagram. Each new value is sufficient to update the display, so missing an update does not require retransmission. The server uses its own monotonic clock to enforce the deadline. The operating system assigns the ports automatically.

Codex assisted with implementation and with checking correct answers, incorrect answers, timeouts, and replay through the Tkinter interface.
