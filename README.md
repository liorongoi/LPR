# Platewise

Platewise processes still images and videos locally. It groups repeated vehicle sightings, shows the original and enhanced crops, and presents candidate readings and model scores for human review. Supported workflows include Latin, Arabic and Persian plates, watchlist review and Excel comparison.

## Start here

For Chrome access from other computers on an isolated network, see the [private HTTP server guide](deploy/linux-http/README.md). Download [Platewise Server 2.2.9](https://github.com/liorongoi/LPR/releases/tag/v2.2.9-http). Jobs belong to individual Chrome profiles. Use Job recovery to save a private access file for other computers. Watchlists and training are shared. This HTTP profile runs without sign-in or encryption.

- [Linux and OpenShift 2.2.7](https://github.com/liorongoi/LPR/releases/tag/v2.2.7-linux-openshift) includes both Linux installers, the HA kit, Jenkins images and the matching GitLab project.
- [Windows and benchmarks](https://github.com/liorongoi/LPR/releases/tag/v2.2.7) includes the Windows installers and the benchmark collection.
- [Windows installation](Platewise-Release/01-Windows/WINDOWS-USER.md) and [batch review and deletion](Platewise-Release/04-Training/Batch-review.md)
- [Release index](Platewise-Release/START-HERE.md), [training](Platewise-Release/04-Training) and [reports](Platewise-Release/03-Reports)
- [Packaged OpenShift deployment instructions](Platewise-Release/08-OpenShift/README.md)

Both Linux editions, OpenShift and Windows User Edition are 2.2.7. The Windows administrator installer is 2.2.6. See [Linux setup and port selection](Platewise-Release/05-Reference/OFFLINE.md) for the sudo installation. Use the chart and image inventory from the same packaged kit. The development files under deploy can be ahead of a published kit.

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
