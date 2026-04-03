"""
slack_alerts.py
===============
Send alerts and reports to Slack for monitoring.

To use:
  1. Create Slack webhook: https://api.slack.com/messaging/webhooks
  2. Set env var: SLACK_WEBHOOK_URL=https://hooks.slack.com/services/...
  3. Call: SlackAlerts.send_metric_alert(...) or send_model_drift_alert(...)

Supports:
  - Data quality alerts
  - Model drift warnings
  - Performance comparisons (A/B test results)
  - Monthly refresh status updates
"""

import os
import logging
import json
import requests
from typing import Dict, List, Optional
from datetime import datetime
from urllib.parse import urlparse

logger = logging.getLogger(__name__)


class SlackAlerts:
    """Send alerts to Slack."""
    
    # Color codes for Slack messages
    COLORS = {
        'success': '#36a64f',    # Green
        'warning': '#ff9900',    # Orange
        'critical': '#ff0000',   # Red
        'info': '#0099ff',       # Blue
    }
    
    @staticmethod
    def get_webhook_url() -> Optional[str]:
        """Get Slack webhook URL from environment."""
        webhook = os.getenv('SLACK_WEBHOOK_URL')
        if not webhook:
            logger.warning(
                "⚠️  SLACK_WEBHOOK_URL not set. "
                "Alerts won't be sent to Slack."
            )
        return webhook
    
    @staticmethod
    def send_message(
        text: str,
        webhook_url: Optional[str] = None,
        blocks: List[Dict] = None,
        thread_ts: Optional[str] = None,
        dry_run: bool = False,
    ) -> bool:
        """
        Send raw message to Slack.
        
        Args:
            text: Plain text message
            webhook_url: Slack webhook URL (uses env if not provided)
            blocks: Rich Block Kit blocks for formatting
            thread_ts: Thread ID to reply in
            dry_run: Just print, don't actually send
        
        Returns:
            True if sent successfully
        """
        webhook = webhook_url or SlackAlerts.get_webhook_url()
        
        if not webhook:
            logger.info(f"[DRY RUN] Would send to Slack: {text}")
            return False
        
        payload = {
            'text': text,
            'mrkdwn': True,
        }
        
        if blocks:
            payload['blocks'] = blocks
        
        if thread_ts:
            payload['thread_ts'] = thread_ts
        
        if dry_run:
            logger.info(f"[DRY RUN] Slack payload: {json.dumps(payload, indent=2)}")
            return True
        
        try:
            response = requests.post(webhook, json=payload, timeout=10)
            response.raise_for_status()
            logger.info("✅ Slack alert sent successfully")
            return True
        except requests.exceptions.RequestException as e:
            logger.error(f"❌ Failed to send Slack alert: {e}")
            return False
    
    @staticmethod
    def send_metric_alert(
        metric_name: str,
        value: float,
        threshold: float,
        severity: str = 'warning',
        details: Dict = None,
        webhook_url: Optional[str] = None,
    ) -> bool:
        """
        Send metric alert to Slack.
        
        Args:
            metric_name: Name of metric (e.g., 'WMAPE', 'Data Null %')
            value: Current value
            threshold: Alert threshold
            severity: 'info', 'warning', 'critical'
            details: Optional dict with extra info {key: value}
            webhook_url: Slack webhook URL
        
        Returns:
            True if sent
        """
        severity_icons = {
            'info': 'ℹ️',
            'warning': '⚠️',
            'critical': '🚨',
        }
        
        icon = severity_icons.get(severity, '📊')
        color = SlackAlerts.COLORS.get(severity, SlackAlerts.COLORS['info'])
        
        # Build blocks
        blocks = [
            {
                'type': 'header',
                'text': {
                    'type': 'plain_text',
                    'text': f"{icon} {metric_name} Alert",
                },
            },
            {
                'type': 'section',
                'fields': [
                    {
                        'type': 'mrkdwn',
                        'text': f"*Metric:*\n{metric_name}",
                    },
                    {
                        'type': 'mrkdwn',
                        'text': f"*Value:*\n{value}",
                    },
                    {
                        'type': 'mrkdwn',
                        'text': f"*Threshold:*\n{threshold}",
                    },
                    {
                        'type': 'mrkdwn',
                        'text': f"*Severity:*\n{severity}",
                    },
                ],
            },
        ]
        
        # Add details if provided
        if details:
            detail_text = "\n".join([f"• *{k}:* {v}" for k, v in details.items()])
            blocks.append({
                'type': 'section',
                'text': {
                    'type': 'mrkdwn',
                    'text': f"*Details:*\n{detail_text}",
                },
            })
        
        # Add timestamp
        blocks.append({
            'type': 'context',
            'elements': [
                {
                    'type': 'mrkdwn',
                    'text': f"_Triggered at {datetime.now().strftime('%Y-%m-%d %H:%M:%S UTC')}_",
                },
            ],
        })
        
        return SlackAlerts.send_message(
            text=f"{icon} {metric_name} Alert: {value} (threshold: {threshold})",
            webhook_url=webhook_url,
            blocks=blocks,
        )
    
    @staticmethod
    def send_data_quality_alert(
        issues: List[Dict],
        webhook_url: Optional[str] = None,
    ) -> bool:
        """
        Send data quality alert from validation results.
        
        Args:
            issues: List of {'severity': str, 'message': str}
            webhook_url: Slack webhook URL
        
        Returns:
            True if sent
        """
        if not issues:
            return False
        
        # Determine overall severity
        severities = [i.get('severity', 'info') for i in issues]
        if 'critical' in severities:
            overall_severity = 'critical'
        elif 'warning' in severities:
            overall_severity = 'warning'
        else:
            overall_severity = 'info'
        
        color = SlackAlerts.COLORS.get(overall_severity)
        
        # Build issue list
        issue_text = "\n".join([
            f"• {issue.get('message', 'Unknown issue')}"
            for issue in issues[:10]  # Limit to 10
        ])
        
        if len(issues) > 10:
            issue_text += f"\n• ... and {len(issues) - 10} more issues"
        
        blocks = [
            {
                'type': 'header',
                'text': {
                    'type': 'plain_text',
                    'text': '⚠️  Data Quality Alert',
                },
            },
            {
                'type': 'section',
                'text': {
                    'type': 'mrkdwn',
                    'text': f"*Issues Found:* {len(issues)}\n\n{issue_text}",
                },
            },
            {
                'type': 'context',
                'elements': [
                    {
                        'type': 'mrkdwn',
                        'text': f"_Data validation check at {datetime.now().strftime('%Y-%m-%d %H:%M:%S UTC')}_",
                    },
                ],
            },
        ]
        
        return SlackAlerts.send_message(
            text=f"⚠️  Data Quality Alert: {len(issues)} issues",
            webhook_url=webhook_url,
            blocks=blocks,
        )
    
    @staticmethod
    def send_model_drift_alert(
        store_id: str,
        wmape_baseline: float,
        wmape_now: float,
        products_affected: int = None,
        webhook_url: Optional[str] = None,
    ) -> bool:
        """
        Send model drift alert.
        
        Args:
            store_id: Store ID where drift detected
            wmape_baseline: Baseline WMAPE
            wmape_now: Current WMAPE
            products_affected: Number of products with drift
            webhook_url: Slack webhook URL
        
        Returns:
            True if sent
        """
        degradation_pct = ((wmape_now - wmape_baseline) / wmape_baseline * 100) if wmape_baseline > 0 else 0
        
        severity = 'critical' if degradation_pct > 10 else 'warning'
        color = SlackAlerts.COLORS[severity]
        
        blocks = [
            {
                'type': 'header',
                'text': {
                    'type': 'plain_text',
                    'text': '📉 Model Drift Detected',
                },
            },
            {
                'type': 'section',
                'fields': [
                    {
                        'type': 'mrkdwn',
                        'text': f"*Store ID:*\n{store_id}",
                    },
                    {
                        'type': 'mrkdwn',
                        'text': f"*Degradation:*\n+{degradation_pct:.1f}%",
                    },
                    {
                        'type': 'mrkdwn',
                        'text': f"*Baseline WMAPE:*\n{wmape_baseline:.1f}%",
                    },
                    {
                        'type': 'mrkdwn',
                        'text': f"*Current WMAPE:*\n{wmape_now:.1f}%",
                    },
                ],
            },
        ]
        
        if products_affected:
            blocks.append({
                'type': 'section',
                'text': {
                    'type': 'mrkdwn',
                    'text': f"*Products Affected:* {products_affected}",
                },
            })
        
        blocks.append({
            'type': 'section',
            'text': {
                'type': 'mrkdwn',
                'text': "⚡ *Recommended Actions:*\n"
                       "1. Check recent data quality\n"
                       "2. Review for seasonality changes\n"
                       "3. Consider retraining model\n"
                       "4. Monitor customer feedback",
            },
        })
        
        blocks.append({
            'type': 'context',
            'elements': [
                {
                    'type': 'mrkdwn',
                    'text': f"_Detected at {datetime.now().strftime('%Y-%m-%d %H:%M:%S UTC')}_",
                },
            ],
        })
        
        return SlackAlerts.send_message(
            text=f"📉 Model Drift: Store {store_id} WMAPE+{degradation_pct:.1f}%",
            webhook_url=webhook_url,
            blocks=blocks,
        )
    
    @staticmethod
    def send_ab_test_result(
        recommendation: str,
        baseline_wmape: float,
        candidate_wmape: float,
        improvement: float,
        stores_improved: int,
        stores_degraded: int,
        webhook_url: Optional[str] = None,
    ) -> bool:
        """
        Send A/B test results.
        
        Args:
            recommendation: 'promote', 'keep', or 'investigate'
            baseline_wmape: Current production WMAPE
            candidate_wmape: New model WMAPE
            improvement: WMAPE improvement (positive = good)
            stores_improved: Number of stores with better performance
            stores_degraded: Number of stores with worse performance
            webhook_url: Slack webhook URL
        
        Returns:
            True if sent
        """
        # Determine color/emoji
        rec_info = {
            'promote': ('🎉 PROMOTE TO PRODUCTION', SlackAlerts.COLORS['success']),
            'investigate': ('🔍 INVESTIGATE', SlackAlerts.COLORS['info']),
            'keep': ('❌ KEEP CURRENT', SlackAlerts.COLORS['warning']),
        }
        emoji_text, color = rec_info.get(recommendation, ('❓ UNKNOWN', SlackAlerts.COLORS['info']))
        
        blocks = [
            {
                'type': 'header',
                'text': {
                    'type': 'plain_text',
                    'text': 'A/B Test Results',
                },
            },
            {
                'type': 'section',
                'text': {
                    'type': 'mrkdwn',
                    'text': emoji_text,
                },
            },
            {
                'type': 'divider',
            },
            {
                'type': 'section',
                'fields': [
                    {
                        'type': 'mrkdwn',
                        'text': f"*Production WMAPE:*\n{baseline_wmape:.2f}%",
                    },
                    {
                        'type': 'mrkdwn',
                        'text': f"*Candidate WMAPE:*\n{candidate_wmape:.2f}%",
                    },
                    {
                        'type': 'mrkdwn',
                        'text': f"*Improvement:*\n{improvement:.2f}%",
                    },
                    {
                        'type': 'mrkdwn',
                        'text': f"*Stores Better/Worse:*\n{stores_improved}/{stores_degraded}",
                    },
                ],
            },
            {
                'type': 'context',
                'elements': [
                    {
                        'type': 'mrkdwn',
                        'text': f"_A/B test completed at {datetime.now().strftime('%Y-%m-%d %H:%M:%S UTC')}_",
                    },
                ],
            },
        ]
        
        return SlackAlerts.send_message(
            text=f"A/B Test: {emoji_text} | WMAPE {baseline_wmape:.2f}% → {candidate_wmape:.2f}%",
            webhook_url=webhook_url,
            blocks=blocks,
        )
    
    @staticmethod
    def send_monthly_refresh_status(
        status: str,  # 'started', 'completed', 'failed'
        month_year: str,
        metrics: Dict = None,
        error_message: str = None,
        webhook_url: Optional[str] = None,
    ) -> bool:
        """
        Send monthly refresh status update.
        
        Args:
            status: 'started', 'completed', 'failed'
            month_year: e.g., '2024-02'
            metrics: Optional dict with WMAPE, MAE, etc.
            error_message: If status='failed'
            webhook_url: Slack webhook URL
        
        Returns:
            True if sent
        """
        status_emoji = {
            'started': '⏱️  STARTED',
            'completed': '✅ COMPLETED',
            'failed': '❌ FAILED',
        }
        status_text = status_emoji.get(status, f'UNKNOWN ({status})')
        
        blocks = [
            {
                'type': 'header',
                'text': {
                    'type': 'plain_text',
                    'text': f"📅 Monthly Refresh: {month_year}",
                },
            },
            {
                'type': 'section',
                'text': {
                    'type': 'mrkdwn',
                    'text': status_text,
                },
            },
        ]
        
        if metrics:
            metric_text = "\n".join([
                f"• *{k}:* {v}"
                for k, v in list(metrics.items())[:5]  # Limit to 5
            ])
            blocks.append({
                'type': 'section',
                'text': {
                    'type': 'mrkdwn',
                    'text': f"*Metrics:*\n{metric_text}",
                },
            })
        
        if error_message:
            blocks.append({
                'type': 'section',
                'text': {
                    'type': 'mrkdwn',
                    'text': f"*Error:*\n```{error_message[:200]}```",
                },
            })
        
        blocks.append({
            'type': 'context',
            'elements': [
                {
                    'type': 'mrkdwn',
                    'text': f"_Updated at {datetime.now().strftime('%Y-%m-%d %H:%M:%S UTC')}_",
                },
            ],
        })
        
        return SlackAlerts.send_message(
            text=f"📅 {month_year}: {status_text}",
            webhook_url=webhook_url,
            blocks=blocks,
        )
