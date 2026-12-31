# Platewise Server 2.2.9 | Offline installation from /data

Install once on the Linux server. Other computers use Chrome. No application
password, certificate or internet connection is required. Linux may prompt
for your sudo password. Use only on a trusted, isolated network because HTTP
traffic, including cookies and recovery files, is unencrypted.

Run the commands in Bash on the server, one block at a time. Stop on any
error. The example IP addresses and port below must match your network.

## 1. Transfer the two files

Copy both files to /data without renaming them. Use a trusted directory
where only authorized administrators can change the installation files.

```bash
cd /data
ls -lh Platewise-Server-2.2.9-Complete.zip Platewise-Server-2.2.9-Complete.zip.sha256
```

If you have already installed 2.2.9, the only changes in this kit are the
installation message and documentation. No reinstall is needed.

## 2. Check the host

```bash
sudo -v
cat /etc/os-release
uname -m
df -h /data /var/lib
free -h
nproc
command -v unzip tar sha256sum gzip ip
ip -br -4 address
```

- Require Linux x86_64, Bash, sudo, iproute2 and standard GNU tools.
  Obtain missing tools from the company offline package repository.
- /data must be writable, allow execution and be mounted before Docker starts.
  Allow space for the ZIP, TAR and extracted files (about 1.3 GiB total),
  plus at least 3 GiB free after extraction and space for uploads and jobs.
  Reserve another 3 GiB for Docker on its storage volume.
- For planning, start with 8 CPU cores, 16 GB RAM and 100 GB available
  storage for video workloads. These are estimates. No GPU is required.
- Use running Linux Docker or the included engine. The bundled engine needs
  systemd, iptables and cgroups. Do not overwrite an existing Docker setup.

## 3. Verify the ZIP before extraction

```bash
cd /data
sha256sum -c Platewise-Server-2.2.9-Complete.zip.sha256
```

Expect `Platewise-Server-2.2.9-Complete.zip: OK`. If verification fails,
stop and transfer the matching pair again. To display the digest manually
and test the archive, run

```bash
sha256sum Platewise-Server-2.2.9-Complete.zip
unzip -t Platewise-Server-2.2.9-Complete.zip
```

To read these instructions before extracting, use

```bash
unzip -p Platewise-Server-2.2.9-Complete.zip START-HERE.md
```

## 4. Extract the ZIP

Use an empty destination for the extracted files. If a previous extraction
exists, move those installer files aside first. Leave /data/platewise/state
in place. Never mix old and new installer scripts.

```bash
cd /data
sudo unzip Platewise-Server-2.2.9-Complete.zip
ls -lh Platewise-Server-2.2.9-x64.tar Server-HTTP-2.2.9.md START-HERE.md
```

## 5. Extract the installer

```bash
cd /data
sudo tar -xf Platewise-Server-2.2.9-x64.tar
cd /data/Platewise-Server-2.2.9
ls -lah
sudo chmod +x ./*.sh
cat VERSION
```

## 6. Run the prerequisites check

```bash
sudo ./check.sh
```

Continue only after seeing `Prerequisites and package checks passed.`
The check also verifies the internal package files. Resolve any reported
missing dependencies, storage issues or Docker service errors first.

### Upgrading an existing server only

Skip this section for a new installation. Record the old address and port,
finish all jobs, save reports and stop new uploads. For 2.2.7, old shared
jobs have no owner and will stay on disk outside personal job lists.
Read Server-HTTP-2.2.9.md before proceeding.

Stop the old HTTP container, back up the entire state including hidden
files and check the backup. Ensure enough free space first.

```bash
sudo env PATH="/opt/platewise-engine:$PATH" docker stop -t 60 platewise-http
backup="/data/platewise-state-$(date +%Y%m%d-%H%M%S).tar"
sudo sh -c 'umask 077 && tar -C /data/platewise -cf "$1" state' sh "$backup"
sudo tar -tf "$backup" > /dev/null
```

Keep a protected copy on separate backup storage. Run only the uninstall
command for your old version. For 2.2.8 use

```bash
sudo /data/Platewise-Server-2.2.8/uninstall.sh
```

For 2.2.7 use

```bash
sudo /data/Platewise-Server/uninstall.sh
```

Reuse the previous server IP, port and Chrome profile for 2.2.8 jobs.

## 7. Install using ONE of the following options

```bash
cd /data/Platewise-Server-2.2.9
```

**A. Existing Docker is running**

```bash
sudo ./install.sh
```

**B. The check says "Bundled Docker Engine required"**

```bash
sudo ./install.sh --with-engine
```

**C. Clients on more than one subnet**

Use this instead of A or B if colleagues connect from additional networks.
Replace the server IP, authorized client networks and port before running.
Add --with-engine if the prerequisites check requested it. This command
sets the address and port directly, so skip to step 10.

```bash
sudo ./install.sh --address 10.20.30.40 --clients 10.20.30.0/24,10.20.40.0/24 --port 9123
```

## 8. Choose the server IP

When several addresses appear, enter the list number for the private IP
that colleagues can reach. A single address is selected automatically.
Check the printed allowed network. By default only the server and its
directly connected private subnet have access.

## 9. Choose a free TCP port

Press Enter for the first available port, or enter a free port from 1024
through 65535, for example 9123. Wait for the installer to print the Chrome
address. Record the actual address and port.

## 10. Verify the service

```bash
sudo /data/Platewise-Server-2.2.9/status.sh
```

Look for `running healthy`, the Chrome URL and allowed clients. If the
status is starting, wait briefly and check again. If curl is available,
substitute the actual address and port below and check for HTTP 200.

```bash
curl --noproxy '*' -i http://10.20.30.40:9123/health
```

## 11. Open Chrome on another computer

Enter the full numeric URL printed by status.sh, including http:// and the
port, for example http://10.20.30.40:9123. Use a separate Chrome profile
for each person. Each profile starts with its own jobs. Anyone allowed on
the network can edit shared watchlists and training examples.

## 12. If remote access fails

Compare the client's IP with the allowed networks in step 10. Check routing
and the company firewall. If your server uses firewalld, inspect it first.

```bash
sudo firewall-cmd --state
sudo firewall-cmd --get-active-zones
```

Only if authorized, replace public, the subnet and port with the actual
active zone, approved client subnet and selected port. Apply the rule now
and save it for reboot. Repeat only for other approved subnets.

```bash
rule='rule family="ipv4" source address="10.20.30.0/24" port port="9123" protocol="tcp" accept'
sudo firewall-cmd --zone=public --add-rich-rule="$rule"
sudo firewall-cmd --permanent --zone=public --add-rich-rule="$rule"
```

Do not expose the service to the internet.

## 13. Save a personal recovery file

Each user should select Jobs → Job recovery → Download recovery file.
Store the .pwkey privately. Anyone with it can access and delete jobs.
After clearing cookies or changing computers, open the same server and
select Jobs → Job recovery → Choose recovery file. This restores access
to existing jobs. Deleted data requires a server backup.

## Administration

Run individual commands as needed. Use Ctrl+C to leave live logs.

```bash
sudo /data/Platewise-Server-2.2.9/status.sh
sudo env PATH="/opt/platewise-engine:$PATH" docker logs --tail 100 platewise-http
sudo env PATH="/opt/platewise-engine:$PATH" docker logs -f platewise-http
```

Choose only the desired action after active jobs finish.

```bash
# Restart
sudo env PATH="/opt/platewise-engine:$PATH" docker restart platewise-http
# Stop
sudo env PATH="/opt/platewise-engine:$PATH" docker stop -t 60 platewise-http
# Start
sudo env PATH="/opt/platewise-engine:$PATH" docker start platewise-http
```

To uninstall the application, run the following only when removing it.
Docker and /data/platewise/state remain. Keep that directory backed up,
including .jobs/profile.key. See Server-HTTP-2.2.9.md for administrator
recovery when a user loses both the cookie and the recovery file.

```bash
sudo /data/Platewise-Server-2.2.9/uninstall.sh
```
