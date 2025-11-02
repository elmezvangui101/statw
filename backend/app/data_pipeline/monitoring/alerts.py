"""
Alert Management System

This module provides comprehensive alerting capabilities for data quality monitoring.
It supports multiple notification channels including email, Slack, webhooks, and more.
"""

import json
import logging
import smtplib
import asyncio
from abc import ABC, abstractmethod
from datetime import datetime
from email.mime.text import MimeText
from email.mime.multipart import MimeMultipart
from typing import Dict, List, Optional, Any, Callable
from dataclasses import dataclass, field
from enum import Enum
import requests
import aiohttp
from urllib.parse import urljoin


logger = logging.getLogger(__name__)


class AlertSeverity(Enum):
    """Alert severity levels."""
    CRITICAL = "critical"
    HIGH = "high"
    MEDIUM = "medium"
    LOW = "low"
    INFO = "info"


class AlertStatus(Enum):
    """Alert status tracking."""
    OPEN = "open"
    ACKNOWLEDGED = "acknowledged"
    RESOLVED = "resolved"
    SUPPRESSED = "suppressed"


@dataclass
class AlertRule:
    """Alert rule configuration."""
    name: str
    severity: AlertSeverity
    condition: Callable[[Any], bool]
    message_template: str
    channels: List[str] = field(default_factory=list)
    cooldown_minutes: int = 60
    last_triggered: Optional[datetime] = None
    enabled: bool = True
    metadata: Dict[str, Any] = field(default_factory=dict)


@dataclass
class Alert:
    """Alert message structure."""
    id: str
    rule_name: str
    severity: AlertSeverity
    title: str
    message: str
    timestamp: datetime
    status: AlertStatus = AlertStatus.OPEN
    metadata: Dict[str, Any] = field(default_factory=dict)
    acknowledged_at: Optional[datetime] = None
    resolved_at: Optional[datetime] = None


class AlertChannel(ABC):
    """Abstract base class for alert channels."""

    @abstractmethod
    async def send_alert(self, alert: Alert) -> bool:
        """Send alert through this channel."""
        pass

    @abstractmethod
    def is_configured(self) -> bool:
        """Check if channel is properly configured."""
        pass


class EmailAlert(AlertChannel):
    """Email alert channel."""

    def __init__(
        self,
        smtp_server: str,
        smtp_port: int,
        username: str,
        password: str,
        from_email: str,
        to_emails: List[str],
        use_tls: bool = True
    ):
        self.smtp_server = smtp_server
        self.smtp_port = smtp_port
        self.username = username
        self.password = password
        self.from_email = from_email
        self.to_emails = to_emails
        self.use_tls = use_tls

    def is_configured(self) -> bool:
        """Check if email configuration is complete."""
        return all([
            self.smtp_server,
            self.smtp_port,
            self.username,
            self.password,
            self.from_email,
            self.to_emails
        ])

    async def send_alert(self, alert: Alert) -> bool:
        """Send alert via email."""
        if not self.is_configured():
            logger.error("Email channel not configured")
            return False

        try:
            # Format email content
            subject = f"[{alert.severity.value.upper()}] {alert.title}"
            body = f"""
            Alert Details:
            
            Severity: {alert.severity.value}
            Title: {alert.title}
            Message: {alert.message}
            Timestamp: {alert.timestamp}
            Rule: {alert.rule_name}
            
            Metadata:
            {json.dumps(alert.metadata, indent=2)}
            """

            # Create message
            msg = MimeMultipart()
            msg['From'] = self.from_email
            msg['To'] = ', '.join(self.to_emails)
            msg['Subject'] = subject
            msg.attach(MimeText(body, 'plain'))

            # Send email
            with smtplib.SMTP(self.smtp_server, self.smtp_port) as server:
                if self.use_tls:
                    server.starttls()
                server.login(self.username, self.password)
                server.send_message(msg)

            logger.info(f"Email alert sent: {alert.id}")
            return True

        except Exception as e:
            logger.error(f"Failed to send email alert: {e}")
            return False


class SlackAlert(AlertChannel):
    """Slack alert channel."""

    def __init__(self, webhook_url: str, channel: str = None, username: str = "DataQualityBot"):
        self.webhook_url = webhook_url
        self.channel = channel
        self.username = username

    def is_configured(self) -> bool:
        """Check if Slack configuration is complete."""
        return bool(self.webhook_url)

    async def send_alert(self, alert: Alert) -> bool:
        """Send alert via Slack."""
        if not self.is_configured():
            logger.error("Slack channel not configured")
            return False

        try:
            # Create Slack message
            color = {
                AlertSeverity.CRITICAL: "danger",
                AlertSeverity.HIGH: "warning",
                AlertSeverity.MEDIUM: "warning",
                AlertSeverity.LOW: "good",
                AlertSeverity.INFO: "good"
            }.get(alert.severity, "good")

            slack_payload = {
                "username": self.username,
                "attachments": [
                    {
                        "color": color,
                        "title": alert.title,
                        "text": alert.message,
                        "fields": [
                            {"title": "Severity", "value": alert.severity.value, "short": True},
                            {"title": "Rule", "value": alert.rule_name, "short": True},
                            {"title": "Timestamp", "value": alert.timestamp.isoformat(), "short": True}
                        ],
                        "footer": "Data Quality Monitor",
                        "ts": int(alert.timestamp.timestamp())
                    }
                ]
            }

            if self.channel:
                slack_payload["channel"] = self.channel

            async with aiohttp.ClientSession() as session:
                async with session.post(self.webhook_url, json=slack_payload) as response:
                    if response.status == 200:
                        logger.info(f"Slack alert sent: {alert.id}")
                        return True
                    else:
                        logger.error(f"Slack API error: {response.status}")
                        return False

        except Exception as e:
            logger.error(f"Failed to send Slack alert: {e}")
            return False


class WebhookAlert(AlertChannel):
    """Generic webhook alert channel."""

    def __init__(
        self,
        webhook_url: str,
        headers: Optional[Dict[str, str]] = None,
        method: str = "POST",
        timeout: int = 30
    ):
        self.webhook_url = webhook_url
        self.headers = headers or {"Content-Type": "application/json"}
        self.method = method.upper()
        self.timeout = timeout

    def is_configured(self) -> bool:
        """Check if webhook configuration is complete."""
        return bool(self.webhook_url)

    async def send_alert(self, alert: Alert) -> bool:
        """Send alert via webhook."""
        if not self.is_configured():
            logger.error("Webhook channel not configured")
            return False

        try:
            payload = {
                "alert_id": alert.id,
                "rule_name": alert.rule_name,
                "severity": alert.severity.value,
                "title": alert.title,
                "message": alert.message,
                "timestamp": alert.timestamp.isoformat(),
                "metadata": alert.metadata
            }

            async with aiohttp.ClientSession(timeout=aiohttp.ClientTimeout(total=self.timeout)) as session:
                if self.method == "POST":
                    async with session.post(self.webhook_url, json=payload, headers=self.headers) as response:
                        return response.status < 300
                elif self.method == "PUT":
                    async with session.put(self.webhook_url, json=payload, headers=self.headers) as response:
                        return response.status < 300
                else:
                    logger.error(f"Unsupported HTTP method: {self.method}")
                    return False

        except Exception as e:
            logger.error(f"Failed to send webhook alert: {e}")
            return False


class AlertManager:
    """Central alert management system."""

    def __init__(self):
        self.channels: Dict[str, AlertChannel] = {}
        self.rules: Dict[str, AlertRule] = {}
        self.active_alerts: Dict[str, Alert] = {}
        self.alert_history: List[Alert] = []

    def add_channel(self, name: str, channel: AlertChannel):
        """Add an alert channel."""
        self.channels[name] = channel
        logger.info(f"Added alert channel: {name}")

    def add_rule(self, rule: AlertRule):
        """Add an alert rule."""
        self.rules[rule.name] = rule
        logger.info(f"Added alert rule: {rule.name}")

    async def evaluate_rule(self, rule: AlertRule, data: Any) -> Optional[Alert]:
        """Evaluate an alert rule and return alert if triggered."""
        try:
            # Check if rule is enabled
            if not rule.enabled:
                return None

            # Check cooldown period
            if rule.last_triggered:
                time_since_last = datetime.now() - rule.last_triggered
                if time_since_last.total_seconds() < rule.cooldown_minutes * 60:
                    return None

            # Evaluate condition
            triggered = rule.condition(data)
            if not triggered:
                return None

            # Create alert
            alert = Alert(
                id=f"{rule.name}-{int(datetime.now().timestamp())}",
                rule_name=rule.name,
                severity=rule.severity,
                title=f"Alert: {rule.name}",
                message=rule.message_template.format(data),
                timestamp=datetime.now()
            )

            # Update rule timestamp
            rule.last_triggered = datetime.now()

            # Store alert
            self.active_alerts[alert.id] = alert
            self.alert_history.append(alert)

            # Send to configured channels
            await self.send_alert(alert, rule.channels)

            return alert

        except Exception as e:
            logger.error(f"Error evaluating rule {rule.name}: {e}")
            return None

    async def send_alert(self, alert: Alert, channels: List[str]):
        """Send alert through specified channels."""
        tasks = []
        for channel_name in channels:
            channel = self.channels.get(channel_name)
            if channel and channel.is_configured():
                tasks.append(channel.send_alert(alert))

        if tasks:
            results = await asyncio.gather(*tasks, return_exceptions=True)
            successful = sum(1 for r in results if r is True)
            logger.info(f"Alert {alert.id} sent to {successful}/{len(tasks)} channels")

    def acknowledge_alert(self, alert_id: str) -> bool:
        """Acknowledge an alert."""
        alert = self.active_alerts.get(alert_id)
        if alert and alert.status == AlertStatus.OPEN:
            alert.status = AlertStatus.ACKNOWLEDGED
            alert.acknowledged_at = datetime.now()
            logger.info(f"Alert acknowledged: {alert_id}")
            return True
        return False

    def resolve_alert(self, alert_id: str) -> bool:
        """Resolve an alert."""
        alert = self.active_alerts.get(alert_id)
        if alert:
            alert.status = AlertStatus.RESOLVED
            alert.resolved_at = datetime.now()
            logger.info(f"Alert resolved: {alert_id}")
            return True
        return False

    def get_active_alerts(self, severity: Optional[AlertSeverity] = None) -> List[Alert]:
        """Get active alerts, optionally filtered by severity."""
        alerts = [alert for alert in self.active_alerts.values() 
                 if alert.status == AlertStatus.OPEN]
        
        if severity:
            alerts = [alert for alert in alerts if alert.severity == severity]
        
        return alerts

    def get_alert_history(self, limit: int = 100) -> List[Alert]:
        """Get recent alert history."""
        return sorted(
            self.alert_history,
            key=lambda x: x.timestamp,
            reverse=True
        )[:limit]

    async def send_test_alert(self, channel_name: str):
        """Send a test alert to verify channel configuration."""
        test_alert = Alert(
            id=f"test-{int(datetime.now().timestamp())}",
            rule_name="test",
            severity=AlertSeverity.INFO,
            title="Test Alert",
            message="This is a test alert from the data quality monitoring system.",
            timestamp=datetime.now()
        )

        channel = self.channels.get(channel_name)
        if channel:
            return await channel.send_alert(test_alert)
        return False


# Predefined alert rules
def create_default_alert_rules() -> List[AlertRule]:
    """Create a set of default alert rules."""
    rules = []

    # Data freshness rule
    rules.append(AlertRule(
        name="data_freshness",
        severity=AlertSeverity.HIGH,
        condition=lambda data: data.get('max_age_hours', 0) > 24,
        message_template="Data is {max_age_hours} hours old (threshold: 24 hours)",
        channels=["email", "slack"]
    ))

    # Data anomaly rule
    rules.append(AlertRule(
        name="data_anomaly",
        severity=AlertSeverity.MEDIUM,
        condition=lambda data: data.get('anomaly_count', 0) > 10,
        message_template="Detected {anomaly_count} data anomalies",
        channels=["slack"]
    ))

    # Source availability rule
    rules.append(AlertRule(
        name="source_availability",
        severity=AlertSeverity.CRITICAL,
        condition=lambda data: data.get('unavailable_sources', 0) > 0,
        message_template="{unavailable_sources} data sources are unavailable",
        channels=["email", "slack", "webhook"]
    ))

    # Processing error rule
    rules.append(AlertRule(
        name="processing_errors",
        severity=AlertSeverity.MEDIUM,
        condition=lambda data: data.get('error_rate', 0) > 0.05,
        message_template="Processing error rate is {error_rate:.2%} (threshold: 5%)",
        channels=["email", "slack"]
    ))

    # Quality score rule
    rules.append(AlertRule(
        name="quality_score",
        severity=AlertSeverity.HIGH,
        condition=lambda data: data.get('overall_quality_score', 1.0) < 0.8,
        message_template="Overall quality score is {overall_quality_score:.2f} (threshold: 0.8)",
        channels=["email", "slack"]
    ))

    return rules
