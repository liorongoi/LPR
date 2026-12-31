from pathlib import Path
import json,tarfile,hashlib
root=Path('.bench/oc232/oc')
src=Path('deploy/openshift/chart')
chart=root/'chart'
(chart/'templates').mkdir(parents=True,exist_ok=True)
with tarfile.open(root/'app.oci.tar') as t:
    d=json.load(t.extractfile('index.json'))['manifests'][0]
    def read(d):
        b=t.extractfile('blobs/'+d['digest'].replace(':','/')).read()
        assert 'sha256:'+hashlib.sha256(b).hexdigest()==d['digest']
        return b
    m=json.loads(read(d))
    for layer in [m['config']]+m['layers']:read(layer)
def transform(name,fn):
    (chart/name).write_text(fn((src/name).read_text()))
def cut(t,a,b,r=''):
    i=t.index(a)
    return t[:i]+r+t[t.index(b,i):]
transform('Chart.yaml',lambda t:t.replace('2.2.7','2.3.2').replace('AD-backed OIDC','private browser workspaces'))
def values(t):
    t=cut(t,'  app:','registry:',"  app: "+d['digest']+"\npodPort: 8765\nservicePort: 8080\n")
    return cut(cut(t,'identity:','storage:'),'  gateway:','  worker:')
transform('values.yaml',values)
def deployment(t):
    t=cut(t,'{{- $id','{{- $root')
    t=cut(t,'            - {name: PLATEWISE_ORIGIN','            {{- end }}','''            - {name: PW_ROUTE, value: {{ .Values.host | quote }}}
            - {name: PLATEWISE_LOCAL_PORT, value: {{ .Values.podPort | quote }}}
''')
    t=cut(t,'        - name: identity','          {{- else }}','''          ports:
            - {name: http, containerPort: {{ .Values.podPort }}}
''')
    t=t[:t.index('        - name: gateway-tmp')]+'          {{- end }}\n{{- end }}\n{{- end }}\n'
    return t.replace(",'4180/ping'",",").replace('8765','{{ .Values.podPort }}')
def access(t):
    t=cut(t,'  annotations:', 'spec:')
    t=t.split('  egress:')[0]+'  egress: []\n'
    return t.replace('name: https, port: 443, targetPort: https','name: http, port: {{ .Values.servicePort }}, targetPort: http').replace('targetPort: https','targetPort: http').replace('reencrypt','edge').replace('port: 8443','port: {{ .Values.podPort }}')
for name,fn in {'deployment.yaml':deployment,'access.yaml':access,'scaling.yaml':str,'storage.yaml':str,'config.yaml':lambda t:cut(t,'  Caddyfile:', '  check.py:'),'_helpers.tpl':lambda t:t.split('{{- define "pw.gateway"')[0]}.items():
    transform('templates/'+name,fn)
(chart/'values.schema.json').write_text(json.dumps({'type':'object','properties':{**{k:{'type':'integer','minimum':1024,'maximum':65535} for k in ['podPort','servicePort']},'host':{'type':'string','pattern':'^[a-z0-9][a-z0-9.-]+$'},'imageDigests':{'type':'object','properties':{'app':{'type':'string','pattern':'^sha256:[a-f0-9]{64}$'}}}}}))
