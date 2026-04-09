"""
Azure Cost Anomaly Detector
Analyzes daily costs by resource group and sends email alerts when costs rise more than a threshold.
"""

import os
import json
import logging
from datetime import datetime, timedelta
from typing import Optional
import smtplib
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart

from azure.identity import DefaultAzureCredential
from azure.mgmt.costmanagement import CostManagementClient
from azure.mgmt.costmanagement.models import (
    QueryDefinition,
    QueryTimePeriod,
    QueryDataset,
    QueryAggregation,
    QueryGrouping,
    ExportType,
    TimeframeType,
    GranularityType,
)

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


class AzureCostAnomalyDetector:
    """Detects cost anomalies in Azure resource groups."""
    
    def __init__(
        self,
        subscription_id: str,
        threshold_percent: float = 10.0,
        lookback_days: int = 7,
    ):
        """
        Initialize the anomaly detector.
        
        Args:
            subscription_id: Azure subscription ID to monitor
            threshold_percent: Percentage increase to trigger an alert (default: 10%)
            lookback_days: Days to look back for baseline calculation (default: 7)
        """
        self.subscription_id = subscription_id
        self.threshold_percent = threshold_percent
        self.lookback_days = lookback_days
        
        # Initialize Azure credentials and client
        self.credential = DefaultAzureCredential()
        self.cost_client = CostManagementClient(self.credential)
        
    def get_daily_costs_by_resource_group(
        self,
        start_date: datetime,
        end_date: datetime,
    ) -> dict:
        """
        Query Azure Cost Management for daily costs grouped by resource group.
        
        Returns:
            Dictionary mapping resource group names to their daily costs
        """
        scope = f"/subscriptions/{self.subscription_id}"
        
        query = QueryDefinition(
            type=ExportType.ACTUAL_COST,
            timeframe=TimeframeType.CUSTOM,
            time_period=QueryTimePeriod(
                from_property=start_date,
                to=end_date,
            ),
            dataset=QueryDataset(
                granularity=GranularityType.DAILY,
                aggregation={
                    "totalCost": QueryAggregation(
                        name="Cost",
                        function="Sum",
                    )
                },
                grouping=[
                    QueryGrouping(
                        type="Dimension",
                        name="ResourceGroup",
                    ),
                    QueryGrouping(
                        type="Dimension",
                        name="UsageDate",
                    ),
                ],
            ),
        )
        
        try:
            result = self.cost_client.query.usage(scope=scope, parameters=query)
            return self._parse_cost_results(result)
        except Exception as e:
            logger.error(f"Failed to query costs: {e}")
            raise
    
    def _parse_cost_results(self, result) -> dict:
        """Parse the cost query results into a structured format."""
        costs_by_rg = {}
        
        if not result.rows:
            logger.warning("No cost data returned from query")
            return costs_by_rg
        
        # Find column indices
        columns = {col.name.lower(): idx for idx, col in enumerate(result.columns)}
        cost_idx = columns.get('cost', columns.get('totalcost', 0))
        rg_idx = columns.get('resourcegroup', 1)
        date_idx = columns.get('usagedate', 2)
        
        for row in result.rows:
            resource_group = row[rg_idx] or "Unknown"
            cost = float(row[cost_idx] or 0)
            usage_date = str(row[date_idx])
            
            if resource_group not in costs_by_rg:
                costs_by_rg[resource_group] = {}
            
            costs_by_rg[resource_group][usage_date] = cost
        
        return costs_by_rg
    
    def detect_anomalies(self) -> list[dict]:
        """
        Detect cost anomalies by comparing recent costs to baseline.
        
        Returns:
            List of anomaly dictionaries with resource group info and cost details
        """
        today = datetime.utcnow().date()
        yesterday = today - timedelta(days=1)
        baseline_start = today - timedelta(days=self.lookback_days + 1)
        
        # Get costs for the lookback period plus yesterday
        costs = self.get_daily_costs_by_resource_group(
            start_date=datetime.combine(baseline_start, datetime.min.time()),
            end_date=datetime.combine(today, datetime.min.time()),
        )
        
        anomalies = []
        yesterday_str = yesterday.strftime("%Y%m%d")
        
        for resource_group, daily_costs in costs.items():
            # Get yesterday's cost
            yesterday_cost = daily_costs.get(yesterday_str, 0)
            
            # Calculate baseline (average of previous days, excluding yesterday)
            baseline_costs = [
                cost for date, cost in daily_costs.items()
                if date != yesterday_str
            ]
            
            if not baseline_costs:
                logger.info(f"No baseline data for {resource_group}, skipping")
                continue
            
            baseline_avg = sum(baseline_costs) / len(baseline_costs)
            
            # Skip if baseline is zero (avoid division by zero)
            if baseline_avg == 0:
                if yesterday_cost > 0:
                    # New costs appeared - this is worth alerting
                    anomalies.append({
                        "resource_group": resource_group,
                        "yesterday_cost": yesterday_cost,
                        "baseline_avg": 0,
                        "percent_increase": float('inf'),
                        "is_new_spend": True,
                    })
                continue
            
            # Calculate percent increase
            percent_increase = ((yesterday_cost - baseline_avg) / baseline_avg) * 100
            
            if percent_increase >= self.threshold_percent:
                anomalies.append({
                    "resource_group": resource_group,
                    "yesterday_cost": round(yesterday_cost, 2),
                    "baseline_avg": round(baseline_avg, 2),
                    "percent_increase": round(percent_increase, 2),
                    "is_new_spend": False,
                })
                logger.info(
                    f"Anomaly detected in {resource_group}: "
                    f"{percent_increase:.1f}% increase (${yesterday_cost:.2f} vs ${baseline_avg:.2f} avg)"
                )
        
        return anomalies


class EmailNotifier:
    """Sends email notifications for cost anomalies."""
    
    def __init__(
        self,
        smtp_server: str,
        smtp_port: int,
        sender_email: str,
        sender_password: str,
        recipient_emails: list[str],
    ):
        """
        Initialize the email notifier.
        
        Args:
            smtp_server: SMTP server address (e.g., smtp.gmail.com)
            smtp_port: SMTP server port (e.g., 587 for TLS)
            sender_email: Email address to send from
            sender_password: App password or SMTP password
            recipient_emails: List of email addresses to notify
        """
        self.smtp_server = smtp_server
        self.smtp_port = smtp_port
        self.sender_email = sender_email
        self.sender_password = sender_password
        self.recipient_emails = recipient_emails
    
    def send_anomaly_alert(self, anomalies: list[dict], subscription_id: str) -> bool:
        """
        Send an email alert for detected anomalies.
        
        Args:
            anomalies: List of anomaly dictionaries
            subscription_id: Azure subscription ID for reference
            
        Returns:
            True if email sent successfully, False otherwise
        """
        if not anomalies:
            logger.info("No anomalies to report")
            return True
        
        subject = f"⚠️ Azure Cost Alert: {len(anomalies)} Resource Group(s) Exceeded Threshold"
        
        # Build HTML email body
        html_body = self._build_email_html(anomalies, subscription_id)
        text_body = self._build_email_text(anomalies, subscription_id)
        
        msg = MIMEMultipart("alternative")
        msg["Subject"] = subject
        msg["From"] = self.sender_email
        msg["To"] = ", ".join(self.recipient_emails)
        
        msg.attach(MIMEText(text_body, "plain"))
        msg.attach(MIMEText(html_body, "html"))
        
        try:
            with smtplib.SMTP(self.smtp_server, self.smtp_port) as server:
                server.starttls()
                server.login(self.sender_email, self.sender_password)
                server.sendmail(
                    self.sender_email,
                    self.recipient_emails,
                    msg.as_string(),
                )
            logger.info(f"Alert email sent to {self.recipient_emails}")
            return True
        except Exception as e:
            logger.error(f"Failed to send email: {e}")
            return False
    
    def _build_email_html(self, anomalies: list[dict], subscription_id: str) -> str:
        """Build an HTML email body for the anomaly alert."""
        rows = ""
        for a in anomalies:
            if a.get("is_new_spend"):
                increase_text = "New Spend"
            else:
                increase_text = f"+{a['percent_increase']}%"
            
            rows += f"""
            <tr>
                <td style="padding: 12px; border-bottom: 1px solid #eee;">{a['resource_group']}</td>
                <td style="padding: 12px; border-bottom: 1px solid #eee; text-align: right;">${a['yesterday_cost']:.2f}</td>
                <td style="padding: 12px; border-bottom: 1px solid #eee; text-align: right;">${a['baseline_avg']:.2f}</td>
                <td style="padding: 12px; border-bottom: 1px solid #eee; text-align: right; color: #dc2626; font-weight: bold;">{increase_text}</td>
            </tr>
            """
        
        return f"""
        <!DOCTYPE html>
        <html>
        <head>
            <style>
                body {{ font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif; }}
            </style>
        </head>
        <body style="margin: 0; padding: 20px; background-color: #f5f5f5;">
            <div style="max-width: 600px; margin: 0 auto; background: white; border-radius: 8px; overflow: hidden; box-shadow: 0 2px 8px rgba(0,0,0,0.1);">
                <div style="background: linear-gradient(135deg, #dc2626, #991b1b); padding: 24px; color: white;">
                    <h1 style="margin: 0; font-size: 24px;">⚠️ Azure Cost Anomaly Alert</h1>
                    <p style="margin: 8px 0 0 0; opacity: 0.9;">Subscription: {subscription_id[:8]}...</p>
                </div>
                <div style="padding: 24px;">
                    <p style="margin: 0 0 16px 0; color: #666;">
                        The following resource groups have exceeded the cost threshold:
                    </p>
                    <table style="width: 100%; border-collapse: collapse; font-size: 14px;">
                        <thead>
                            <tr style="background: #f9fafb;">
                                <th style="padding: 12px; text-align: left; border-bottom: 2px solid #eee;">Resource Group</th>
                                <th style="padding: 12px; text-align: right; border-bottom: 2px solid #eee;">Yesterday</th>
                                <th style="padding: 12px; text-align: right; border-bottom: 2px solid #eee;">7-Day Avg</th>
                                <th style="padding: 12px; text-align: right; border-bottom: 2px solid #eee;">Change</th>
                            </tr>
                        </thead>
                        <tbody>
                            {rows}
                        </tbody>
                    </table>
                    <p style="margin: 24px 0 0 0; padding-top: 16px; border-top: 1px solid #eee; color: #999; font-size: 12px;">
                        Generated at {datetime.utcnow().strftime('%Y-%m-%d %H:%M UTC')} by Azure Cost Anomaly Detector
                    </p>
                </div>
            </div>
        </body>
        </html>
        """
    
    def _build_email_text(self, anomalies: list[dict], subscription_id: str) -> str:
        """Build a plain text email body for the anomaly alert."""
        lines = [
            "AZURE COST ANOMALY ALERT",
            f"Subscription: {subscription_id}",
            "",
            "The following resource groups have exceeded the cost threshold:",
            "",
        ]
        
        for a in anomalies:
            if a.get("is_new_spend"):
                increase_text = "New Spend"
            else:
                increase_text = f"+{a['percent_increase']}%"
            
            lines.append(
                f"- {a['resource_group']}: ${a['yesterday_cost']:.2f} "
                f"(7-day avg: ${a['baseline_avg']:.2f}) [{increase_text}]"
            )
        
        lines.extend([
            "",
            f"Generated at {datetime.utcnow().strftime('%Y-%m-%d %H:%M UTC')}",
        ])
        
        return "\n".join(lines)


def main():
    """Main entry point for the cost anomaly detector."""
    # Load configuration from environment variables
    subscription_id = os.environ.get("AZURE_SUBSCRIPTION_ID")
    threshold_percent = float(os.environ.get("COST_THRESHOLD_PERCENT", "10"))
    lookback_days = int(os.environ.get("LOOKBACK_DAYS", "7"))
    
    smtp_server = os.environ.get("SMTP_SERVER", "smtp.gmail.com")
    smtp_port = int(os.environ.get("SMTP_PORT", "587"))
    sender_email = os.environ.get("SENDER_EMAIL")
    sender_password = os.environ.get("SENDER_PASSWORD")
    recipient_emails = os.environ.get("RECIPIENT_EMAILS", "").split(",")
    
    # Validate required configuration
    if not subscription_id:
        raise ValueError("AZURE_SUBSCRIPTION_ID environment variable is required")
    if not sender_email or not sender_password:
        raise ValueError("SENDER_EMAIL and SENDER_PASSWORD are required")
    if not recipient_emails or not recipient_emails[0]:
        raise ValueError("RECIPIENT_EMAILS is required")
    
    logger.info(f"Starting cost anomaly detection for subscription {subscription_id[:8]}...")
    logger.info(f"Threshold: {threshold_percent}%, Lookback: {lookback_days} days")
    
    # Detect anomalies
    detector = AzureCostAnomalyDetector(
        subscription_id=subscription_id,
        threshold_percent=threshold_percent,
        lookback_days=lookback_days,
    )
    anomalies = detector.detect_anomalies()
    
    logger.info(f"Found {len(anomalies)} anomalies")
    
    # Send email notification if anomalies detected
    if anomalies:
        notifier = EmailNotifier(
            smtp_server=smtp_server,
            smtp_port=smtp_port,
            sender_email=sender_email,
            sender_password=sender_password,
            recipient_emails=recipient_emails,
        )
        notifier.send_anomaly_alert(anomalies, subscription_id)
    else:
        logger.info("No anomalies detected, no email sent")
    
    return anomalies


if __name__ == "__main__":
    main()
