# Azure Cost Anomaly Detector

Automatically monitor your Azure costs and receive email alerts when spending in any resource group increases beyond a threshold.

## Features

- 📊 **Daily Cost Analysis**: Compares yesterday's costs against a 7-day baseline
- 🚨 **Smart Alerts**: Only notifies when costs rise more than your threshold (default: 10%)
- 📧 **Email Notifications**: Beautiful HTML emails with cost breakdown
- ⚡ **Azure Function Ready**: Deploy as a serverless function for automated daily checks
- 🔧 **Configurable**: Customize threshold, lookback period, and notification settings

## Quick Start

### Prerequisites

1. **Python 3.9+**
2. **Azure CLI** installed and logged in (`az login`)
3. **Cost Management Reader** role on your subscription
4. **SMTP access** (Gmail, SendGrid, etc.)

### Installation

```bash
# Clone or download the files
cd azure-cost-monitor

# Create virtual environment
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate

# Install dependencies
pip install -r requirements.txt

# Copy and configure environment
cp .env.template .env
# Edit .env with your values
```

### Configuration

Edit `.env` with your settings:

```env
AZURE_SUBSCRIPTION_ID=xxxxxxxx-xxxx-xxxx-xxxx-xxxxxxxxxxxx
COST_THRESHOLD_PERCENT=10
LOOKBACK_DAYS=7
SMTP_SERVER=smtp.gmail.com
SMTP_PORT=587
SENDER_EMAIL=your-email@gmail.com
SENDER_PASSWORD=your-app-password
RECIPIENT_EMAILS=you@example.com,team@example.com
```

### Gmail Setup

1. Enable 2-Factor Authentication on your Google account
2. Generate an App Password: [Google App Passwords](https://support.google.com/accounts/answer/185833)
3. Use the App Password in `SENDER_PASSWORD`

### Azure Permissions

Grant the service principal or user **Cost Management Reader** role:

```bash
az role assignment create \
  --assignee <your-principal-id> \
  --role "Cost Management Reader" \
  --scope /subscriptions/<subscription-id>
```

### Run Manually

```bash
# Load environment variables
export $(cat .env | xargs)

# Run the detector
python cost_anomaly_detector.py
```

---

## Deploy to Azure Functions

### 1. Create Function App

```bash
# Variables
RESOURCE_GROUP="rg-cost-monitor"
LOCATION="eastus"
STORAGE_ACCOUNT="stcostmonitor$(date +%s)"
FUNCTION_APP="func-cost-anomaly"

# Create resources
az group create --name $RESOURCE_GROUP --location $LOCATION

az storage account create \
  --name $STORAGE_ACCOUNT \
  --resource-group $RESOURCE_GROUP \
  --location $LOCATION \
  --sku Standard_LRS

az functionapp create \
  --name $FUNCTION_APP \
  --resource-group $RESOURCE_GROUP \
  --storage-account $STORAGE_ACCOUNT \
  --consumption-plan-location $LOCATION \
  --runtime python \
  --runtime-version 3.11 \
  --functions-version 4 \
  --os-type linux
```

### 2. Enable Managed Identity

```bash
# Enable system-assigned managed identity
az functionapp identity assign \
  --name $FUNCTION_APP \
  --resource-group $RESOURCE_GROUP

# Get the principal ID
PRINCIPAL_ID=$(az functionapp identity show \
  --name $FUNCTION_APP \
  --resource-group $RESOURCE_GROUP \
  --query principalId -o tsv)

# Grant Cost Management Reader role
az role assignment create \
  --assignee $PRINCIPAL_ID \
  --role "Cost Management Reader" \
  --scope /subscriptions/<your-subscription-id>
```

### 3. Configure Application Settings

```bash
az functionapp config appsettings set \
  --name $FUNCTION_APP \
  --resource-group $RESOURCE_GROUP \
  --settings \
    AZURE_SUBSCRIPTION_ID="<your-subscription-id>" \
    COST_THRESHOLD_PERCENT="10" \
    LOOKBACK_DAYS="7" \
    SMTP_SERVER="smtp.gmail.com" \
    SMTP_PORT="587" \
    SENDER_EMAIL="<your-email>" \
    SENDER_PASSWORD="<your-app-password>" \
    RECIPIENT_EMAILS="<recipient-emails>"
```

### 4. Deploy

```bash
# Prepare local.settings.json
cp local.settings.json.template local.settings.json
# Edit with your values

# Deploy
func azure functionapp publish $FUNCTION_APP
```

---

## How It Works

### Algorithm

1. **Fetch Costs**: Query Azure Cost Management API for daily costs by resource group
2. **Calculate Baseline**: Average daily cost over the lookback period (default: 7 days)
3. **Compare**: Calculate percentage change between yesterday and baseline
4. **Alert**: Send email if any resource group exceeds the threshold

### Example

If your `rg-production` resource group typically costs $100/day (7-day average), and yesterday it cost $115, that's a 15% increase. With a 10% threshold, you'd receive an alert.

---

## API Endpoints (Azure Function)

### Timer Trigger
- **Schedule**: Daily at 8:00 AM UTC
- **Automatic**: No action needed

### Manual Check
```bash
POST /api/check-costs
Authorization: x-functions-key: <your-function-key>
Content-Type: application/json

{
  "threshold_percent": 15,
  "lookback_days": 14
}
```

### Health Check
```bash
GET /api/health
```

---

## Customization

### Change Alert Schedule

Edit `function_app.py`:

```python
@app.timer_trigger(
    schedule="0 0 8 * * *",  # Current: 8:00 AM UTC daily
    # schedule="0 0 */4 * * *",  # Every 4 hours
    # schedule="0 30 9 * * 1-5",  # 9:30 AM weekdays only
)
```

### Monitor Specific Resource Groups

Modify `cost_anomaly_detector.py` to filter:

```python
def detect_anomalies(self, resource_groups_filter: list = None):
    ...
    for resource_group, daily_costs in costs.items():
        if resource_groups_filter and resource_group not in resource_groups_filter:
            continue
        ...
```

### Use SendGrid Instead of SMTP

```python
from sendgrid import SendGridAPIClient
from sendgrid.helpers.mail import Mail

def send_via_sendgrid(self, anomalies, subscription_id):
    message = Mail(
        from_email=self.sender_email,
        to_emails=self.recipient_emails,
        subject=f"Azure Cost Alert: {len(anomalies)} anomalies",
        html_content=self._build_email_html(anomalies, subscription_id),
    )
    sg = SendGridAPIClient(os.environ.get('SENDGRID_API_KEY'))
    sg.send(message)
```

---

## Troubleshooting

### "No cost data returned"
- Costs take 24-48 hours to appear in Azure Cost Management
- Ensure you have Cost Management Reader role
- Check subscription ID is correct

### Authentication Errors
- Run `az login` to refresh credentials
- For Function Apps, verify managed identity has proper role assignment

### Email Not Sending
- Check SMTP credentials
- For Gmail, ensure App Password is used (not regular password)
- Verify firewall allows outbound SMTP (port 587)

---

## Security Best Practices

1. **Use Managed Identity** for Azure authentication in production
2. **Store secrets** in Azure Key Vault, not environment variables
3. **Use App Passwords** for Gmail (never your main password)
4. **Limit RBAC** to Cost Management Reader (minimum required)

---

## License

MIT License - Feel free to use and modify for your needs.
