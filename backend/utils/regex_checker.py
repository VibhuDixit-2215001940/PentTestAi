import re

def escape_regex(string: str) -> str:
    """Escapes special characters in a string for regex use."""
    return re.escape(string)

def is_valid_url(url: str) -> bool:
    regex = re.compile(
        r'^(https?:\/\/)?'                         # Optional http:// or https://
        r'(([a-zA-Z0-9-]+\.)+[a-zA-Z]{2,})'        # Domain name
        r'(\/[^\s]*)?$'                            # Optional path
    )
    return re.match(regex, url) is not None

def is_valid_ip(ip: str) -> bool:
    regex = r"^(?:(?:25[0-5]|2[0-4]\d|1\d\d|[1-9]?\d)\.){3}(?:25[0-5]|2[0-4]\d|1\d\d|[1-9]?\d)(?:\/(?:[0-9]|[1-2][0-9]|3[0-2]))?$"
    return re.match(regex, ip)
    