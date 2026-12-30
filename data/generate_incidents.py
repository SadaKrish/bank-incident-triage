"""Generate SYNTHETIC bank IT incident tickets.

Every ticket is built from the templates below. All names, NICs, phone numbers,
account numbers and card numbers are invented; nothing comes from a real bank.

Usage: python data/generate_incidents.py --rows-per-team 300 --seed 42
"""
from __future__ import annotations

import argparse
import csv
import random
from pathlib import Path

TEAMS = {
    "CORE-BANKING": {
        "short": ["Core banking screen freezes at teller counter", "End of day batch not completed",
                  "Savings account balance not updated", "Fixed deposit interest not calculated",
                  "Loan repayment schedule wrong", "Cannot open new savings account in core system",
                  "Teller cash posting rejected", "General ledger does not balance after EOD"],
        "long": ["The end of day batch stopped at the interest calculation step and branches cannot start the new business date.",
                 "Teller cannot post a cash deposit to account {acc}, the core banking system shows a posting error.",
                 "Loan instalment was recovered twice from account {acc} by the core banking standing order job.",
                 "Fixed deposit renewal did not run and the maturity interest is missing for several customers.",
                 "Passbook printing at {branch} branch shows an old ledger balance after the deposit.",
                 "Customer master record for {name} cannot be updated, the core banking screen shows record locked."],
    },
    "CARDS-ATM": {
        "short": ["ATM at {branch} out of service", "ATM did not dispense cash but account debited",
                  "Debit card declined at POS terminal", "Card stuck in ATM machine", "Credit card statement not generated",
                  "POS terminal cannot connect for settlement", "New debit card not activated", "ATM cash cassette error"],
        "long": ["The ATM at {branch} shows a cash dispenser fault and customers cannot withdraw money.",
                 "Customer {name} says the ATM debited the account but did not dispense the cash, card {card}.",
                 "Card {card} is declined at supermarket POS terminals although the balance is enough.",
                 "Merchant POS settlement batch failed and yesterday's card sales are not credited.",
                 "The card printing machine stopped and new debit cards cannot be issued at {branch}.",
                 "ATM card reader keeps rejecting chip cards since this morning."],
    },
    "DIGITAL-BANKING": {
        "short": ["Mobile banking app crashes at login", "Internet banking page not loading", "OTP SMS not received for mobile app",
                  "App shows blank screen after update", "Cannot register for online banking", "Bill payment menu missing in app",
                  "Mobile app fingerprint login not working", "E-statement download fails in internet banking"],
        "long": ["Customer {name} cannot log in to the mobile banking app after the latest update, phone {phone}.",
                 "Internet banking shows a session timeout message on every page in the browser.",
                 "Several customers report that the OTP message arrives late so app registration fails.",
                 "The mobile app closes itself when the customer opens the account summary screen.",
                 "Online banking user registration gives an unknown error at the final step, email {email}.",
                 "Android users cannot see the bill payment menu in the app since the new release."],
    },
    "PAYMENTS": {
        "short": ["CEFTS transfer pending for hours", "SLIPS outward file rejected", "SWIFT message stuck in queue",
                  "RTGS payment not acknowledged", "Interbank transfer debited but not credited", "Salary bulk payment file failed",
                  "QR merchant payment not settled", "Duplicate CEFTS transfer"],
        "long": ["A CEFTS transfer from account {acc} was debited but the beneficiary bank has not received it.",
                 "The outward SLIPS file was rejected by the clearing house because of a format error.",
                 "SWIFT MT103 messages are waiting in the queue and are not released to the correspondent bank.",
                 "The corporate salary bulk upload was processed only partly and some beneficiaries are unpaid.",
                 "RTGS settlement confirmation is missing for a high value payment sent this morning.",
                 "Interbank payment gateway returns timeout for all outgoing transfers."],
    },
    "INFRA-NETWORK": {
        "short": ["{branch} branch network down", "VPN not connecting for remote staff", "Server disk space full",
                  "Branch printer not working", "Slow network at {branch}", "Email server not responding",
                  "Staff PC does not start", "Shared folder not accessible"],
        "long": ["The whole {branch} branch lost its WAN link and no PC can reach the data centre.",
                 "Staff working from home cannot connect to the VPN, the client shows a gateway timeout.",
                 "The application server raised an alert for disk usage above 95 percent.",
                 "The backup job failed last night because the storage server was not reachable.",
                 "The router at {branch} restarts every few minutes and the network is very slow.",
                 "Office printer and shared folder are unavailable after the switch was replaced."],
    },
    "CYBER-SECURITY": {
        "short": ["Unauthorised transfer reported by customer", "Phishing email received by staff", "Suspicious login from another country",
                  "Malware alert on branch PC", "Fake bank website reported", "Customer shared OTP with fraud caller",
                  "Many failed admin login attempts", "Possible customer data leak"],
        "long": ["Customer {name} says money was transferred from account {acc} without approval and suspects fraud, NIC {nic}.",
                 "Staff received a phishing email asking for the password and one user clicked the link.",
                 "Antivirus detected ransomware behaviour on a computer at {branch} branch.",
                 "A fake website copying our bank login page is collecting customer passwords.",
                 "Customer gave the OTP to a caller pretending to be from the bank, account {acc} may be compromised.",
                 "Security monitoring shows many failed logins to an admin account from an unknown foreign IP address."],
    },
}
FIRST = ["Nimal", "Kamal", "Priya", "Tharindu", "Sanduni", "Fathima", "Ravi", "Dilani", "Arjun", "Meera"]
LAST = ["Perera", "Silva", "Fernando", "Rajan", "Jayasinghe", "Hassan", "Kumar", "Bandara", "Nadarajah", "Dias"]
BRANCHES = ["Colombo", "Kandy", "Galle", "Jaffna", "Trincomalee", "Matara", "Kurunegala", "Batticaloa"]
VAGUE_SHORT = ["Urgent issue", "System not working", "Error message on screen", "Customer complaint", "Please help"]
VAGUE_LONG = ["The system gives an error and work has stopped.", "It was working yesterday, please check.",
              "Several users have the same problem."]
NOISE = ["", "Please treat as urgent.", "Started this morning.", "Customer is waiting at the counter.", "Reported by phone.",
         "Restarting did not help."]


def fill(text: str, rng: random.Random) -> str:
    first, last = rng.choice(FIRST), rng.choice(LAST)
    digits = lambda n: "".join(str(rng.randint(0, 9)) for _ in range(n))  # noqa: E731
    return text.format(
        name=f"{first} {last}", branch=rng.choice(BRANCHES), acc="00" + digits(10),
        card=f"4000 00{digits(2)} {digits(4)} {digits(4)}",  # invented, not an issued card
        phone="07" + digits(8), nic=digits(9) + "V", email=f"{first}.{last}@example.com".lower())


def make_rows(per_team: int, seed: int) -> list[dict]:
    rng = random.Random(seed)
    rows = []
    for team, spec in TEAMS.items():
        for _ in range(per_team):
            # Real tickets are messy: some titles and bodies are vague, a few are mislabelled.
            short = rng.choice(VAGUE_SHORT) if rng.random() < 0.20 else fill(rng.choice(spec["short"]), rng)
            body = rng.choice(VAGUE_LONG) if rng.random() < 0.08 else fill(rng.choice(spec["long"]), rng)
            label = rng.choice([t for t in TEAMS if t != team]) if rng.random() < 0.03 else team
            rows.append({"short_description": short, "description": f"{body} {rng.choice(NOISE)}".strip(),
                         "assignment_group": label})
    rng.shuffle(rows)
    return [{"incident_id": f"INC{i:06d}", **r} for i, r in enumerate(rows, 1)]


def main() -> None:
    p = argparse.ArgumentParser()
    p.add_argument("--rows-per-team", type=int, default=300)
    p.add_argument("--seed", type=int, default=42)
    p.add_argument("--out", default=str(Path(__file__).parent / "incidents.csv"))
    a = p.parse_args()
    rows = make_rows(a.rows_per_team, a.seed)
    with open(a.out, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]), lineterminator="\n")
        w.writeheader()
        w.writerows(rows)
    print(f"wrote {len(rows)} synthetic incidents to {a.out}")


if __name__ == "__main__":
    main()
