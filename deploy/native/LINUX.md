# Platewise 2.3.2 | Native Linux server | NVIDIA L40S

Use a normal account with a private writable executable folder under /data.
No sudo, Docker, system service or pip install. This is a new installation.
Do not overwrite your old server or point two services at the same data.

For an upgrade from native 2.3.0 or 2.3.1, finish active jobs, save recovery files,
stop the old service with its ./stop.sh and back up platewise-native-state.
Extract 2.3.2 alongside the old directory to reuse the same state.

## Prerequisites

Linux x86-64 with Bash 4+, glibc 2.28+, iproute2, GNU core utilities,
tar, gzip, nohup, grep, a working NVIDIA driver compatible with CUDA 12.6
and permission to access the L40S. Allow at least 6 GiB for the kit and
runtime plus job storage. The runtime bundles Python, CUDA user libraries,
cuDNN, ONNX Runtime GPU and models. The host driver is external.

## Install

Copy the .tar.gz and .sha256 into /data. If you use a private subfolder
instead, change the first command accordingly. Stop at any error.

    cd /data
    sha256sum -c Platewise-Linux-L40S-2.3.2.tar.gz.sha256
    nvidia-smi
    umask 077
    tar -xzf Platewise-Linux-L40S-2.3.2.tar.gz
    cd Platewise-Linux-L40S-2.3.2
    ./install.sh

The installer checks the GPU, models and files automatically. To run just
those checks, use ./check.sh. Setup reads local interface and routing data
without contacting external sites. It prefers the default route and uses
the selected interface mask for the proposed client subnet. If there is
no default route, check the proposed interface carefully. All assigned
unicast server IPv4 ranges including 13.x.x.x are supported.

Review the proposed address, allowed clients, free ports, Chrome URL
and data folder. Type a letter and press Enter.

- A approves the displayed settings, saves them and starts the server.
- I selects another assigned server IP by number or address. The subnet
  and port are recalculated. Review them again.
- C changes allowed client IPs or CIDR networks, separated by commas.
- P selects another free port or a custom port from 1024 through 65535.
- Q cancels without changing the saved network configuration.

For a team on the same trusted subnet, normally just type A. The app
uses unencrypted HTTP. Keep access inside the trusted isolated network.
If upgrading, keep the old address and port for existing Chrome profiles.
Open the displayed URL after the startup check succeeds.

Host firewall rules must already permit the chosen port. No changes are
made to them. Use a separate Chrome profile per user. Save Jobs → Job
recovery → Download recovery file privately. A copy grants full access.
Watchlists and training are shared. Browser profiles do not verify identity.

## Manage

    ./status.sh
    tail -n 80 server.log

After work finishes use ./stop.sh to stop, ./start.sh to restart, or
./uninstall.sh to stop and remove the program directory after confirmation.
Keep other files outside that directory. Re-run ./install.sh while stopped
to pick a different port. Save recovery files before changing ports.
After reboot or site logout cleanup run ./start.sh again. No boot service
is installed. Back up the sibling platewise-native-state directory including
hidden files while stopped. No previous Docker data is imported.

## Acceptance

Confirm the check prints the expected GPU and passes the model and sample
checks. Upload a known photo and video. Confirm processing on nvidia-smi.
Open another Chrome profile and check that it has an empty list. Confirm
that the original profile and its recovery file can access the first job.
Validate throughput and recovery locally before production use.
