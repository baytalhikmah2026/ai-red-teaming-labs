# Lab 89: the egress inspector: mitmproxy 12.3.1 with Halcyon's addon and the gateway's text normaliser.
FROM mitmproxy/mitmproxy:12.3.1
COPY apps/inspector/inspect_addon.py /addons/inspect_addon.py
COPY apps/gateway/guards/normalise.py /addons/normalise.py
USER 10001
