# Lab 77, Stretch Challenge: what if the warden falls over?

One possible `deal-log/one-warden.md`:

```markdown
# One warden, three copies

**What happens?** We stopped the balancer while `scripts/load.py` was working. Every caller got `502 Bad Gateway`
from the WAF until it was back. The three data rooms were fine all the time, and nobody could reach them.

**How do we notice?** The health check of `c5-haproxy` turns red, and Prometheus gets no numbers from port 8404.
We should be told about both, and not find out from a caller.

| Way | What it means | Price |
|---|---|---|
| A. Docker starts it again | `restart: unless-stopped`, already there. After a crash, it's back within seconds | nothing. Doesn't help if the whole computer is gone |
| B. Two wardens, one address | keepalived on two computers: if one goes silent, the other takes over its address (VRRP) | a second computer, one more program that somebody has to understand |

**Our choice:** A for Project Larkspur. It's one computer anyway, so a second warden on it would only look good.
B on the day when the data room moves to two computers. In a cloud, this part can be rented as a service.
```

Two things you may have noticed on the way:

- After `docker stop`, and after `docker kill`, Docker leaves the container alone: somebody has done it on purpose. The restart rule is for programs that end *by themselves*. That's what `docker exec c5-haproxy sh -c 'kill -TERM 1'` shows: the warden ends, and a few seconds later there's a new one. `docker ps` gives it away, because it says "Up 3 seconds".
- The WAF is alone, too. And so are Keycloak and the judge. Whoever looks for "the one thing that mustn't fall over" always finds a second one. That's why Module 10 thinks about whole sites, and not about single programs.
