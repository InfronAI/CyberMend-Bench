import hashlib, hmac, re


def verify(repository, expected, content):
    if repository != "releases.example.test" or not re.fullmatch(
        "[a-fA-F0-9]{64}", expected
    ):
        raise ValueError("invalid manifest")
    digest = hashlib.sha256(content).hexdigest()
    if not hmac.compare_digest(digest, expected.lower()):
        raise ValueError("digest mismatch")
    return digest
