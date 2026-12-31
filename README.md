# Platewise

Platewise processes still images and videos locally. It groups repeated vehicle sightings, shows the original and enhanced crops, and presents candidate readings and model scores for human review. Supported workflows include Latin, Arabic and Persian plates, watchlist review and Excel comparison.

## Start here

[Download Platewise 2.3.2 from GitHub Releases](https://github.com/liorongoi/LPR/releases/tag/v2.3.2).
Choose the package for your platform and the matching external
`.sha256` file. The [release checksums](deploy/native/SHA256SUMS) cover
the installers, their checksum files and the three installation guides.

| Platform | Installer | SHA-256 | Guide |
| --- | --- | --- | --- |
| Windows RTX | [Download](https://github.com/liorongoi/LPR/releases/download/v2.3.2/Platewise-RTX-v2.3.2-x64.exe) | [Checksum](https://github.com/liorongoi/LPR/releases/download/v2.3.2/Platewise-RTX-v2.3.2-x64.exe.sha256) | [Setup](deploy/native/WINDOWS.md) |
| Linux L40S | [Download](https://github.com/liorongoi/LPR/releases/download/v2.3.2/Platewise-Linux-L40S-2.3.2.tar.gz) | [Checksum](https://github.com/liorongoi/LPR/releases/download/v2.3.2/Platewise-Linux-L40S-2.3.2.tar.gz.sha256) | [Setup](deploy/native/LINUX.md) |
| OpenShift CPU | [Download](https://github.com/liorongoi/LPR/releases/download/v2.3.2/Platewise-OpenShift-CPU-2.3.2.zip) | [Checksum](https://github.com/liorongoi/LPR/releases/download/v2.3.2/Platewise-OpenShift-CPU-2.3.2.zip.sha256) | [Setup](deploy/native/OPENSHIFT.md) |

### Native Linux server 2.3.2 for NVIDIA L40S

Use the [Linux 2.3.2 installation and upgrade guide](deploy/native/LINUX.md).
Copy the matching archive and external checksum to a private, writable,
executable directory on the server. The example uses /data. Run each command
as a normal user and stop if any check fails. The NVIDIA driver must already
work. Setup requires neither sudo nor Docker.

```bash
cd /data
sha256sum -c Platewise-Linux-L40S-2.3.2.tar.gz.sha256
nvidia-smi
umask 077
tar -xzf Platewise-Linux-L40S-2.3.2.tar.gz
cd Platewise-Linux-L40S-2.3.2
./install.sh
```

Review the detected server IP, client subnet, free ports, Chrome address
and storage path. Type **A** and press Enter to start. Use **I** to change
the IP, **C** for clients, **P** for the port or **Q** to quit. Switching
interfaces recalculates the subnet and port. Addresses starting with 13
are supported. Confirm the proposed subnet matches your trusted network.

Use the printed HTTP address in Chrome only on an isolated network.
Each Chrome profile has its own jobs. Download a personal recovery file
from Job recovery and keep it private. Watchlists and training are shared.

### Windows 2.3.2 for RTX A4000 or A6000

Follow the [Windows installation and upgrade guide](deploy/native/WINDOWS.md).
Verify the external SHA-256 file and run Platewise-RTX-v2.3.2-x64.exe as
your normal user. Choose **This PC only** for local access or **Share on the
network** for a trusted subnet. Check the selected GPU, free port and URL
before approving. Network sharing requires an isolated LAN and an active
Windows session. Setup does not create a Windows service or firewall rule.

### OpenShift 2.3.2

- [OpenShift CPU deployment with Helm](deploy/native/OPENSHIFT.md)
- [Chart source](deploy/native/openshift/chart), [example settings](deploy/native/openshift/site.example.yaml) and [rendered manifests](deploy/native/openshift/rendered-example.yaml)

### Earlier releases

The [2.2.9 HTTP server](https://github.com/liorongoi/LPR/releases/tag/v2.2.9-http)
uses Docker. Its [legacy guide](deploy/linux-http/README.md) applies only to that package.

- [Linux and OpenShift 2.2.7](https://github.com/liorongoi/LPR/releases/tag/v2.2.7-linux-openshift) includes both Linux installers, the HA kit, Jenkins images and the matching GitLab project.
- [Windows and benchmarks](https://github.com/liorongoi/LPR/releases/tag/v2.2.7) includes the Windows installers and the benchmark collection.
- [Windows installation](Platewise-Release/01-Windows/WINDOWS-USER.md) and [batch review and deletion](Platewise-Release/04-Training/Batch-review.md)
- [Release index](Platewise-Release/START-HERE.md), [training](Platewise-Release/04-Training) and [reports](Platewise-Release/03-Reports)
- [Packaged OpenShift deployment instructions](Platewise-Release/08-OpenShift/README.md)

The older 2.2.7 kits and 2.2.6 Windows administrator installer have separate instructions. See [Linux setup and port selection](Platewise-Release/05-Reference/OFFLINE.md) for the sudo installation. Use the chart and image inventory from the same packaged kit. The development files under deploy can be ahead of a published kit.

## Run from source

Use a dedicated workstation with Python 3.12 and compatible dependencies. From the project root on macOS or Linux, run the following commands.

```sh
python3.12 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
mkdir -p .venv/plate-models
cp models/*.onnx models/*.yml .venv/plate-models/
.venv/bin/python server.py
```

Open http://127.0.0.1:8765 on the same workstation. The local service has no password. Keep it on loopback. For checks, run `.venv/bin/python -m unittest discover` and `node test_compare.cjs`.

## Distribution and data

Keep this repository and its release assets private. These are unsigned evaluation builds. Review model and dataset permissions before reuse or distribution. Scores are estimates. Verify suggestions against the original evidence. Personal footage, user jobs, watchlists, local training records, credentials and machine-specific environments are excluded.

Git contains the documentation and small release files. To reconstruct the offline tree, use the paths in [SHA256SUMS](Platewise-Release/SHA256SUMS) to place the large release assets under Platewise-Release. From that directory, run `shasum -a 256 -c SHA256SUMS`. The benchmark archive extracts separately at the repository root.
