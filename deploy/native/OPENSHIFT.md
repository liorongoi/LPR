# Platewise 2.3.2 | OpenShift CPU only

Use an internal Route with the router's default TLS certificate. Browser users
need no Platewise password. A separate Chrome profile per user is essential.
The recovery file grants full access to that workspace. Anyone reaching the
Route can use the app and edit shared watchlists and training. Restrict the
Route to your trusted network before deployment.

## Verify the offline delivery

Keep the ZIP and its external checksum in the same directory. On Linux run

    sha256sum -c Platewise-OpenShift-CPU-2.3.2.zip.sha256
    unzip -t Platewise-OpenShift-CPU-2.3.2.zip
    unzip Platewise-OpenShift-CPU-2.3.2.zip -d platewise-ocp-2.3.2
    cd platewise-ocp-2.3.2

Stop on any verification error. The ZIP contains one Linux amd64 image for
both roles, chart sources, the packaged chart, example settings and rendered
YAML. Web and worker deployments use the same immutable image digest.

## Upgrading an existing deployment

Finish active jobs. Back up the entire RWX volume, including the hidden
.jobs/profile.key. Keep the existing namespace, release name, PVC, storage
settings and Route host. Keep your site-specific overrides. Remove any old
imageDigests.app override so that the new chart supplies the release digest.
Do not deploy a second release against the same live data. Check the Argo CD
diff before sync and stop if it would replace the data volume. Keep the prior
chart and registry image available for rollback.

## 1. Platform prerequisites

Use an existing namespace and scoped deployment rights. The chart creates
only namespace resources. No privileged SCC, cluster role or host ports.
Requires the OpenShift router, HPA CPU metrics, NetworkPolicy enforcement
and a writable RWX storage class supporting coherent cross-node flock and
atomic rename. Use one namespace UID across web and worker pods. Mount a
fresh volume. Keep the same PVC on upgrades and back up all of /data.

Use at least two schedulable Linux amd64 nodes, preferably three for maintenance.
Default web scale 2–4 pods, each requests 500m CPU and 2 GiB, limits 2 CPU
and 6 GiB. Worker scale 2–8, each requests 2 CPU and 4 GiB, limits 4 CPU and
12 GiB. Baseline requests total 5 CPU and 12 GiB, maximum scale requests
18 CPU and 40 GiB. Allow headroom for rolling updates and node outages.
The default PVC requests 500 GiB. Measure throughput on your own workload before setting production limits.

## 2. Jenkins to JFrog

Transfer app.oci.tar to Jenkins. Use an agent with Skopeo and existing
registry credentials. Substitute your actual JFrog path without https.

    export REGISTRY=registry.example.invalid/security/platewise
    skopeo copy --preserve-digests oci-archive:app.oci.tar "docker://$REGISTRY/app:2.3.2"
    skopeo inspect --format '{{.Digest}}' "docker://$REGISTRY/app:2.3.2"

Expected OCI manifest digest for this build

    sha256:488387f77617ec72b3a073e5bdade65371333c795f842d85d637b43aa3ee6f80

Compare the JFrog result against imageDigests.app in chart/values.yaml.
Stop on mismatch. No digest edit is needed when they match.
Web and worker pods use the same CPU image with different commands.

## 3. GitLab and Argo CD

Commit the entire chart/ directory plus site.yaml to the private GitLab
project. Keep the image archive in the Jenkins workflow. For a new site,
copy the example file and edit it before committing.

    cp site.example.yaml site.yaml

Substitute
your internal settings. Use an existing namespace image pull secret if needed.
Set storage.existingClaim instead of className to reuse a provisioned claim.

    registry: registry.example.invalid/security/platewise
    host: platewise.apps.example.invalid
    pullSecret: jfrog-pull
    podPort: 8765
    servicePort: 8080
    storage:
      className: your-rwx-class
      size: 500Gi

    # Optional tuning
    maxUploadMiB: 512

Test locally before committing.

    helm lint chart -f site.yaml
    helm template platewise chart -f site.yaml > site-rendered.yaml

Review the rendered output. Use only the chart and your site.yaml for Argo CD.
In your GitLab working copy run

    git add chart site.yaml
    git diff --cached --stat
    git commit -m "Deploy Platewise OpenShift CPU 2.3.2"
    git push -u origin HEAD

Ask the platform team to register the repo and Argo CD application. Set
path chart, Helm release platewise, valueFiles [../site.yaml], and your
existing namespace. Sync that application. The packaged .tgz is an alternative
to the chart source. rendered-example.yaml contains placeholders.

## 4. Direct Helm option only if Argo CD does not manage the release

    oc project YOUR_NAMESPACE
    helm upgrade --install platewise ./platewise-2.3.2.tgz -f site.yaml --wait --timeout 20m

## 5. Verify

    oc get pods -o wide
    oc get pvc,hpa,pdb,svc,route
    oc rollout status deployment/platewise-web
    oc rollout status deployment/platewise-worker
    oc logs deployment/platewise-worker -c worker

Confirm the running image digest on each pod against the JFrog value.

    oc get pods -l app.kubernetes.io/instance=platewise -o custom-columns='NAME:.metadata.name,NODE:.spec.nodeName,IMAGE:.status.containerStatuses[*].imageID'

Check replicas on separate nodes. Open https:// followed by the Route host.
Try two browser profiles and verify each sees only its own uploads. Save
each recovery file separately. Test replica restarts and storage failover
before production. The Route uses 443. The pod port is internal and can
be the same across replicas. Change podPort and servicePort in site.yaml
if needed. To remove a direct Helm release use helm uninstall platewise.
For Argo CD use the platform removal process. The PVC is marked for retention.
