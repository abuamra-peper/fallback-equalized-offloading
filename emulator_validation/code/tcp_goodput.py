"""Post hoc: TCP goodput timed at the receiver, because iperf3 reported more than the link rate at 1 Mbit/s over its short window."""
from harness import *
RX = ("import socket,sys,time\nl=socket.create_server((sys.argv[1],7000));c,_=l.accept();r=[]\n"
      "while (b:=c.recv(65536)): r.append((time.monotonic(),len(b)))\n"
      "a=r[0][0]+3;z=r[-1][0]\nprint(sum(n for t,n in r if a<t<=z)*8/(z-a)/1e6)")
TX = ("import socket,sys,time\ns=socket.create_connection((sys.argv[1],7000));e=time.monotonic()+12\nwhile time.monotonic()<e: s.sendall(b'x'*16000)\n")
for mbit in (1, 4, 20):
    e = Emulator([x for k in (0, 1) for x in link(k, rate=mbit * 1e6, delay=20, queue=256000)], 60, f"G_r{mbit}")
    r = e.spawn("edge", ["python3", "-c", RX, ADDR["edge"]]); time.sleep(.5); e.spawn("dev", ["python3", "-c", TX, ADDR["edge"]]).wait()
    g = float(r.communicate()[0]); e.stop()
    rec = dict(mbit=mbit, goodput=g, ceiling=mbit * 1448 / 1500); open(f"{ROOT}/results/tcp_goodput.jsonl", "a").write(json.dumps(rec) + "\n"); print(rec, flush=True)
