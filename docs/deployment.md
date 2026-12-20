# AAU deployment

The meeting runs as a Python service using the repository root as its working directory and `python -m server.http_server 8080` as its entry point. The HTTPS front end forwards HTTP and WebSocket upgrades at the site root to the same process. Preserve the existing institutional configuration. The browser uses the page host and port. Deploy only the live meeting service. The study server belongs on loopback.

Verify HTTPS and a WebSocket list-rooms request, then join three clients in a temporary room. Confirm each new client sees zero, one and two existing peers respectively. Check media separately with headphones.
