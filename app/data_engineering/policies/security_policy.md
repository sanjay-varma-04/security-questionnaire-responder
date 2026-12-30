# Acme Cloud - Information Security Policy

Fictional company. Mock document for demo purposes only.

## Security Program Ownership
Acme Cloud's information security program is owned by the Chief Information Security Officer (CISO), who reports to the CEO. Security policies are reviewed and approved by leadership at least once a year.

## Security Awareness Training
All employees and contractors complete security awareness training during onboarding and annually after that. Engineers also complete secure coding training every year. Phishing simulations are run every quarter.

## Vulnerability Management
Production systems and container images are scanned for vulnerabilities weekly. Critical vulnerabilities are patched within 7 days, high within 30 days, and medium within 90 days.

## Penetration Testing
An independent third-party firm performs a penetration test of the Acme Cloud platform once a year. Findings are tracked to closure, and a summary letter is available to customers under NDA.

## Incident Response
Acme Cloud maintains a documented incident response plan that is tested with a tabletop exercise every year. Affected customers are notified of a confirmed security incident involving their data within 72 hours.

## Secure Development
All code changes require peer review before merging. Automated static analysis (SAST) and dependency scanning run on every pull request. Production deployments go through a CI/CD pipeline; engineers cannot deploy directly from their laptops.

## Vendor Risk Management
Third-party vendors that handle customer data go through a security review before onboarding and are re-assessed every year.
