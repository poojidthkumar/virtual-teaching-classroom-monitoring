"""Official websites a teacher may use as lesson references.

Governments, universities and the makers of a technology. Sites where anybody
can publish (YouTube, blogs, Wikipedia) are not in the list.
The library of the project (Reading Room) is also allowed.
"""
from urllib.parse import urlsplit

from app.services.library import LIBRARY_HOST

ENDINGS = (".gov", ".gov.in", ".nic.in", ".ac.in", ".edu", ".edu.in", ".ac.uk", ".res.in")
SITES = (
    "swayam.gov.in", "nptel.ac.in", "ndl.gov.in", "python.org", "java.com", "oracle.com", "openjdk.org", "microsoft.com",
    "mozilla.org", "w3.org", "whatwg.org", "ietf.org", "iso.org", "ieee.org", "acm.org", "itu.int", "3gpp.org",
    "kernel.org", "linuxfoundation.org", "ubuntu.com", "debian.org", "gnu.org", "git-scm.com", "apache.org",
    "mysql.com", "postgresql.org", "sqlite.org", "mongodb.com", "nodejs.org", "react.dev", "php.net", "isocpp.org",
    "android.com", "apple.com", "google.dev", "cloud.google.com", "aws.amazon.com", "ibm.com", "cisco.com", "intel.com", "arm.com",
    "nvidia.com", "arduino.cc", "raspberrypi.com", "raspberrypi.org", "tensorflow.org", "pytorch.org", "scikit-learn.org",
    "numpy.org", "pandas.pydata.org", "matplotlib.org", "opencv.org", "threejs.org", "khronos.org", "nasa.gov", "who.int", "unesco.org",
)


def check_official(url: str) -> str:
    """The cleaned link, or ValueError with a reason for the teacher."""
    url = url.strip()
    try:
        parts = urlsplit(url)
        host, port = (parts.hostname or "").lower().rstrip("."), parts.port
    except ValueError as exc:
        raise ValueError("This is not a valid link") from exc
    if parts.scheme != "https" or not host or parts.username or port not in (None, 443) or any(c.isspace() or c in '<>"\\' for c in url):
        raise ValueError("Paste the full link of the page. It must start with https://")
    if host == LIBRARY_HOST or host.endswith(ENDINGS) or any(host == site or host.endswith(f".{site}") for site in SITES):
        return url
    raise ValueError(f"{host} is not in the list of official websites. Use a government, university or NPTEL page, "
                     "or the website of the maker, such as python.org")
