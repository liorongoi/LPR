# Platewise 2.2.9 for Chrome on a private network

Install once on a Linux x86-64 server. Other computers only need Chrome. This profile uses plain HTTP with no passwords, certificates or Active Directory. Each Chrome profile has a separate job list. Everyone shares the watchlist and training examples. Any allowed client can change these shared resources. Traffic is unencrypted. Use an isolated trusted LAN only. Never expose this service to the internet, a forwarding proxy or a public network.

## How to keep your jobs

Use a separate Chrome profile for each person. Open **Jobs → Job recovery → Download recovery file** once and keep the .pwkey file in private storage outside the browser. It grants access to all current and future jobs in that workspace, including deletion. Anyone with a copy can reuse it. It contains no images or job backups.

After clearing cookies or moving computers, open the same server. Choose **Jobs → Job recovery → Choose recovery file** and select your .pwkey file. The browser remembers that workspace for one year, renewed when you open Platewise. Restoring switches all tabs in this Chrome profile to that workspace. Save your existing recovery file before switching. The workspaces stay separate. Your old computer still has access until you clear its Platewise cookies. Watchlists and training remain shared.

Plain HTTP does not protect cookies or uploaded recovery files against interception. Only use this on a trusted isolated network. Back up all of /data/platewise/state, including the hidden .jobs/profile.key. A recovery file cannot restore deleted jobs or replace a lost server backup.

## If the file and cookie are both lost

Use another browser that still has access to download the file. Otherwise contact the server administrator. Only after independently verifying ownership, the administrator can identify a known private job under /data/platewise/state/.jobs and run the following from /data/Platewise-Server-2.2.9, substituting the job's 32-character folder name.

    sudo ./recover.sh JOB_ID

The script creates a root-only file under /data. Transfer it privately to the verified owner and remove the temporary copy. The file opens the entire workspace. A job ID alone is not proof of ownership. The command requires a running server. Unowned jobs from 2.2.7 cannot be assigned this way.

## Upgrading from 2.2.8

Finish active work, back up /data/platewise/state and run `sudo /data/Platewise-Server-2.2.8/uninstall.sh`. Follow the installation steps below. Use the previous server IP, port and Chrome profile. The new version recognizes the old browser cookie. Download your recovery file as soon as you see your jobs.

## Upgrading from 2.2.7

Finish active jobs and save reports from the old server before upgrading. Back up /data/platewise/state. Run the old /data/Platewise-Server/uninstall.sh with sudo, then follow the installation steps below. Existing shared jobs have no owner. They stay on disk and do not appear in anyone’s personal list. The team watchlist and training examples carry over. Never run the old shared version against private job data.

## Install

Copy Platewise-Server-2.2.9-x64.tar to a trusted, executable /data folder. Compare its SHA-256 with the release record before installation. Use an empty extraction directory. On the server run

```bash
cd /data
sudo tar -xf Platewise-Server-2.2.9-x64.tar
cd Platewise-Server-2.2.9
sudo ./install.sh
```

Setup checks the package and prerequisites. If it reports that Docker is missing, use `sudo ./install.sh --with-engine` to install the included Docker service. This requires systemd, iptables and cgroups. If Docker is already installed it must be running. The host also needs Bash, iproute2, tar, gzip and standard GNU utilities. Reserve at least 3 GiB on /data plus upload storage and 3 GiB for Docker.

If setup finds several server addresses, choose the one your colleagues use. Press Enter for the first free TCP port or type an available port number. Share the printed http:// address with the other computers. Use the exact numeric address, including the port. Use a stable private server IP.

By default only the server and computers on its directly connected private subnet can use Platewise. If colleagues are on another internal subnet, include both approved networks at installation. For example, `sudo ./install.sh --address 10.20.1.5 --clients 10.20.1.0/24,10.20.2.0/24 --port 9123`. Substitute your actual private addresses. Allow the chosen TCP port through the company firewall only from approved client networks. Individual IPs also work. Chrome desktop notifications may be unavailable over HTTP. Check watchlist matches inside the application.

## Manage

Run commands from /data/Platewise-Server-2.2.9. Use `sudo ./check.sh` for prerequisites, `sudo ./status.sh` to show the address, and `sudo ./uninstall.sh` to remove the application. Docker restarts the service after a reboot. For a separate /data disk, ensure it mounts before Docker starts.

The server saves uploads, jobs, watchlists and training records under /data/platewise/state. Docker images and engine files use Docker's own storage. Back up the state directory before upgrades. Uninstall retains it and the engine. Reinstalling reuses this state. Data from a different workstation or managed installation is not imported automatically.
