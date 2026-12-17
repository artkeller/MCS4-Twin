# MCS4-Twin - Python package (digital twin for 4004/4040 systems)
# Version: P1V3R27 | Magic: MCS4TWIN-P1V3R27-20261217 | ID: P=MCS4TWIN O=SECON-TC U=<login at runtime>
# (C) 2026 Thomas Walloschke, secon trust consult
VERSION = "P1V3R27"
MAGIC = "MCS4TWIN-P1V3R27-20261217"
PROJECT_ID = "MCS4TWIN"
ORG_ID = "SECON-TC"


def ident():
    """Identification with the user from the login (not stored in the code)."""
    import getpass
    try:
        user = getpass.getuser()
    except Exception:
        user = "unknown"
    return "%s | U=%s P=%s O=%s" % (MAGIC, user, PROJECT_ID, ORG_ID)
