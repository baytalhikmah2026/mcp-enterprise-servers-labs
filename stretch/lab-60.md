# Lab 60: solutions

## Transfer task: the town library

`examples/library.yaml`:

```yaml
apiVersion: apps/v1
kind: Deployment
metadata:
  name: opening-hours
spec:
  selector:
    matchLabels: {app: opening-hours}
  template:
    metadata:
      labels: {app: opening-hours}
      annotations: {prometheus.io/scrape: "true", prometheus.io/port: "9101"}
    spec:
      securityContext:
        runAsNonRoot: true
        runAsUser: 65532
        seccompProfile: {type: RuntimeDefault}
      containers:
        - name: server
          image: opening-hours # the digest comes later, from the pipeline
          ports:
            - {name: http, containerPort: 8101}
          readinessProbe:
            tcpSocket: {port: http}
            periodSeconds: 5
          resources:
            requests: {cpu: 20m, memory: 64Mi}
            limits: {memory: 128Mi}
          securityContext:
            allowPrivilegeEscalation: false
            readOnlyRootFilesystem: true
            capabilities: {drop: [ALL]}
---
apiVersion: v1
kind: Service
metadata:
  name: opening-hours
spec:
  selector: {app: opening-hours}
  ports:
    - {name: http, port: 8101}
---
# The number: questions per second. Every answer here is one short line, so the number of calls IS the work.
apiVersion: keda.sh/v1alpha1
kind: ScaledObject
metadata:
  name: opening-hours
spec:
  scaleTargetRef: {name: opening-hours}
  minReplicaCount: 1
  maxReplicaCount: 3
  triggers:
    - type: prometheus
      metadata:
        serverAddress: http://prometheus-server.monitoring
        query: sum(rate(library_questions_total{app="opening-hours"}[1m]))
        threshold: "20"
        ignoreNullValues: "false"
```

```bash
kubectl create namespace library
kubectl -n library apply --dry-run=server -f examples/library.yaml
kubectl delete namespace library
```

The alarm, in one sentence: "For five minutes, nobody has got an answer, although the library is open."

```yaml
- alert: NobodyGetsAnAnswer
  expr: sum(rate(library_questions_total{app="opening-hours"}[5m])) == 0 and on() (hour() >= 9 < 18)
  for: 5m
```

Did you choose another number? Good, if you can say why. "Bytes per second" isn't wrong here, but every answer has the same length, so
it tells you nothing more than counting questions does. In our data room, it was the other way round.

## Stretch: the house is full

In `infra/prometheus/alerts.yaml`:

```yaml
      - alert: HouseIsFull
        expr: count by (color) (up{app="dataroom", color=~"blue|green"} == 1) >= 4
        for: 10m
        annotations:
          summary: "{{ $labels.color }} has had four copies for ten minutes, and can't grow any more"
          action: "Is it real work or an agent in a loop? If it's real: raise maxReplicaCount, if the node has room."
```

And its story in `infra/prometheus/alerts_test.yaml`:

```yaml
  - name: four copies, for a quarter of an hour
    interval: 15s
    input_series:
      - {series: 'up{app="dataroom", color="green", pod="a"}', values: "1x80"}
      - {series: 'up{app="dataroom", color="green", pod="b"}', values: "1x80"}
      - {series: 'up{app="dataroom", color="green", pod="c"}', values: "1x80"}
      - {series: 'up{app="dataroom", color="green", pod="d"}', values: "1x80"}
    alert_rule_test:
      - {eval_time: 5m, alertname: HouseIsFull}
      - eval_time: 15m
        alertname: HouseIsFull
        exp_alerts:
          - exp_labels: {color: green}
            exp_annotations:
              summary: green has had four copies for ten minutes, and can't grow any more
              action: "Is it real work or an agent in a loop? If it's real: raise maxReplicaCount, if the node has room."
```

The first line checks that it stays quiet after five minutes. A short rush is no reason to wake anybody.
