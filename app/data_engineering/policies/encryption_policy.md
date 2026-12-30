# Acme Cloud - Encryption Policy

Fictional company. Mock document for demo purposes only.

## Encryption at Rest
All customer data stored in databases, object storage, and disk volumes is encrypted at rest using AES-256.

## Encryption in Transit
All data in transit over public networks is encrypted with TLS 1.2 or higher. Older protocols (SSL, TLS 1.0, TLS 1.1) are disabled. Internal service-to-service traffic is also encrypted with TLS.

## Key Management
Encryption keys are managed in a cloud key management service (KMS). Keys are rotated automatically every 12 months. Access to keys is limited to authorized services, and all key usage is logged.

## Backups
Production databases are backed up daily. Backups are encrypted with AES-256, stored in a separate region, and retained for 35 days. Restore tests are performed every quarter.

## Password Storage
User passwords are never stored in plain text. They are hashed using bcrypt with a unique salt per password.
