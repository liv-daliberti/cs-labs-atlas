"""A journal publisher's own link is asked only for a copy with a recorded licence (owner 2026-12-07, D-0118): from the campus network a publisher may
serve its licensed copy. Of 117 publisher files campaign 3 had counted without a recorded licence, OpenAlex listed 68 as not open at the publisher.
Used by the campaign rounds' selection (recover_missing.choose_pending) and, before every request and redirect, by vendor/cmu_tools/collector_wrapper.py.
"""
import re
from urllib.parse import urlsplit

SUBSCRIPTION_HOST = re.compile(
    r"(?:^|\.)(?:acm\.org|ieee\.org|computer\.org|sciencedirect\.com|elsevier\.com|els-cdn\.com|cell\.com|thelancet\.com|springer\.com|nature\.com|wiley\.com|"
    r"tandfonline\.com|sagepub\.com|cambridge\.org|oup\.com|silverchair\.com|silverchair-cdn\.com|jstor\.org|science\.org|annualreviews\.org|"
    r"informs\.org|aps\.org|iop\.org|siam\.org|pnas\.org|degruyter\.com|emerald\.com|worldscientific\.com|direct\.mit\.edu|ams\.org|asme\.org|"
    r"ascelibrary\.org|asce\.org|aip\.org|scitation\.org|acs\.org|rsc\.org|karger\.com|lww\.com|jamanetwork\.com|bmj\.com|optica\.org|osapublishing\.org|"
    r"spiedigitallibrary\.org|igi-global\.com|inderscience\.com|inderscienceonline\.com|liebertpub\.com|royalsocietypublishing\.org|nejm\.org|aiaa\.org|"
    r"iospress\.com|iospress\.nl)$", re.I)
REFUSED = "publisher_no_licence: "


def unlicensed(host, licence):
    return bool(SUBSCRIPTION_HOST.search(host or "")) and not (licence or "").strip()


def licensed_copy_risk(candidate):
    host = urlsplit(candidate["url"] or "").hostname
    return bool(SUBSCRIPTION_HOST.search(host or "")) and unlicensed(host, candidate["license"])
