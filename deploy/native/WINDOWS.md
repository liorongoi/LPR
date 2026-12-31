# Platewise 2.3.2 | Windows workstation and shared server

Use the same offline Windows x64 EXE for both modes. Setup runs under your
Windows account without administrator rights, Docker or an internet connection.
Use Windows 10/11 x64 or a compatible Windows Server with Desktop Experience.
Server Core is unsuitable for this interactive installer. The target GPUs are
NVIDIA RTX A4000 and RTX A6000. A working NVIDIA driver compatible with CUDA
12.6 must already be installed. Allow 5 GiB free on your profile drive plus
job storage. The package includes Python, models, ONNX Runtime GPU, CUDA
libraries and cuDNN. The EXE is unsigned. Follow company approval rules.

## 1. Prepare

For a GPU Edition upgrade, finish jobs and download your personal .pwkey
from Jobs → Job recovery. Each user should keep their own file private.
Close Platewise with Ctrl+C. Back up %LOCALAPPDATA%\PlatewiseGPU while
stopped. Use the original Windows account. Setup preserves the data folder.
Earlier single-user editions have separate data and are not imported.

Copy these two matching files to a local folder on the target computer.

- Platewise-RTX-v2.3.2-x64.exe
- Platewise-RTX-v2.3.2-x64.exe.sha256

Open PowerShell in that folder. Run the following commands and stop on any
error. Compare the printed digest with your trusted release record.

    $exe = 'Platewise-RTX-v2.3.2-x64.exe'
    $expected = ((Get-Content "$exe.sha256" -Raw) -split '\s+')[0]
    $actual = (Get-FileHash $exe -Algorithm SHA256).Hash
    if ($actual -ne $expected) { throw 'Checksum mismatch. Stop installation.' }
    Write-Host "Verified $actual"
    nvidia-smi

## 2. Run setup

Double-click the EXE as your usual Windows user. Allow time for extraction.
Setup detects available NVIDIA devices, assigned IPv4 addresses and free
TCP ports. Review the settings before clicking **Approve and install**.

| Setting | How to choose |
| --- | --- |
| Access | **This PC only** is the default. It uses 127.0.0.1. For remote browsers choose **Share on the network** with the server address that colleagues can reach. |
| Allowed clients | Disabled for local use. Sharing proposes the selected interface's subnet, including addresses beginning with 13. Accept it only if the entire subnet is trusted. You can enter individual IPv4 addresses or CIDR networks separated by commas. |
| NVIDIA GPU | Select a detected device. On a system with one GPU, leave it selected. |
| TCP port | Pick one of up to five available ports or type a free port from 1024 to 65535. Setup prefers the previous port when available. |
| Browser address | Check the displayed URL. Changing the server IP refreshes the proposed client network and ports. Review those fields again. |

Choose Cancel to stop before activation. Setup verifies the files, libraries,
storage, port, GPU models and sample detection. Check
%LOCALAPPDATA%\PlatewiseGPU\setup-check.log if verification fails.

## 3. Open Platewise

Launch **Platewise GPU** from the desktop. Leave the console open.
For shared use send colleagues the exact printed http://IP:PORT address.
Clients need only Chrome. The server needs a stable address and an existing
firewall rule allowing that port from the intended networks. Setup makes no
firewall changes. Check the address and allowed subnet if a client cannot
connect. Use the network mode only on an isolated trusted LAN. Traffic,
including cookies and recovery files, travels over unencrypted HTTP.

Every Chrome profile has its own jobs. Profiles do not verify identity.
Watchlists and training are shared across the installation. Save recovery
files privately. Anyone with a copy can access and delete that workspace's
jobs. If you change addresses, ports, profiles or clear cookies, use
Jobs → Job recovery → Choose recovery file on the same installation.

This is an interactive application. The hosting Windows user must stay
signed in. Reopen the desktop shortcut after sign-out or reboot. No Windows
service is installed. For unattended hosting, arrange a separate deployment.

## 4. Verify before production

Check a known photo and video, confirm GPU activity with nvidia-smi, and
verify that a second Chrome profile cannot see the first profile's jobs.
For shared mode, repeat from an authorized workstation. Confirm that a
computer outside the allowed subnet cannot access the jobs.

## 5. Change settings or remove

After jobs finish, press Ctrl+C in the console. Run the same EXE again
to change access, GPU or port. Explicitly reselect network sharing if
needed. Use Windows Installed Apps to remove Platewise GPU Edition.
The program lives in %LOCALAPPDATA%\Programs\PlatewiseGPU. The separate
data folder %LOCALAPPDATA%\PlatewiseGPU is retained. Back it up while stopped.
