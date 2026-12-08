# Dispatch room updates

The dispatch desk and mobile web client use one private room feed per workspace. Start with `python -m server`. The health check and WebSocket upgrade share port 8080. The service terminates TLS on the loopback interface using its offline fixture certificate. Local clients trust tls/ca.pem. SERVICE_DB selects the SQLite store.

Connect to wss://127.0.0.1:8080/rooms using the dispatch.v1 subprotocol, a registered browser Origin and the session cookie. The registered desktop and mobile origins are https://desk.example.test and https://mobile.example.test. Both clients use the same published subscription contract. Local session fixtures are demo-north-owner and demo-south-owner.

Send a text frame `{"type":"subscribe","room":"shift","after":0}` to receive the current workspace's updates in sequence order. Reconnect with the last observed sequence to resume. Subscribers may ask again on the same connection. A zero-length list means the subscriber is caught up.

The version, checksum and bundled license for the pure Python websockets distribution are recorded in vendor.

North has enabled the desktop and mobile clients. South has enabled only the desktop client. A connection must satisfy both the deployment-wide origin registry and the signed-in workspace rollout.

Workspace state, including existing installations, must be stored with access limited to the service account.
