"""
Azure Function for Cost Anomaly Detection
This function runs daily to check for cost anomalies and send email alerts.

Deployment: Deploy to Azure Functions with a Timer Trigger
Schedule: 0 0 8 * * * (runs daily at 8:00 AM UTC)
"""

import azure.functions as func
import logging
import os
import json

from cost_anomaly_detector import AzureCostAnomalyDetector, EmailNotifier

app = func.FunctionApp()


@app.timer_trigger(
    schedule="0 0 8 * * *",  # Run daily at 8:00 AM UTC
    arg_name="timer",
    run_on_startup=False,
)
def cost_anomaly_check(timer: func.TimerRequest) -> None:
    """
    Timer-triggered function that runs daily to check for cost anomalies.
    
    Configure the following Application Settings in your Function App:
    - AZURE_SUBSCRIPTION_ID: Your Azure subscription ID
    - COST_THRESHOLD_PERCENT: Percentage increase to trigger alert (default: 10)
    - LOOKBACK_DAYS: Days to look back for baseline (default: 7)
    - SMTP_SERVER: SMTP server (default: smtp.gmail.com)
    - SMTP_PORT: SMTP port (default: 587)
    - SENDER_EMAIL: Email address to send from
    - SENDER_PASSWORD: App password or SMTP password
    - RECIPIENT_EMAILS: Comma-separated list of recipient emails
    """
    if timer.past_due:
        logging.warning("Timer is past due, running anyway")
    
    logging.info("Starting daily cost anomaly check")
    
    try:
        # Load configuration
        subscription_id = os.environ["AZURE_SUBSCRIPTION_ID"]
        threshold_percent = float(os.environ.get("COST_THRESHOLD_PERCENT", "10"))
        lookback_days = int(os.environ.get("LOOKBACK_DAYS", "7"))
        
        # Initialize detector
        detector = AzureCostAnomalyDetector(
            subscription_id=subscription_id,
            threshold_percent=threshold_percent,
            lookback_days=lookback_days,
        )
        
        # Detect anomalies
        anomalies = detector.detect_anomalies()
        logging.info(f"Detected {len(anomalies)} anomalies")
        
        # Send notification if anomalies found
        if anomalies:
            notifier = EmailNotifier(
                smtp_server=os.environ.get("SMTP_SERVER", "smtp.gmail.com"),
                smtp_port=int(os.environ.get("SMTP_PORT", "587")),
                sender_email=os.environ["SENDER_EMAIL"],
                sender_password=os.environ["SENDER_PASSWORD"],
                recipient_emails=os.environ["RECIPIENT_EMAILS"].split(","),
            )
            
            success = notifier.send_anomaly_alert(anomalies, subscription_id)
            if success:
                logging.info("Alert email sent successfully")
            else:
                logging.error("Failed to send alert email")
        else:
            logging.info("No anomalies detected")
        
    except Exception as e:
        logging.error(f"Cost anomaly check failed: {e}")
        raise


@app.route(route="check-costs", methods=["POST"], auth_level=func.AuthLevel.FUNCTION)
def manual_check(req: func.HttpRequest) -> func.HttpResponse:
    """
    HTTP-triggered function for manual cost checks.
    
    POST /api/check-costs
    Body (optional): {"threshold_percent": 10, "lookback_days": 7}
    """
    logging.info("Manual cost check triggered")
    
    try:
        # Parse request body for optional overrides
        try:
            body = req.get_json()
        except ValueError:
            body = {}
        
        subscription_id = os.environ["AZURE_SUBSCRIPTION_ID"]
        threshold_percent = body.get(
            "threshold_percent",
            float(os.environ.get("COST_THRESHOLD_PERCENT", "10"))
        )
        lookback_days = body.get(
            "lookback_days",
            int(os.environ.get("LOOKBACK_DAYS", "7"))
        )
        
        # Detect anomalies
        detector = AzureCostAnomalyDetector(
            subscription_id=subscription_id,
            threshold_percent=threshold_percent,
            lookback_days=lookback_days,
        )
        anomalies = detector.detect_anomalies()
        
        return func.HttpResponse(
            json.dumps({
                "status": "success",
                "anomalies_count": len(anomalies),
                "anomalies": anomalies,
                "threshold_percent": threshold_percent,
                "lookback_days": lookback_days,
            }),
            mimetype="application/json",
            status_code=200,
        )
        
    except Exception as e:
        logging.error(f"Manual check failed: {e}")
        return func.HttpResponse(
            json.dumps({"status": "error", "message": str(e)}),
            mimetype="application/json",
            status_code=500,
        )


@app.route(route="health", methods=["GET"], auth_level=func.AuthLevel.ANONYMOUS)
def health_check(req: func.HttpRequest) -> func.HttpResponse:
    """Health check endpoint."""
    return func.HttpResponse(
        json.dumps({"status": "healthy"}),
        mimetype="application/json",
        status_code=200,
    )
