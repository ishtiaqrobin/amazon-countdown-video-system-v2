# Security Policy

## Reporting a vulnerability

If you find a security vulnerability in this project, please report it
privately:

- Preferred: use GitHub's private vulnerability reporting for this
  repository ("Security" tab -> "Report a vulnerability"), if it is
  enabled.
- Otherwise, open a GitHub issue that describes the affected component and
  the general impact **without** exploit details, proof-of-concept code, or
  any secrets, and ask the maintainer for a private channel to share the
  details.

Please do not publish vulnerability details publicly before the maintainer
has had a chance to fix them.

## Scope notes

- This is a local video-building pipeline; it does not run a server and
  should never need your credentials. Never commit API keys, tokens,
  passwords, or personal data to this repository, and treat any credential
  you find in a fork or issue as compromised.
- `setup.sh` downloads the Inter font and Kokoro TTS models from their
  upstream GitHub releases. Review the script before running it, as with
  any shell script.
- Product data, images, and clips you feed into the pipeline are your
  responsibility; only use material you have the rights to use.
