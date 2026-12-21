import secrets
import dns.resolver

FREE_AND_DISPOSABLE_DOMAINS = {
    "gmail.com", "yahoo.com", "outlook.com", "hotmail.com", "live.com",
    "icloud.com", "proton.me", "protonmail.com", "rediffmail.com", "aol.com",
    "mailinator.com", "tempmail.com", "guerrillamail.com", "10minutemail.com",
}

ACADEMIC_SUFFIXES = (".ac.in", ".edu.in", ".res.in", ".ernet.in", ".gov.in", ".nic.in", ".in", ".co.in", ".org.in", ".net.in", ".ind.in", ".edu", ".org", ".net", ".com", ".info", ".tech", ".engineering", ".college", ".university", ".institute", ".academy", ".education", ".io")


def validate_verification_domain(email: str, track: str) -> tuple[bool, str]:
    """
    Validates domain against track ('student' or 'professional').
    Returns (is_valid, domain_or_error_message).
    """
    domain = email.strip().lower().split("@")[-1]

    if domain in FREE_AND_DISPOSABLE_DOMAINS:
        return False, "Personal or disposable email providers are not eligible for verification."

    is_academic = domain.endswith(ACADEMIC_SUFFIXES)

    if track == "professional" and is_academic:
        return False, "Academic domains cannot be used for the Verified Professional badge."

    if not has_valid_mx(domain):
        return False, f"Domain '{domain}' does not have valid mail (MX) servers."

    return True, domain


def has_valid_mx(domain: str) -> bool:
    try:
        records = dns.resolver.resolve(domain, "MX")
        return len(records) > 0
    except Exception:
        return False


def generate_otp() -> str:
    return f"{secrets.randbelow(1_000_000):06d}"


def send_otp_email(email: str, otp: str, track: str) -> None:
    """
    Dev placeholder executed in FastAPI BackgroundTasks.
    Swap with SMTP / Resend / Brevo in production.
    """
    print(f"\n[OTP DISPATCH] To: {email} | Track: {track} | Code: {otp} (valid 10 mins)\n")
