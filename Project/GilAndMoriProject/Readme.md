# GilAndMoriProject

Final project - Linux and Python course.

The client runs on Debian and communicates with an ARM QEMU board using TCP (port 5000) and Serial over TCP (port 5002).

## Project structure

- `final/` - final client, servers and binary protocol.
- `scripts/` - QEMU and server startup scripts.
- `initial/` - initial TCP and Serial clients.
- `captures/` - recorded traffic.
- `tools/` - PCAP analysis script.

## Running the project

On Debian, from the project directory:

```bash
bash scripts/start_qemu.sh
```

The script uses the course environment at `/home/liran/armsystem` and its existing `run_qemu` script. Copy the server files to the board's NFS root before starting the servers:

```bash
sudo mkdir -p ~/armsystem/outfs2/GilAndMoriProject
sudo cp final/{tcp_server,serial_server,protocol,commands,handler}.py scripts/start_servers.sh ~/armsystem/outfs2/GilAndMoriProject/
```

Inside QEMU:

```bash
cd /GilAndMoriProject
sh start_servers.sh
```

In another Debian terminal, from the project directory:

```bash
python3 final/combined_client.py
python3 final/combined_client.py --test
```

Run the test separately from the continuous client (stop the client first).

## Protocol and tests

Messages contain SOF (AA55), CMD, LEN, PAYLOAD and CRC16. The implemented commands are Alive, Get Sensor Value and Set Sensor Limits. Sensor values are simulated and limits are saved in `limits.json`.

The final self-test passed 14 checks across both channels. Internal error (status 5) was tested separately locally.

## Capture analysis

```bash
PYTHONPATH=final python3 tools/analyze_pcap.py captures/capture.pcap
```

The recorded test contains 28 messages: 26 valid and 2 intentionally corrupted CRC messages.

## Scope

This implementation covers TCP and Serial, without the REST monitor. Limit updates are intended for sequential requests.
