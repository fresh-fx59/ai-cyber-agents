This ufw configuration prioritizes security by default, allowing only essential services for a public development and hosting server.  All unnecessary ports are blocked to minimize the attack surface.  SSH (port 22) remains open for administrative access.  Ports used by Docker containers are allowed, assuming appropriate security measures are in place within the containers themselves.  The default deny incoming policy ensures that any unlisted traffic is blocked.

```bash
sudo ufw default deny incoming
sudo ufw default allow outgoing
sudo ufw allow 22
sudo ufw allow 80
sudo ufw allow 700
sudo ufw allow 901
sudo ufw allow 5432
sudo ufw allow 112
echo 'y' | sudo ufw enable
```