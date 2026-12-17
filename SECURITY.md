# Security policy

## Supported versions

Only the latest release receives security fixes. The project is at an early stage
(0.x), so please upgrade to the newest version before reporting.

## Reporting a vulnerability

Please do not open a public issue for a security problem.

Report it privately through GitHub: open the **Security** tab of this repository
and choose **Report a vulnerability**. This is the preferred channel. If you cannot
use GitHub, email security@jome.app. Include:

- what you found and why it matters;
- the version, and the steps or input needed to reproduce it;
- any suggested fix, if you have one.

This is a small, volunteer-maintained project. I aim to acknowledge a report
within 14 days, and to fix and disclose a confirmed issue within 90 days of the
report, sooner when the fix is simple. I will agree the timeline with you, and I
will credit you in the release notes unless you prefer to stay anonymous. These
are targets, not guarantees.

## What is in scope

- Problems in this tool's own code, such as unsafe handling of server responses,
  unsafe file output, or leaking credentials or contact details through request
  headers or logs.
- Dependencies pinned or required by this project, when the issue affects this
  tool's users.

## What is out of scope

- Vulnerabilities in the Overpass API software, public Overpass servers, or the
  Docker image used in [docs/local-overpass.md](docs/local-overpass.md). Report
  those to their own projects.
- Errors or vandalism in OpenStreetMap data itself.
- Rate limiting or blocking by public servers. That is expected behaviour, and
  the tool asks you to follow each server's usage policy.

## Good practice for users

- Set a real contact in `--user-agent`, as public servers ask. Do not put secrets
  in it.
- Only point `--mirror` and `OVERPASS_MIRRORS` at servers you trust. The tool
  sends your query to the URL you give it and parses the response as JSON.
- Treat extracted files as untrusted input in whatever you load them into. They
  contain user-contributed OSM tags.
