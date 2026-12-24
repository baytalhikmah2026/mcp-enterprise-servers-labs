# syntax=docker/dockerfile:1
# Our own image again, but this time the program works inside Gramine.
FROM larkspur:0.7.0 AS ours

FROM gramineproject/gramine:1.9-noble@sha256:bdf2d0ef9bd09fa10684e14fbe822236df35708d58a852209c5f235842ecb6d7
COPY --from=ours /python /python
COPY --from=ours /app /app
WORKDIR /app
COPY sealed-desk.manifest.template ./
# Fills in the fingerprint of every file on the list. The finished manifest is what the whole room is judged by.
RUN gramine-manifest sealed-desk.manifest.template sealed-desk.manifest
USER 1000:1000
ENTRYPOINT ["gramine-direct", "sealed-desk"]
