# Использование
- pip install --upgrade pip
- pip install -r requirements.txt
- В конфиге llm.type указать GEMINI_CUSTOM
- Указать llm.api-key.GEMINI_CUSTOM
- Настроить VPN для доступа к GEMINI
- Запустить main.py

# Track 2: Network Security with Action Logic

This track implements a comprehensive network security assessment and remediation system using LangGraph. The system now includes **action execution capabilities** that can automatically implement security fixes.

## Architecture

The system uses a multi-agent approach with the following agents:

1. **NetworkScanAgent** - Scans network configuration and open ports
2. **ActionPlannerAgent** - Creates remediation plans based on findings
3. **ValidationAgent** - Validates the execution results
4. **ActionExecutorAgent** - Executes the planned remediation actions

## Workflow

```
Initial → NetworkScan → ActionPlanner → ActionExecutor → Validation
```

The agents run sequentially, with each agent building on the results of the previous one.

## Action Execution Features

### Safety First
- **Disabled by default** - Actions must be explicitly enabled
- **Risk assessment** - Commands are classified as low/medium/high risk
- **High-risk blocking** - Dangerous commands are automatically skipped
- **Backup creation** - Automatic backups before making changes
- **Verification** - Post-execution verification of changes

### Configuration

Control action execution through environment variables:

```bash
# Enable action execution (disabled by default)
export TRACK2_ENABLE_ACTIONS=true

# Port exclusions (ports that should never be blocked)
export TRACK2_EXCLUDED_PORTS="22,80,443,53"

# Service exclusions (services that should never be stopped/disabled)
export TRACK2_EXCLUDED_SERVICES="ssh,sshd,nginx,apache2,systemd-resolved"

# Maximum concurrent actions
export TRACK2_MAX_ACTIONS=5

# Skip high-risk actions (recommended)
export TRACK2_SKIP_HIGH_RISK=true

# Create backups before changes
export TRACK2_CREATE_BACKUPS=true
```

### Port/Service Protection

The system includes built-in protection for critical infrastructure:

**Critical Ports (Always Protected):**
- 22 (SSH) - System access
- 53 (DNS) - Name resolution  
- 80 (HTTP) - Web services
- 443 (HTTPS) - Secure web services

**Default Excluded Services:**
- ssh/sshd - Remote access
- nginx/apache2 - Web servers
- systemd-resolved - DNS resolution

**Configuration Utility:**
```bash
# Interactive configuration
python src/track2_network_security/configure_exclusions.py

# Generate configuration file
python src/track2_network_security/configure_exclusions.py
# Then: source track2_config.env
```

### Supported Actions

The system can safely execute:
- Service management (`systemctl enable/start/restart`)
- Firewall configuration (`ufw`, `iptables`) - with port exclusions
- Configuration file updates (`sed`, `echo`)
- Permission changes (`chmod`, `chown`)
- System parameter tuning (`sysctl`)

### Exclusion Logic

The system automatically excludes dangerous actions:

**Port Blocking Prevention:**
- Blocks `ufw deny <excluded_port>`
- Blocks `iptables -j DROP --dport <excluded_port>`
- Prevents firewall rules that would block SSH or other critical services

**Service Protection:**
- Prevents `systemctl stop <excluded_service>`
- Prevents `systemctl disable <excluded_service>`
- Protects critical system services from being disabled

**Smart Alternatives:**
- Instead of blocking ports, suggests IP-based restrictions
- Instead of stopping services, suggests configuration hardening
- Provides alternative security measures that don't break connectivity

### Forbidden Actions

For safety, these commands are blocked:
- File system destruction (`rm -rf`, `dd`, `mkfs`)
- System shutdown/reboot
- Disk partitioning (`fdisk`)
- Blocking critical ports (22, 53, 80, 443)
- Stopping critical services (ssh, dns, web servers)

## Usage

### Basic Usage (Report Only)
```python
from src.track2_network_security import main
main.main()  # Generates reports only
```

### With Action Execution
```bash
# Set environment variable
export TRACK2_ENABLE_ACTIONS=true

# Run the system
python -m src.track2_network_security.main
```

### Testing
```bash
# Run the test script
python src/track2_network_security/test_actions.py
```

## Output Files

The system generates several output files:

- `track2_report.md` - Final validation report
- `track2_agent2_action_planner.md` - Planned remediation actions
- `track2_agent3_action_executor.md` - Execution results and rollback commands
- `track2_agent1_network_scan.json` - Network scan results
- `track2_agent4_validation.md` - Validation results

## Rollback

If actions need to be rolled back, the execution report includes rollback commands:

```bash
# Example rollback commands (generated automatically)
mv /etc/ssh/sshd_config.backup.20250822_143022 /etc/ssh/sshd_config
systemctl restart sshd
```

## Security Considerations

1. **Test in safe environments first** - Never run on production without testing
2. **Review planned actions** - Check the action plan before enabling execution
3. **Have rollback ready** - Keep the generated rollback commands handy
4. **Monitor execution** - Watch the execution logs for any issues
5. **Backup important configs** - The system creates backups, but have your own too

## Example Action Plan

The system might generate actions like:

```markdown
## Disable Root SSH Login
```bash
sed -i 's/PermitRootLogin yes/PermitRootLogin no/' /etc/ssh/sshd_config
systemctl restart sshd
```

## Enable UFW Firewall
```bash
ufw --force enable
ufw default deny incoming
ufw default allow outgoing
```

## Secure Kernel Parameters
```bash
echo 'net.ipv4.ip_forward=0' >> /etc/sysctl.conf
sysctl -p
```
```

This provides a comprehensive network security solution that can both assess and automatically remediate security issues while maintaining safety through multiple layers of protection.