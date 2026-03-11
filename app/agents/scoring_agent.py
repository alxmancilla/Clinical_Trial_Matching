"""
Scoring Agent
Calculates match probability scores for trial matches
"""
from typing import Dict, Any
import structlog

logger = structlog.get_logger()


class ScoringAgent:
    """Agent for calculating trial match scores"""
    
    def calculate_score(
        self,
        eligibility_result: Dict[str, Any],
        vector_score: float
    ) -> float:
        """
        Calculate overall match score
        
        Combines:
        - Eligibility evaluation (primary factor)
        - Vector similarity score (secondary factor)
        - Confidence level
        
        Args:
            eligibility_result: Result from EligibilityReasoningAgent
            vector_score: Vector similarity score from retrieval
            
        Returns:
            Overall match score (0.0 - 1.0)
        """
        try:
            # Base score from eligibility
            if eligibility_result.get("eligible", False):
                base_score = 0.8
            else:
                base_score = 0.2
            
            # Adjust by confidence
            confidence = eligibility_result.get("confidence", 0.5)
            confidence_adjusted = base_score * confidence
            
            # Incorporate vector similarity
            vector_weight = 0.3
            eligibility_weight = 0.7
            
            final_score = (
                eligibility_weight * confidence_adjusted +
                vector_weight * vector_score
            )
            
            # Bonus for meeting all inclusion criteria
            inclusion_met = len(eligibility_result.get("inclusion_met", []))
            inclusion_not_met = len(eligibility_result.get("inclusion_not_met", []))
            
            if inclusion_met > 0 and inclusion_not_met == 0:
                final_score = min(1.0, final_score + 0.1)
            
            # Penalty for exclusion violations
            exclusion_violated = len(eligibility_result.get("exclusion_violated", []))
            if exclusion_violated > 0:
                final_score = max(0.0, final_score - (0.2 * exclusion_violated))
            
            # Ensure score is in valid range
            final_score = max(0.0, min(1.0, final_score))
            
            logger.info(
                "Score calculated",
                base_score=base_score,
                confidence=confidence,
                vector_score=vector_score,
                final_score=final_score
            )
            
            return final_score
            
        except Exception as e:
            logger.error("Score calculation failed", error=str(e))
            return 0.0
    
    def determine_status(
        self,
        eligibility_result: Dict[str, Any],
        score: float
    ) -> str:
        """
        Determine match status based on eligibility and score
        
        Args:
            eligibility_result: Eligibility evaluation result
            score: Calculated match score
            
        Returns:
            Status string: "eligible", "excluded", "pending", "under_review"
        """
        eligible = eligibility_result.get("eligible", False)
        exclusion_violated = eligibility_result.get("exclusion_violated", [])
        confidence = eligibility_result.get("confidence", 0.0)
        
        # Clear exclusion
        if exclusion_violated:
            return "excluded"
        
        # High confidence eligible
        if eligible and confidence >= 0.8 and score >= 0.8:
            return "eligible"
        
        # Low confidence - needs review
        if confidence < 0.5:
            return "under_review"
        
        # Borderline cases
        if eligible and score >= 0.6:
            return "eligible"
        
        if not eligible:
            return "excluded"
        
        return "pending"

