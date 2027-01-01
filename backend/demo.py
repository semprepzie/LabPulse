"""Offline demo. Faculty HTTP stays on loopback, Windows devices use TLS."""

import asyncio
import ipaddress
import socket
from datetime import UTC, datetime, timedelta
from pathlib import Path

import uvicorn
from cryptography import x509
from cryptography.hazmat.primitives import hashes, serialization
from cryptography.hazmat.primitives.asymmetric import ec


def certificate(home: Path, ips):
    key_path = home / "demo.key"
    cert_path = home / "demo.crt"
    now = datetime.now(UTC)
    if cert_path.exists() and key_path.exists():
        cert = x509.load_pem_x509_certificate(cert_path.read_bytes())
        names = cert.extensions.get_extension_for_class(
            x509.SubjectAlternativeName
        ).value
        if (
            set(ips) == set(names.get_values_for_type(x509.IPAddress))
            and now + timedelta(days=1) < cert.not_valid_after_utc
        ):
            return cert_path, key_path
    key = ec.generate_private_key(ec.SECP256R1())
    name = x509.Name(
        [x509.NameAttribute(x509.NameOID.COMMON_NAME, "LabPulse classroom")]
    )
    cert = (
        x509.CertificateBuilder()
        .subject_name(name)
        .issuer_name(name)
        .public_key(key.public_key())
        .serial_number(x509.random_serial_number())
        .not_valid_before(now - timedelta(minutes=5))
        .not_valid_after(now + timedelta(days=365))
        .add_extension(
            x509.SubjectAlternativeName([x509.IPAddress(ip) for ip in ips]),
            critical=False,
        )
        .add_extension(x509.BasicConstraints(ca=False, path_length=None), critical=True)
        .sign(key, hashes.SHA256())
    )
    key_path.touch(mode=0o600, exist_ok=True)
    key_path.write_bytes(
        key.private_bytes(
            serialization.Encoding.PEM,
            serialization.PrivateFormat.PKCS8,
            serialization.NoEncryption(),
        )
    )
    cert_path.write_bytes(cert.public_bytes(serialization.Encoding.PEM))
    return cert_path, key_path


async def serve(port: int):
    from .main import app, home

    try:
        addresses = socket.gethostbyname_ex(socket.gethostname())[2]
    except OSError:
        addresses = []
    ips = sorted(
        {
            ip
            for address in ["127.0.0.1", *addresses]
            if (ip := ipaddress.IPv4Address(address)).is_private
            and not ip.is_link_local
        },
        reverse=True,
    )
    cert, key = certificate(home, ips)
    app.state.lan_profiles = [
        {"server": f"https://{ip}:{port + 1}", "certificate": cert.read_text()}
        for ip in ips
    ]

    async def devices(scope, receive, send):
        path = scope.get("path")
        if scope["type"] == "websocket" and path != "/device-live":
            await send({"type": "websocket.close", "code": 1008})
            return
        if scope["type"] == "http" and (
            scope["method"] != "POST"
            or path
            not in {
                "/api/register",
                "/api/heartbeat",
                "/api/result",
                "/api/student",
                "/api/lab-run",
            }
        ):
            await send({"type": "http.response.start", "status": 404, "headers": []})
            await send({"type": "http.response.body", "body": b""})
            return
        await app(scope, receive, send)

    # One event loop keeps notifications and session state shared between listeners.
    dashboard = uvicorn.Server(
        uvicorn.Config(app, host="127.0.0.1", port=port, access_log=False)
    )
    student = uvicorn.Server(
        uvicorn.Config(
            devices,
            host="0.0.0.0",
            port=port + 1,
            ssl_keyfile=str(key),
            ssl_certfile=str(cert),
            access_log=False,
            proxy_headers=False,
            lifespan="off",
        )
    )
    tasks = [asyncio.create_task(server.serve()) for server in (dashboard, student)]
    try:
        await asyncio.wait(tasks, return_when=asyncio.FIRST_COMPLETED)
    finally:
        dashboard.should_exit = student.should_exit = True
        await asyncio.gather(*tasks)
