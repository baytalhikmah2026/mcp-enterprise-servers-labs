# Lab 56 stretch: ready before the crowd

KEDA can listen to several triggers, and always takes the one that wants the most copies. In `infra/k8s/base/scaling.yaml`, below the
first trigger:

```yaml
    - type: cron
      metadata:
        timezone: Europe/Berlin
        start: 45 7 * * 1 # Monday, 7:45
        end: 0 10 * * 1 # Monday, 10:00
        desiredReplicas: "2"
```

```bash
scripts/deploy.sh
```

To see it work without waiting for Monday, set `start` to two minutes from now and `end` to ten minutes from now (the five fields are
minute, hour, day, month, weekday), and watch `kubectl -n larkspur get pods -l color=blue -w`. The second copy arrives within half a
minute after the start.

Why is this useful, when we already scale by load? Because a new copy needs some seconds until it's ready, and the meter needs a
minute to notice. The clock knows about Monday morning before anybody has clicked.
