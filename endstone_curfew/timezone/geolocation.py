"""IP geolocation, behind an abstraction.

The resolver needs one capability: "given an IP, what IANA timezone is it in?"
That capability is expressed as the :class:`GeoLocator` protocol so the rest of
the code depends on the abstraction, not on a concrete HTTP service (Dependency
Inversion). :class:`IpApiGeoLocator` is the default implementation; tests and
alternative providers can supply their own.
"""

from __future__ import annotations

import json
import urllib.request
from dataclasses import dataclass
from typing import Optional, Protocol, runtime_checkable

# Default geo-IP endpoint: free, no API key. Must contain ``{ip}``.
DEFAULT_GEO_ENDPOINT = "http://ip-api.com/json/{ip}?fields=status,timezone,countryCode"

# IP prefixes we never bother geolocating (loopback / private / link-local).
_NON_ROUTABLE_PREFIXES = ("127.", "10.", "192.168.", "172.", "::1", "fc", "fd")


@runtime_checkable
class GeoLocator(Protocol):
    """Resolves an IP address to an IANA timezone name."""

    def locate_timezone(self, ip: str) -> Optional[str]:
        """Return the IANA zone for ``ip``, or ``None`` if it can't be determined."""
        ...


@dataclass
class IpApiGeoLocator:
    """A :class:`GeoLocator` backed by an HTTP JSON endpoint (ip-api.com style).

    The endpoint is expected to return JSON containing a ``timezone`` field.
    Any failure (network down, private IP, malformed response) resolves to
    ``None`` rather than raising, so curfew-setting degrades gracefully.
    """

    endpoint: str = DEFAULT_GEO_ENDPOINT
    timeout_seconds: float = 4.0

    def locate_timezone(self, ip: str) -> Optional[str]:
        if not ip or ip.startswith(_NON_ROUTABLE_PREFIXES):
            return None
        try:
            with urllib.request.urlopen(self.endpoint.format(ip=ip), timeout=self.timeout_seconds) as resp:
                data = json.load(resp)
        except Exception:
            return None
        # ip-api uses status="success"; be lenient and accept any timezone field.
        if data.get("status") == "success" or data.get("timezone"):
            return data.get("timezone")
        return None


class NullGeoLocator:
    """A :class:`GeoLocator` that never resolves — forces fallback behaviour.

    Useful for servers with no outbound network, or for tests.
    """

    def locate_timezone(self, ip: str) -> Optional[str]:  # noqa: D102 - see protocol
        return None
