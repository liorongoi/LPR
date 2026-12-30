# Platewise 2.2.7 for Chrome on a private network

Install once on a Linux x86-64 server. Other computers only need Chrome. This profile uses plain HTTP with no passwords, certificates or Active Directory. All permitted computers share one workspace and can read, change or permanently delete its data. Traffic is unencrypted. Use an isolated trusted LAN only. Never expose this service to the internet, a forwarding proxy or a public network.

## Install

Copy Platewise-Server-2.2.7-x64.tar to a trusted, executable /data folder. Compare its SHA-256 with the release record before installation. Use an empty extraction directory. On the server run

```bash
cd /data
sudo tar -xf Platewise-Server-2.2.7-x64.tar
cd Platewise-Server
sudo ./install.sh
```

Setup checks the package and prerequisites. If it reports that Docker is missing, use `sudo ./install.sh --with-engine` to install the included Docker service. This requires systemd, iptables and cgroups. If Docker is already installed it must be running. The host also needs Bash, iproute2, tar, gzip and standard GNU utilities. Reserve at least 3 GiB on /data plus upload storage and 3 GiB for Docker.

If setup finds several server addresses, choose the one your colleagues use. Press Enter for the first free TCP port or type an available port number. Share the printed http:// address with the other computers. Use the exact numeric address, including the port. Use a stable private server IP.

By default only the server and computers on its directly connected private subnet can use Platewise. If colleagues are on another internal subnet, include both approved networks at installation. For example, `sudo ./install.sh --address 10.20.1.5 --clients 10.20.1.0/24,10.20.2.0/24 --port 9123`. Substitute your actual private addresses. Allow the chosen TCP port through the company firewall only from approved client networks. Individual IPs also work. Chrome desktop notifications may be unavailable over HTTP. Check watchlist matches inside the application.

## Manage

Run commands from /data/Platewise-Server. Use `sudo ./check.sh` for prerequisites, `sudo ./status.sh` to show the address, and `sudo ./uninstall.sh` to remove the application. Docker restarts the service after a reboot. For a separate /data disk, ensure it mounts before Docker starts.

The server saves uploads, jobs, watchlists and training records under /data/platewise/state. Docker images and engine files use Docker's own storage. Back up the state directory before upgrades. Uninstall retains it and the engine. Reinstalling reuses this state. Data from a different workstation or managed installation is not imported automatically.
