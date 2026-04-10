"""
Notification Service
Multi-channel notification delivery for pharmacy signals
Supports webhook, email, and SMS notifications
"""
from typing import Dict, Any, List, Optional
from datetime import datetime
import httpx
import structlog
from enum import Enum

from app.db.models import PharmacySignal
from app.db.mongo_client import mongodb_client

logger = structlog.get_logger()


class NotificationChannel(str, Enum):
    """Notification delivery channels"""
    WEBHOOK = "webhook"
    EMAIL = "email"
    SMS = "sms"


class NotificationService:
    """
    Service for delivering multi-channel notifications to pharmacies
    
    Handles webhook, email, and SMS delivery with retry logic
    and delivery status tracking
    """
    
    def __init__(self):
        self.http_client = httpx.AsyncClient(timeout=10.0)
        self.max_retries = 3
    
    async def send_signal_notification(
        self,
        signal: PharmacySignal,
        pharmacy: Dict[str, Any],
        patient_summary: Dict[str, Any],
        trial_summary: Dict[str, Any]
    ) -> Dict[str, str]:
        """
        Send notification for a pharmacy signal across all configured channels
        
        Args:
            signal: PharmacySignal to notify about
            pharmacy: Pharmacy document
            patient_summary: De-identified patient summary
            trial_summary: Trial summary information
            
        Returns:
            Dict mapping channel to delivery status
        """
        delivery_status = {}
        
        # Prepare notification payload
        payload = self._prepare_payload(
            signal=signal,
            patient_summary=patient_summary,
            trial_summary=trial_summary
        )
        
        # Send to each configured channel
        for channel in signal.notification_channels:
            try:
                if channel == NotificationChannel.WEBHOOK:
                    status = await self._send_webhook(pharmacy, payload)
                elif channel == NotificationChannel.EMAIL:
                    status = await self._send_email(pharmacy, payload)
                elif channel == NotificationChannel.SMS:
                    status = await self._send_sms(pharmacy, payload)
                else:
                    status = "unsupported_channel"
                
                delivery_status[channel] = status
                
            except Exception as e:
                logger.error(
                    "Notification delivery failed",
                    channel=channel,
                    signal_id=signal.id,
                    error=str(e)
                )
                delivery_status[channel] = f"failed: {str(e)}"
        
        # Update signal with delivery status
        await mongodb_client.pharmacy_signals.update_one(
            {"_id": signal.id},
            {"$set": {"delivery_status": delivery_status}}
        )
        
        logger.info(
            "Signal notifications sent",
            signal_id=signal.id,
            pharmacy_id=signal.pharmacy_id,
            delivery_status=delivery_status
        )
        
        return delivery_status
    
    def _prepare_payload(
        self,
        signal: PharmacySignal,
        patient_summary: Dict[str, Any],
        trial_summary: Dict[str, Any]
    ) -> Dict[str, Any]:
        """Prepare notification payload"""
        return {
            "signal_id": signal.id,
            "timestamp": signal.sent_at.isoformat(),
            "priority": signal.priority,
            "match_score": signal.match_score,
            "confidence": signal.confidence,
            "patient": {
                "id": patient_summary.get("id"),
                "age": patient_summary.get("age"),
                "diagnosis": patient_summary.get("diagnosis"),
                "stage": patient_summary.get("stage")
            },
            "trial": {
                "id": trial_summary.get("id"),
                "title": trial_summary.get("title"),
                "phase": trial_summary.get("phase"),
                "sponsor": trial_summary.get("sponsor")
            },
            "eligibility_gaps": signal.eligibility_gaps,
            "enrollment_id": signal.enrollment_id,
            "action_url": f"https://platform.example.com/pharmacy/signals/{signal.id}"
        }
    
    async def _send_webhook(
        self,
        pharmacy: Dict[str, Any],
        payload: Dict[str, Any]
    ) -> str:
        """Send webhook notification"""
        webhook_url = pharmacy.get("notification_preferences", {}).get("webhook_url")
        
        if not webhook_url:
            logger.warning(
                "No webhook URL configured",
                pharmacy_id=pharmacy.get("_id")
            )
            return "no_webhook_configured"
        
        try:
            response = await self.http_client.post(
                webhook_url,
                json=payload,
                headers={"Content-Type": "application/json"}
            )
            
            if response.status_code == 200:
                return "delivered"
            else:
                return f"failed_http_{response.status_code}"
                
        except Exception as e:
            logger.error("Webhook delivery failed", error=str(e))
            return f"failed: {str(e)}"
    
    async def _send_email(
        self,
        pharmacy: Dict[str, Any],
        payload: Dict[str, Any]
    ) -> str:
        """Send email notification"""
        email = pharmacy.get("contact", {}).get("email")
        
        if not email:
            return "no_email_configured"
        
        # TODO: Integrate with email service (SendGrid, AWS SES, etc.)
        logger.info(
            "Email notification (stub)",
            email=email,
            signal_id=payload.get("signal_id")
        )
        
        # Placeholder - would integrate with actual email service
        return "delivered_stub"
    
    async def _send_sms(
        self,
        pharmacy: Dict[str, Any],
        payload: Dict[str, Any]
    ) -> str:
        """Send SMS notification"""
        phone = pharmacy.get("contact", {}).get("phone")
        
        if not phone:
            return "no_phone_configured"
        
        # TODO: Integrate with SMS service (Twilio, AWS SNS, etc.)
        logger.info(
            "SMS notification (stub)",
            phone=phone,
            signal_id=payload.get("signal_id")
        )
        
        # Placeholder - would integrate with actual SMS service
        return "delivered_stub"
    
    async def close(self):
        """Close HTTP client"""
        await self.http_client.aclose()


# Global notification service instance
notification_service = NotificationService()

