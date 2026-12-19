"""Live Crossref smoke test for the report verifier (ADR-004).

Looks up a few DOIs on the real Crossref REST API and prints what the verifier
would see. It writes nothing to the repository: the cache is a temporary
folder that is deleted afterwards. Crossref is free but external, so run this
only when the repository owner has approved it and the DOIs.

    python -m evaluation.crossref_smoke [DOI ...]

Without arguments it looks up the three DOIs proposed for approval, which are
sources cited in docs/references.md.
"""
import argparse
import os
import tempfile

from dotenv import load_dotenv

from agent.crossref import CrossrefClient, crossref_years, well_formed_doi

PROPOSED_DOIS = ("10.1609/aimag.v17i3.1232",
                 "10.18653/v1/2023.findings-emnlp.467",
                 "10.1038/s41598-023-41032-5")


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("dois", nargs="*", default=list(PROPOSED_DOIS))
    args = parser.parse_args(argv)
    # The agents read CROSSREF_MAILTO from .env; loading it here too makes the
    # smoke check use the same (polite) pool as the runs it checks.
    load_dotenv()
    with tempfile.TemporaryDirectory() as cache:
        client = CrossrefClient(mailto=os.environ.get("CROSSREF_MAILTO"), cache_dir=cache)
        print(f"Crossref pool: {client.pool}")
        for raw in args.dois:
            doi = well_formed_doi(raw)
            if doi is None:
                print(f"{raw}: not a well-formed DOI (would be unresolved: no_doi, malformed)")
                continue
            entry = client.lookup(doi)
            line = f"{doi}: {entry['result']} (HTTP {entry.get('http_status')}, attempts {entry['attempts']})"
            message = entry.get("message")
            if message:
                first = next(iter(message.get("author") or []), {})
                line += (f"\n  title: {(message.get('title') or [''])[0]}"
                         f"\n  subtitle: {(message.get('subtitle') or [''])[0]}"
                         f"\n  first author family name: {first.get('family')}"
                         f"\n  years: {crossref_years(message)}"
                         f"\n  venue: {(message.get('container-title') or [''])[0]}")
            print(line)
        print(f"Requests made: {client.requests}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
