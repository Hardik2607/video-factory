#!/usr/bin/env python3
"""Record a REAL terminal session (command + output with timestamps) for honest replay in a video.

  capture.py OUT.json -- <command ...>             run one command in a pty, log output chunks with times
  capture.py OUT.json --gpu 0.5 -- <command ...>   also sample GPU memory/util every 0.5 s while it runs
  capture.py OUT.json --until-url URL -- <cmd>     stop when URL answers (servers); process keeps running

Output JSON: {"cmd", "cwd", "started", "events": [[t_seconds, "text"], ...], "gpu": [[t, mem_mib, util_pct], ...], "exit"}
Nothing is edited: the video replays these events at their real times (speed-ups must be labelled on screen).
"""
import json, os, pty, select, subprocess, sys, threading, time, urllib.request


def gpu_sampler(samples, t0, every, stop):
    while not stop.is_set():
        try:
            o = subprocess.check_output(["nvidia-smi", "--query-gpu=memory.used,utilization.gpu", "--format=csv,noheader,nounits"], text=True)
            m, u = [int(x) for x in o.split(",")[:2]]
            samples.append([round(time.time() - t0, 2), m, u])
        except Exception:
            pass
        stop.wait(every)


def main():
    argv = sys.argv[1:]
    if "--" not in argv:
        sys.exit(__doc__)
    i = argv.index("--"); opts, cmd = argv[:i], argv[i + 1:]
    out = opts[0]
    gpu_every = float(opts[opts.index("--gpu") + 1]) if "--gpu" in opts else None
    until_url = opts[opts.index("--until-url") + 1] if "--until-url" in opts else None

    t0 = time.time(); events = []; gpu = []; stop = threading.Event()
    if gpu_every:
        threading.Thread(target=gpu_sampler, args=(gpu, t0, gpu_every, stop), daemon=True).start()
    pid, fd = pty.fork()
    if pid == 0:
        os.environ["TERM"] = "xterm-256color"; os.environ["COLUMNS"] = "120"; os.environ["LINES"] = "34"
        os.execvp(cmd[0], cmd)
    code = None
    try:
        while True:
            if until_url:
                if os.waitpid(pid, os.WNOHANG)[0] == 0 and any("exiting due to" in e[1] or "failed to" in e[1] for e in events[-5:]) and time.time() - t0 > 5:
                    events.append([round(time.time() - t0, 2), "\n[server failed to start]\n"]); break
                try:
                    urllib.request.urlopen(until_url, timeout=1)
                    events.append([round(time.time() - t0, 2), f"\n[ready: {until_url}]\n"]); break
                except Exception:
                    pass
            r, _, _ = select.select([fd], [], [], 0.25)
            if r:
                try:
                    data = os.read(fd, 65536)
                except OSError:
                    break
                if not data:
                    break
                text = data.decode(errors="replace")
                sys.stdout.write(text); sys.stdout.flush()
                events.append([round(time.time() - t0, 2), text])
            else:
                done, status = os.waitpid(pid, os.WNOHANG)
                if done:
                    code = os.waitstatus_to_exitcode(status); break
    finally:
        stop.set()
        if code is None and not until_url:
            _, status = os.waitpid(pid, 0); code = os.waitstatus_to_exitcode(status)
        json.dump({"cmd": " ".join(cmd), "cwd": os.getcwd(), "started": time.strftime("%Y-%m-%d %H:%M:%S", time.localtime(t0)),
                   "duration": round(time.time() - t0, 2), "events": events, "gpu": gpu, "exit": code,
                   "still_running_pid": pid if until_url else None}, open(out, "w"), ensure_ascii=False)


if __name__ == "__main__":
    main()
