import React, { useState } from 'react';
import { AlertTriangle, Mail, Settings, TrendingUp, Activity, CheckCircle, Bell, ChevronRight, DollarSign, Calendar, BarChart3 } from 'lucide-react';

export default function AzureCostMonitorDashboard() {
  const [config, setConfig] = useState({
    subscriptionId: '',
    thresholdPercent: 10,
    lookbackDays: 7,
    smtpServer: 'smtp.gmail.com',
    smtpPort: 587,
    senderEmail: '',
    senderPassword: '',
    recipientEmails: '',
  });

  const [activeTab, setActiveTab] = useState('overview');

  // Sample anomaly data for demonstration
  const sampleAnomalies = [
    { resourceGroup: 'rg-production-api', yesterdayCost: 245.80, baselineAvg: 198.50, percentIncrease: 23.8 },
    { resourceGroup: 'rg-ml-training', yesterdayCost: 892.40, baselineAvg: 756.20, percentIncrease: 18.0 },
    { resourceGroup: 'rg-analytics', yesterdayCost: 156.30, baselineAvg: 138.90, percentIncrease: 12.5 },
  ];

  const handleConfigChange = (key, value) => {
    setConfig(prev => ({ ...prev, [key]: value }));
  };

  const generateEnvContent = () => {
    return `AZURE_SUBSCRIPTION_ID=${config.subscriptionId}
COST_THRESHOLD_PERCENT=${config.thresholdPercent}
LOOKBACK_DAYS=${config.lookbackDays}
SMTP_SERVER=${config.smtpServer}
SMTP_PORT=${config.smtpPort}
SENDER_EMAIL=${config.senderEmail}
SENDER_PASSWORD=${config.senderPassword}
RECIPIENT_EMAILS=${config.recipientEmails}`;
  };

  return (
    <div className="min-h-screen bg-slate-950 text-white font-sans">
      {/* Header */}
      <header className="border-b border-slate-800 bg-slate-950/80 backdrop-blur-sm sticky top-0 z-50">
        <div className="max-w-7xl mx-auto px-6 py-4">
          <div className="flex items-center justify-between">
            <div className="flex items-center gap-3">
              <div className="w-10 h-10 rounded-xl bg-gradient-to-br from-cyan-500 to-blue-600 flex items-center justify-center">
                <Activity className="w-5 h-5 text-white" />
              </div>
              <div>
                <h1 className="text-xl font-semibold tracking-tight">Azure Cost Monitor</h1>
                <p className="text-xs text-slate-500">Anomaly Detection & Alerting</p>
              </div>
            </div>
            <div className="flex items-center gap-2">
              <span className="px-3 py-1 rounded-full bg-emerald-500/10 text-emerald-400 text-xs font-medium flex items-center gap-1.5">
                <span className="w-1.5 h-1.5 rounded-full bg-emerald-400 animate-pulse"></span>
                Active
              </span>
            </div>
          </div>
        </div>
      </header>

      {/* Tabs */}
      <div className="border-b border-slate-800">
        <div className="max-w-7xl mx-auto px-6">
          <nav className="flex gap-8">
            {[
              { id: 'overview', label: 'Overview', icon: BarChart3 },
              { id: 'configure', label: 'Configure', icon: Settings },
              { id: 'deploy', label: 'Deploy', icon: ChevronRight },
            ].map(tab => (
              <button
                key={tab.id}
                onClick={() => setActiveTab(tab.id)}
                className={`py-4 border-b-2 transition-all flex items-center gap-2 text-sm font-medium ${
                  activeTab === tab.id
                    ? 'border-cyan-500 text-cyan-400'
                    : 'border-transparent text-slate-500 hover:text-slate-300'
                }`}
              >
                <tab.icon className="w-4 h-4" />
                {tab.label}
              </button>
            ))}
          </nav>
        </div>
      </div>

      <main className="max-w-7xl mx-auto px-6 py-8">
        {activeTab === 'overview' && (
          <div className="space-y-8">
            {/* Stats Grid */}
            <div className="grid grid-cols-1 md:grid-cols-4 gap-4">
              {[
                { label: 'Threshold', value: `${config.thresholdPercent}%`, icon: TrendingUp, color: 'cyan' },
                { label: 'Lookback Period', value: `${config.lookbackDays} days`, icon: Calendar, color: 'violet' },
                { label: 'Active Alerts', value: '3', icon: Bell, color: 'amber' },
                { label: 'Last Check', value: '2h ago', icon: CheckCircle, color: 'emerald' },
              ].map((stat, i) => (
                <div key={i} className="bg-slate-900/50 rounded-2xl p-5 border border-slate-800">
                  <div className="flex items-start justify-between">
                    <div>
                      <p className="text-slate-500 text-xs font-medium uppercase tracking-wider">{stat.label}</p>
                      <p className="text-2xl font-semibold mt-1">{stat.value}</p>
                    </div>
                    <div className={`p-2 rounded-xl bg-${stat.color}-500/10`}>
                      <stat.icon className={`w-5 h-5 text-${stat.color}-400`} />
                    </div>
                  </div>
                </div>
              ))}
            </div>

            {/* Sample Anomalies */}
            <div className="bg-slate-900/50 rounded-2xl border border-slate-800 overflow-hidden">
              <div className="px-6 py-4 border-b border-slate-800 flex items-center justify-between">
                <div className="flex items-center gap-3">
                  <AlertTriangle className="w-5 h-5 text-amber-400" />
                  <h2 className="font-semibold">Sample Detected Anomalies</h2>
                </div>
                <span className="text-xs text-slate-500">Demo data</span>
              </div>
              <div className="divide-y divide-slate-800">
                {sampleAnomalies.map((anomaly, i) => (
                  <div key={i} className="px-6 py-4 flex items-center justify-between hover:bg-slate-800/30 transition-colors">
                    <div>
                      <p className="font-medium text-slate-200">{anomaly.resourceGroup}</p>
                      <p className="text-sm text-slate-500 mt-0.5">
                        7-day avg: ${anomaly.baselineAvg.toFixed(2)}
                      </p>
                    </div>
                    <div className="text-right">
                      <p className="font-semibold text-lg">${anomaly.yesterdayCost.toFixed(2)}</p>
                      <p className="text-sm text-red-400 font-medium">
                        +{anomaly.percentIncrease.toFixed(1)}%
                      </p>
                    </div>
                  </div>
                ))}
              </div>
            </div>

            {/* How It Works */}
            <div className="bg-gradient-to-br from-slate-900 to-slate-900/50 rounded-2xl border border-slate-800 p-6">
              <h2 className="font-semibold mb-6 flex items-center gap-2">
                <Activity className="w-5 h-5 text-cyan-400" />
                How It Works
              </h2>
              <div className="grid md:grid-cols-4 gap-6">
                {[
                  { step: '1', title: 'Query Costs', desc: 'Fetches daily costs from Azure Cost Management API' },
                  { step: '2', title: 'Calculate Baseline', desc: 'Computes 7-day average per resource group' },
                  { step: '3', title: 'Compare', desc: 'Checks if yesterday exceeds threshold' },
                  { step: '4', title: 'Alert', desc: 'Sends email notification if anomaly detected' },
                ].map((item, i) => (
                  <div key={i} className="relative">
                    <div className="w-8 h-8 rounded-full bg-cyan-500/20 text-cyan-400 flex items-center justify-center text-sm font-bold mb-3">
                      {item.step}
                    </div>
                    <h3 className="font-medium text-slate-200">{item.title}</h3>
                    <p className="text-sm text-slate-500 mt-1">{item.desc}</p>
                    {i < 3 && (
                      <ChevronRight className="hidden md:block absolute top-3 -right-3 w-5 h-5 text-slate-700" />
                    )}
                  </div>
                ))}
              </div>
            </div>
          </div>
        )}

        {activeTab === 'configure' && (
          <div className="grid lg:grid-cols-2 gap-8">
            {/* Configuration Form */}
            <div className="space-y-6">
              {/* Azure Settings */}
              <div className="bg-slate-900/50 rounded-2xl border border-slate-800 p-6">
                <h2 className="font-semibold mb-4 flex items-center gap-2">
                  <DollarSign className="w-5 h-5 text-cyan-400" />
                  Azure Configuration
                </h2>
                <div className="space-y-4">
                  <div>
                    <label className="block text-sm text-slate-400 mb-1.5">Subscription ID</label>
                    <input
                      type="text"
                      value={config.subscriptionId}
                      onChange={(e) => handleConfigChange('subscriptionId', e.target.value)}
                      placeholder="xxxxxxxx-xxxx-xxxx-xxxx-xxxxxxxxxxxx"
                      className="w-full bg-slate-800/50 border border-slate-700 rounded-lg px-4 py-2.5 text-sm focus:outline-none focus:border-cyan-500 transition-colors"
                    />
                  </div>
                  <div className="grid grid-cols-2 gap-4">
                    <div>
                      <label className="block text-sm text-slate-400 mb-1.5">Threshold (%)</label>
                      <input
                        type="number"
                        value={config.thresholdPercent}
                        onChange={(e) => handleConfigChange('thresholdPercent', parseInt(e.target.value) || 0)}
                        className="w-full bg-slate-800/50 border border-slate-700 rounded-lg px-4 py-2.5 text-sm focus:outline-none focus:border-cyan-500 transition-colors"
                      />
                    </div>
                    <div>
                      <label className="block text-sm text-slate-400 mb-1.5">Lookback (days)</label>
                      <input
                        type="number"
                        value={config.lookbackDays}
                        onChange={(e) => handleConfigChange('lookbackDays', parseInt(e.target.value) || 7)}
                        className="w-full bg-slate-800/50 border border-slate-700 rounded-lg px-4 py-2.5 text-sm focus:outline-none focus:border-cyan-500 transition-colors"
                      />
                    </div>
                  </div>
                </div>
              </div>

              {/* Email Settings */}
              <div className="bg-slate-900/50 rounded-2xl border border-slate-800 p-6">
                <h2 className="font-semibold mb-4 flex items-center gap-2">
                  <Mail className="w-5 h-5 text-violet-400" />
                  Email Configuration
                </h2>
                <div className="space-y-4">
                  <div className="grid grid-cols-2 gap-4">
                    <div>
                      <label className="block text-sm text-slate-400 mb-1.5">SMTP Server</label>
                      <input
                        type="text"
                        value={config.smtpServer}
                        onChange={(e) => handleConfigChange('smtpServer', e.target.value)}
                        className="w-full bg-slate-800/50 border border-slate-700 rounded-lg px-4 py-2.5 text-sm focus:outline-none focus:border-cyan-500 transition-colors"
                      />
                    </div>
                    <div>
                      <label className="block text-sm text-slate-400 mb-1.5">Port</label>
                      <input
                        type="number"
                        value={config.smtpPort}
                        onChange={(e) => handleConfigChange('smtpPort', parseInt(e.target.value) || 587)}
                        className="w-full bg-slate-800/50 border border-slate-700 rounded-lg px-4 py-2.5 text-sm focus:outline-none focus:border-cyan-500 transition-colors"
                      />
                    </div>
                  </div>
                  <div>
                    <label className="block text-sm text-slate-400 mb-1.5">Sender Email</label>
                    <input
                      type="email"
                      value={config.senderEmail}
                      onChange={(e) => handleConfigChange('senderEmail', e.target.value)}
                      placeholder="alerts@yourdomain.com"
                      className="w-full bg-slate-800/50 border border-slate-700 rounded-lg px-4 py-2.5 text-sm focus:outline-none focus:border-cyan-500 transition-colors"
                    />
                  </div>
                  <div>
                    <label className="block text-sm text-slate-400 mb-1.5">App Password</label>
                    <input
                      type="password"
                      value={config.senderPassword}
                      onChange={(e) => handleConfigChange('senderPassword', e.target.value)}
                      placeholder="••••••••••••••••"
                      className="w-full bg-slate-800/50 border border-slate-700 rounded-lg px-4 py-2.5 text-sm focus:outline-none focus:border-cyan-500 transition-colors"
                    />
                  </div>
                  <div>
                    <label className="block text-sm text-slate-400 mb-1.5">Recipient Emails</label>
                    <input
                      type="text"
                      value={config.recipientEmails}
                      onChange={(e) => handleConfigChange('recipientEmails', e.target.value)}
                      placeholder="you@company.com, team@company.com"
                      className="w-full bg-slate-800/50 border border-slate-700 rounded-lg px-4 py-2.5 text-sm focus:outline-none focus:border-cyan-500 transition-colors"
                    />
                  </div>
                </div>
              </div>
            </div>

            {/* Generated Config */}
            <div className="bg-slate-900/50 rounded-2xl border border-slate-800 overflow-hidden">
              <div className="px-6 py-4 border-b border-slate-800 flex items-center justify-between">
                <h2 className="font-semibold">Generated .env File</h2>
                <button
                  onClick={() => navigator.clipboard.writeText(generateEnvContent())}
                  className="px-3 py-1.5 bg-cyan-500/10 text-cyan-400 rounded-lg text-sm font-medium hover:bg-cyan-500/20 transition-colors"
                >
                  Copy
                </button>
              </div>
              <pre className="p-6 text-sm text-slate-300 font-mono overflow-x-auto">
                {generateEnvContent()}
              </pre>
            </div>
          </div>
        )}

        {activeTab === 'deploy' && (
          <div className="space-y-6">
            {/* Deployment Options */}
            <div className="grid md:grid-cols-2 gap-6">
              <div className="bg-slate-900/50 rounded-2xl border border-slate-800 p-6">
                <div className="w-12 h-12 rounded-xl bg-violet-500/10 flex items-center justify-center mb-4">
                  <Settings className="w-6 h-6 text-violet-400" />
                </div>
                <h3 className="font-semibold text-lg mb-2">Local / Cron Job</h3>
                <p className="text-slate-400 text-sm mb-4">
                  Run on your own server with a cron job for daily execution
                </p>
                <pre className="bg-slate-800/50 rounded-lg p-4 text-xs text-slate-300 font-mono overflow-x-auto">
{`# Add to crontab (crontab -e)
0 8 * * * cd /path/to/azure-cost-monitor && \\
  python cost_anomaly_detector.py`}
                </pre>
              </div>

              <div className="bg-slate-900/50 rounded-2xl border border-slate-800 p-6">
                <div className="w-12 h-12 rounded-xl bg-cyan-500/10 flex items-center justify-center mb-4">
                  <Activity className="w-6 h-6 text-cyan-400" />
                </div>
                <h3 className="font-semibold text-lg mb-2">Azure Functions</h3>
                <p className="text-slate-400 text-sm mb-4">
                  Serverless deployment with automatic daily triggers
                </p>
                <pre className="bg-slate-800/50 rounded-lg p-4 text-xs text-slate-300 font-mono overflow-x-auto">
{`# Deploy to Azure Functions
func azure functionapp publish \\
  func-cost-anomaly`}
                </pre>
              </div>
            </div>

            {/* Quick Start Commands */}
            <div className="bg-gradient-to-br from-slate-900 to-slate-900/50 rounded-2xl border border-slate-800 p-6">
              <h2 className="font-semibold mb-4">Quick Start Commands</h2>
              <div className="space-y-4">
                {[
                  { label: 'Install dependencies', cmd: 'pip install -r requirements.txt' },
                  { label: 'Configure environment', cmd: 'cp .env.template .env && nano .env' },
                  { label: 'Test locally', cmd: 'python cost_anomaly_detector.py' },
                  { label: 'Deploy Function App', cmd: 'func azure functionapp publish <app-name>' },
                ].map((item, i) => (
                  <div key={i} className="flex items-center gap-4">
                    <span className="text-sm text-slate-500 w-40">{item.label}</span>
                    <code className="flex-1 bg-slate-800/50 rounded-lg px-4 py-2 text-sm font-mono text-cyan-300">
                      {item.cmd}
                    </code>
                  </div>
                ))}
              </div>
            </div>
          </div>
        )}
      </main>
    </div>
  );
}
